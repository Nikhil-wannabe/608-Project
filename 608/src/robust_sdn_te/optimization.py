from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, vstack, csr_matrix

@dataclass
class ModelSolution:
    name: str
    y: pd.DataFrame
    objective_value: float
    status: str
    message: str
    metadata: Dict[str, float]


def build_path_index(paths_df: pd.DataFrame):
    path_rows = paths_df.reset_index(drop=True).copy()
    path_rows["var_index"] = np.arange(len(path_rows))
    return path_rows


def build_edge_list(links_df: pd.DataFrame) -> List[str]:
    return links_df["edge"].tolist()


def incidence_matrix(path_rows: pd.DataFrame, edge_list: List[str]) -> np.ndarray:
    E = len(edge_list)
    P = len(path_rows)
    edge_to_i = {e: i for i, e in enumerate(edge_list)}
    A = np.zeros((E, P), dtype=float)
    for p_i, row in path_rows.iterrows():
        for edge in row["edges"].split("|"):
            if edge:
                A[edge_to_i[edge], p_i] = 1.0
    return A


def scenario_arrays(
    scenario_ids: List[str],
    demands_df: pd.DataFrame,
    capacities_df: pd.DataFrame,
    commodities: List[str],
    edge_list: List[str],
    links_df: pd.DataFrame,
) -> Tuple[np.ndarray, np.ndarray]:
    K = len(commodities)
    E = len(edge_list)
    c_to_i = {c: i for i, c in enumerate(commodities)}
    e_to_i = {e: i for i, e in enumerate(edge_list)}
    S = len(scenario_ids)
    D = np.zeros((S, K), dtype=float)
    base_caps = links_df.set_index("edge").loc[edge_list, "capacity_gbps"].to_numpy(dtype=float)
    C = np.zeros((S, E), dtype=float)
    # Default no degradation if absent.
    C[:] = base_caps
    sid_to_i = {s: i for i, s in enumerate(scenario_ids)}
    for row in demands_df.itertuples(index=False):
        if row.scenario_id in sid_to_i and row.commodity_id in c_to_i:
            D[sid_to_i[row.scenario_id], c_to_i[row.commodity_id]] = float(row.demand_gbps)
    for row in capacities_df.itertuples(index=False):
        if row.scenario_id in sid_to_i and row.edge in e_to_i:
            C[sid_to_i[row.scenario_id], e_to_i[row.edge]] = base_caps[e_to_i[row.edge]] * float(row.capacity_factor)
    return D, C


def _path_commodity_matrix(path_rows: pd.DataFrame, commodities: List[str]) -> np.ndarray:
    K = len(commodities)
    P = len(path_rows)
    c_to_i = {c: i for i, c in enumerate(commodities)}
    M = np.zeros((K, P), dtype=float)
    for p_i, row in path_rows.iterrows():
        M[c_to_i[row["commodity_id"]], p_i] = 1.0
    return M


def solve_risk_aware_lp(
    name: str,
    paths_df: pd.DataFrame,
    links_df: pd.DataFrame,
    demands_df: pd.DataFrame,
    capacities_df: pd.DataFrame,
    scenario_ids: List[str],
    beta: float = 0.90,
    rho: float = 2.0,
    overflow_weight: float = 6.0,
    delay_weight: float = 0.0009,
    theta_weight: float = 1.0,
    solver_method: str = "highs",
) -> ModelSolution:
    """Solve a scenario-based convex LP for splittable candidate-path routing.

    Variables:
      y_p          fraction assigned to path p
      theta_s      peak utilization upper bound in scenario s
      z_{s,e}      capacity overflow slack for scenario s edge e
      eta, xi_s    CVaR linearization variables for overflow severity

    Objective:
      mean peak utilization + overflow penalty + delay penalty + rho * CVaR_beta(overflow severity)
    """
    path_rows = build_path_index(paths_df)
    commodities = sorted(path_rows["commodity_id"].unique().tolist())
    edge_list = build_edge_list(links_df)
    A_edge_path = incidence_matrix(path_rows, edge_list)
    K, P = len(commodities), len(path_rows)
    E, S = len(edge_list), len(scenario_ids)
    D, C = scenario_arrays(scenario_ids, demands_df, capacities_df, commodities, edge_list, links_df)

    # Variables: y[P], theta[S], z[S,E], eta[1], xi[S]
    idx_y = 0
    idx_theta = idx_y + P
    idx_z = idx_theta + S
    idx_eta = idx_z + S * E
    idx_xi = idx_eta + 1
    n_vars = idx_xi + S

    c = np.zeros(n_vars, dtype=float)
    c[idx_theta:idx_theta + S] = theta_weight / S
    c[idx_z:idx_z + S * E] = overflow_weight / max(S * E, 1)
    # Expected latency term: sum_s sum_k d_sk sum_p in k y_p latency_p / S
    lat = path_rows["latency_ms"].to_numpy(dtype=float)
    for p in range(P):
        k_id = path_rows.loc[p, "commodity_id"]
        k_idx = commodities.index(k_id)
        expected_demand = D[:, k_idx].mean()
        c[idx_y + p] += delay_weight * expected_demand * lat[p]
    c[idx_eta] = rho
    c[idx_xi:idx_xi + S] = rho / ((1.0 - beta) * S)

    # Equality: sum paths for each commodity = 1
    Aeq = lil_matrix((K, n_vars), dtype=float)
    beq = np.ones(K, dtype=float)
    for p in range(P):
        k_idx = commodities.index(path_rows.loc[p, "commodity_id"])
        Aeq[k_idx, idx_y + p] = 1.0

    # Inequalities:
    # 1) load_se - C_se * theta_s <= 0
    # 2) load_se - z_se <= C_se
    # 3) sum_e z_se / base_capacity_e - eta - xi_s <= 0
    n_ub = 2 * S * E + S
    Aub = lil_matrix((n_ub, n_vars), dtype=float)
    bub = np.zeros(n_ub, dtype=float)
    base_caps = links_df.set_index("edge").loc[edge_list, "capacity_gbps"].to_numpy(dtype=float)

    row = 0
    # Precompute path demand coefficient per scenario: A[e,p] * demand_s,k(p)
    p_to_k = [commodities.index(path_rows.loc[p, "commodity_id"]) for p in range(P)]
    for s in range(S):
        for e in range(E):
            for p in range(P):
                if A_edge_path[e, p] != 0:
                    Aub[row, idx_y + p] = A_edge_path[e, p] * D[s, p_to_k[p]]
            Aub[row, idx_theta + s] = -C[s, e]
            bub[row] = 0.0
            row += 1
    for s in range(S):
        for e in range(E):
            for p in range(P):
                if A_edge_path[e, p] != 0:
                    Aub[row, idx_y + p] = A_edge_path[e, p] * D[s, p_to_k[p]]
            Aub[row, idx_z + s * E + e] = -1.0
            bub[row] = C[s, e]
            row += 1
    for s in range(S):
        for e in range(E):
            Aub[row, idx_z + s * E + e] = 1.0 / max(base_caps[e], 1e-9)
        Aub[row, idx_eta] = -1.0
        Aub[row, idx_xi + s] = -1.0
        bub[row] = 0.0
        row += 1

    bounds = [(0.0, 1.0)] * P + [(0.0, None)] * S + [(0.0, None)] * (S * E) + [(0.0, None)] + [(0.0, None)] * S
    res = linprog(c, A_ub=Aub.tocsr(), b_ub=bub, A_eq=Aeq.tocsr(), b_eq=beq, bounds=bounds, method=solver_method)
    if not res.success:
        y_vals = np.full(P, np.nan)
    else:
        y_vals = res.x[idx_y:idx_y + P]
    y_df = path_rows[["commodity_id", "path_id", "rank", "nodes", "edges", "latency_ms", "path_risk"]].copy()
    y_df["fraction"] = y_vals
    metadata = {
        "scenarios": float(S),
        "variables": float(n_vars),
        "constraints_ub": float(n_ub),
        "constraints_eq": float(K),
        "beta_cvar": float(beta),
        "rho": float(rho),
    }
    return ModelSolution(name=name, y=y_df, objective_value=float(res.fun) if res.success else float("nan"), status=str(res.status), message=str(res.message), metadata=metadata)


