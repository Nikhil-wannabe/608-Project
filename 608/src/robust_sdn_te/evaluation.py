from __future__ import annotations

from typing import Dict, List, Tuple
import numpy as np
import pandas as pd

from .optimization import build_edge_list, build_path_index, incidence_matrix, scenario_arrays, ModelSolution


def evaluate_solution(
    sol: ModelSolution,
    paths_df: pd.DataFrame,
    links_df: pd.DataFrame,
    demands_df: pd.DataFrame,
    capacities_df: pd.DataFrame,
    scenario_ids: List[str],
    beta: float = 0.90,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    path_rows = build_path_index(paths_df)
    sol_y = sol.y.set_index("path_id")["fraction"]
    y = path_rows["path_id"].map(sol_y).to_numpy(dtype=float)
    commodities = sorted(path_rows["commodity_id"].unique().tolist())
    edge_list = build_edge_list(links_df)
    A = incidence_matrix(path_rows, edge_list)
    D, C = scenario_arrays(scenario_ids, demands_df, capacities_df, commodities, edge_list, links_df)
    p_to_k = np.array([commodities.index(path_rows.loc[p, "commodity_id"]) for p in range(len(path_rows))], dtype=int)
    lat = path_rows["latency_ms"].to_numpy(dtype=float)
    risk = path_rows["path_risk"].to_numpy(dtype=float)
    rows = []
    edge_rows = []
    for s_i, sid in enumerate(scenario_ids):
        path_flow = y * D[s_i, p_to_k]
        edge_load = A @ path_flow
        util = edge_load / C[s_i]
        overflow = np.maximum(edge_load - C[s_i], 0.0)
        delay_weighted = float(np.sum(path_flow * lat))
        risk_weighted = float(np.sum(path_flow * risk))
        overflow_norm = float(np.sum(overflow / np.maximum(C[s_i], 1e-9)))
        theta = float(np.max(util))
        mean_util = float(np.mean(util))
        p95_util = float(np.quantile(util, 0.95))
        overloaded_edges = int(np.sum(util > 1.0))
        total_demand = float(np.sum(D[s_i]))
        rows.append({
            "solution": sol.name,
            "scenario_id": sid,
            "max_utilization": theta,
            "mean_utilization": mean_util,
            "p95_utilization": p95_util,
            "overflow_norm": overflow_norm,
            "overflow_gbps": float(np.sum(overflow)),
            "overloaded_edges": overloaded_edges,
            "has_overload": overloaded_edges > 0,
            "delay_demand_ms_gbps": delay_weighted,
            "risk_weighted_gbps": risk_weighted,
            "total_demand_gbps": total_demand,
            "normalized_delay_ms": delay_weighted / max(total_demand, 1e-9),
        })
        for e_i, edge in enumerate(edge_list):
            edge_rows.append({
                "solution": sol.name,
                "scenario_id": sid,
                "edge": edge,
                "load_gbps": edge_load[e_i],
                "effective_capacity_gbps": C[s_i, e_i],
                "utilization": util[e_i],
                "overflow_gbps": overflow[e_i],
            })
    scenario_df = pd.DataFrame(rows)
    edge_df = pd.DataFrame(edge_rows)
    return scenario_df, edge_df


def summarize_metrics(scenario_df: pd.DataFrame, beta: float = 0.90) -> pd.DataFrame:
    rows = []
    for sol, g in scenario_df.groupby("solution"):
        overflow_sorted = np.sort(g["overflow_norm"].to_numpy())
        tail_start = int(np.floor(beta * len(overflow_sorted)))
        cvar = float(overflow_sorted[tail_start:].mean()) if tail_start < len(overflow_sorted) else float(overflow_sorted[-1])
        rows.append({
            "solution": sol,
            "mean_max_utilization": g["max_utilization"].mean(),
            "p95_max_utilization": g["max_utilization"].quantile(0.95),
            "mean_overflow_norm": g["overflow_norm"].mean(),
            "cvar90_overflow_norm": cvar,
            "overload_rate": g["has_overload"].mean(),
            "mean_overloaded_edges": g["overloaded_edges"].mean(),
            "mean_normalized_delay_ms": g["normalized_delay_ms"].mean(),
            "mean_total_demand_gbps": g["total_demand_gbps"].mean(),
        })
    order = [
        "OraclePerScenarioLP", "RobustCVaR-LP", "MeanDemand-LP", "GreedyMeanMinimax", "LatencyRiskSoftmax", "ECMP-5Path", "ShortestPath"
    ]
    out = pd.DataFrame(rows)
    out["order"] = out["solution"].apply(lambda x: order.index(x) if x in order else 999)
    return out.sort_values("order").drop(columns=["order"])