def shortest_path_solution(paths_df: pd.DataFrame, name="ShortestPath") -> ModelSolution:
    rows = paths_df.copy()
    rows["fraction"] = 0.0
    rows.loc[rows.groupby("commodity_id")["rank"].idxmin(), "fraction"] = 1.0
    return ModelSolution(name, rows, float("nan"), "baseline", "rank-1 shortest latency path", {})


def ecmp_solution(paths_df: pd.DataFrame, name="ECMP-5Path") -> ModelSolution:
    rows = paths_df.copy()
    rows["fraction"] = 1.0 / rows.groupby("commodity_id")["path_id"].transform("count")
    return ModelSolution(name, rows, float("nan"), "baseline", "equal split across candidate paths", {})


def latency_risk_balanced_solution(paths_df: pd.DataFrame, name="LatencyRiskSoftmax") -> ModelSolution:
    rows = paths_df.copy()
    weights = []
    for _, group in rows.groupby("commodity_id"):
        score = group["latency_ms"].to_numpy() + 15.0 * group["path_risk"].to_numpy()
        inv = np.exp(-(score - score.min()) / max(score.std(), 1.0))
        weights.extend((inv / inv.sum()).tolist())
    rows["fraction"] = weights
    return ModelSolution(name, rows, float("nan"), "baseline", "softmax over latency + risk", {})


def greedy_mean_solution(
    paths_df: pd.DataFrame,
    links_df: pd.DataFrame,
    demands_df: pd.DataFrame,
    capacities_df: pd.DataFrame,
    scenario_ids: List[str],
    name="GreedyMeanMinimax",
) -> ModelSolution:
    path_rows = build_path_index(paths_df)
    commodities = sorted(path_rows["commodity_id"].unique().tolist())
    edge_list = build_edge_list(links_df)
    A = incidence_matrix(path_rows, edge_list)
    D, C = scenario_arrays(scenario_ids, demands_df, capacities_df, commodities, edge_list, links_df)
    mean_demand = D.mean(axis=0)
    mean_cap = C.mean(axis=0)
    p_to_k = [commodities.index(path_rows.loc[p, "commodity_id"]) for p in range(len(path_rows))]
    load = np.zeros(len(edge_list))
    chosen = np.zeros(len(path_rows))
    # Route largest average demands first, one unsplit path per commodity.
    order = sorted(range(len(commodities)), key=lambda k: -mean_demand[k])
    for k in order:
        candidate_indices = [p for p in range(len(path_rows)) if p_to_k[p] == k]
        best_p, best_score = None, float("inf")
        for p in candidate_indices:
            trial_load = load + A[:, p] * mean_demand[k]
            score = np.max(trial_load / mean_cap) + 0.002 * path_rows.loc[p, "latency_ms"]
            if score < best_score:
                best_score, best_p = score, p
        chosen[best_p] = 1.0  # type: ignore[index]
        load += A[:, best_p] * mean_demand[k]  # type: ignore[index]
    rows = path_rows[["commodity_id", "path_id", "rank", "nodes", "edges", "latency_ms", "path_risk"]].copy()
    rows["fraction"] = chosen
    return ModelSolution(name, rows, float("nan"), "baseline", "sequential minimax greedy on mean scenario", {})
