from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

from .config import ExperimentConfig
from .topology import build_topology, build_commodities, graph_to_frames
from .paths import generate_candidate_paths
from .data_generation import generate_traffic_scenarios
from .optimization import (
    solve_risk_aware_lp, shortest_path_solution, ecmp_solution,
    latency_risk_balanced_solution, greedy_mean_solution
)
from .evaluation import evaluate_solution, summarize_metrics
from .plotting import plot_topology, bar_metric, plot_frontier, plot_heatmap, plot_traffic_profile


def _write_json(path: Path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def run_project(root: Path | None = None, cfg: ExperimentConfig | None = None):
    cfg = cfg or ExperimentConfig()
    root = root or Path(__file__).resolve().parents[2]
    data_raw = root / "data" / "raw"
    data_processed = root / "data" / "processed"
    results = root / "results"
    figures = root / "figures"
    docs = root / "docs"
    for p in [data_raw, data_processed, results, figures, docs]:
        p.mkdir(parents=True, exist_ok=True)

    G = build_topology()
    commodities = build_commodities()
    nodes_df, links_df, commodities_df = graph_to_frames(G, commodities)
    paths_df = generate_candidate_paths(G, commodities, cfg.k_paths)

    nodes_df.to_csv(data_raw / "nodes.csv", index=False)
    links_df.to_csv(data_raw / "links.csv", index=False)
    commodities_df.to_csv(data_raw / "commodities.csv", index=False)
    paths_df.to_csv(data_processed / "candidate_paths.csv", index=False)
    plot_topology(G, links_df, str(figures / "topology_capacity_latency.png"))

    train_demands, train_caps = generate_traffic_scenarios(G, commodities, cfg.train_scenarios, cfg.seed, "train")
    eval_demands, eval_caps = generate_traffic_scenarios(G, commodities, cfg.eval_scenarios, cfg.seed + 1, "eval")
    train_demands.to_csv(data_processed / "train_traffic_scenarios.csv", index=False)
    train_caps.to_csv(data_processed / "train_capacity_scenarios.csv", index=False)
    eval_demands.to_csv(data_processed / "eval_traffic_scenarios.csv", index=False)
    eval_caps.to_csv(data_processed / "eval_capacity_scenarios.csv", index=False)
    plot_traffic_profile(train_demands, str(figures / "traffic_profile_train.png"))

    train_sids = sorted(train_demands["scenario_id"].unique().tolist())
    eval_sids = sorted(eval_demands["scenario_id"].unique().tolist())

    # Baselines and LP models.
    solutions = [
        shortest_path_solution(paths_df),
        ecmp_solution(paths_df),
        latency_risk_balanced_solution(paths_df),
        greedy_mean_solution(paths_df, links_df, train_demands, train_caps, train_sids),
    ]

    # Mean deterministic LP: collapse training demand/capacity into one scenario.
    mean_demand_rows = []
    for c in commodities_df["commodity_id"]:
        mean_demand_rows.append({
            "scenario_id": "mean_0000",
            "hour": 12.0,
            "hotspot_region": "mean",
            "commodity_id": c,
            "demand_gbps": train_demands[train_demands["commodity_id"] == c]["demand_gbps"].mean(),
        })
    mean_cap_rows = []
    for e in links_df["edge"]:
        mean_cap_rows.append({
            "scenario_id": "mean_0000",
            "edge": e,
            "capacity_factor": train_caps[train_caps["edge"] == e]["capacity_factor"].mean(),
            "event": "mean",
        })
    mean_demands = pd.DataFrame(mean_demand_rows)
    mean_caps = pd.DataFrame(mean_cap_rows)
    mean_lp = solve_risk_aware_lp(
        "MeanDemand-LP", paths_df, links_df, mean_demands, mean_caps, ["mean_0000"],
        beta=cfg.beta_cvar, rho=0.0, overflow_weight=cfg.overflow_weight,
        delay_weight=cfg.delay_weight, theta_weight=cfg.theta_weight,
        solver_method=cfg.solver_method,
    )
    robust_lp = solve_risk_aware_lp(
        "RobustCVaR-LP", paths_df, links_df, train_demands, train_caps, train_sids,
        beta=cfg.beta_cvar, rho=cfg.robust_rho, overflow_weight=cfg.overflow_weight,
        delay_weight=cfg.delay_weight, theta_weight=cfg.theta_weight,
        solver_method=cfg.solver_method,
    )
    solutions.extend([mean_lp, robust_lp])

    for sol in solutions:
        sol.y.to_csv(results / f"routing_policy_{sol.name}.csv", index=False)

    # Evaluate all fixed policies on out-of-sample scenarios.
    scenario_eval_frames = []
    edge_eval_frames = []
    for sol in solutions:
        scen, edge = evaluate_solution(sol, paths_df, links_df, eval_demands, eval_caps, eval_sids, beta=cfg.beta_cvar)
        scenario_eval_frames.append(scen)
        edge_eval_frames.append(edge)

    # Oracle per scenario gives an optimistic lower-bound benchmark.
    oracle_policy_frames = []
    oracle_scenario_frames = []
    oracle_edge_frames = []
    for sid in eval_sids:
        one_dem = eval_demands[eval_demands["scenario_id"] == sid]
        one_cap = eval_caps[eval_caps["scenario_id"] == sid]
        oracle = solve_risk_aware_lp(
            "OraclePerScenarioLP", paths_df, links_df, one_dem, one_cap, [sid],
            beta=cfg.beta_cvar, rho=0.0, overflow_weight=cfg.overflow_weight,
            delay_weight=cfg.delay_weight, theta_weight=cfg.theta_weight,
            solver_method=cfg.solver_method,
        )
        oracle.y["oracle_for_scenario"] = sid
        oracle_policy_frames.append(oracle.y)
        scen, edge = evaluate_solution(oracle, paths_df, links_df, one_dem, one_cap, [sid], beta=cfg.beta_cvar)
        oracle_scenario_frames.append(scen)
        oracle_edge_frames.append(edge)
    oracle_policies = pd.concat(oracle_policy_frames, ignore_index=True)
    oracle_policies.to_csv(results / "routing_policy_OraclePerScenarioLP_by_scenario.csv", index=False)
    scenario_eval_frames.append(pd.concat(oracle_scenario_frames, ignore_index=True))
    edge_eval_frames.append(pd.concat(oracle_edge_frames, ignore_index=True))

    scenario_eval = pd.concat(scenario_eval_frames, ignore_index=True)
    edge_eval = pd.concat(edge_eval_frames, ignore_index=True)
    summary = summarize_metrics(scenario_eval, beta=cfg.beta_cvar)
    scenario_eval.to_csv(results / "scenario_level_evaluation.csv", index=False)
    edge_eval.to_csv(results / "edge_level_evaluation.csv", index=False)
    summary.to_csv(results / "summary_metrics.csv", index=False)

    # Risk frontier.
    frontier_rows = []
    for rho in [0.0, 0.25, 0.75, 1.5, 2.0, 3.0, 5.0]:
        sol = solve_risk_aware_lp(
            f"FrontierRho{rho}", paths_df, links_df, train_demands, train_caps, train_sids,
            beta=cfg.beta_cvar, rho=rho, overflow_weight=cfg.overflow_weight,
            delay_weight=cfg.delay_weight, theta_weight=cfg.theta_weight,
            solver_method=cfg.solver_method,
        )
        scen, _ = evaluate_solution(sol, paths_df, links_df, eval_demands, eval_caps, eval_sids, beta=cfg.beta_cvar)
        summ = summarize_metrics(scen, beta=cfg.beta_cvar).iloc[0].to_dict()
        summ["rho"] = rho
        summ["lp_objective"] = sol.objective_value
        frontier_rows.append(summ)
    frontier_df = pd.DataFrame(frontier_rows).sort_values("rho")
    frontier_df.to_csv(results / "risk_frontier.csv", index=False)

    # Figures.
    bar_metric(summary, "mean_max_utilization", "mean max utilization", "Out-of-sample congestion: mean max utilization", str(figures / "comparison_mean_max_utilization.png"))
    bar_metric(summary, "cvar90_overflow_norm", "CVaR90 overflow severity", "Tail-risk comparison: CVaR90 overflow", str(figures / "comparison_cvar90_overflow.png"))
    bar_metric(summary, "overload_rate", "fraction of scenarios", "Out-of-sample overload rate", str(figures / "comparison_overload_rate.png"))
    bar_metric(summary, "mean_normalized_delay_ms", "mean delay per Gbps-weighted path (ms)", "Latency trade-off", str(figures / "comparison_delay.png"))
    plot_frontier(frontier_df, str(figures / "risk_frontier_cvar90_overflow.png"))
    plot_heatmap(edge_eval, "ShortestPath", str(figures / "heatmap_shortest_path_utilization.png"))
    plot_heatmap(edge_eval, "RobustCVaR-LP", str(figures / "heatmap_robust_cvar_utilization.png"))

    _write_json(results / "model_metadata.json", {
        "config": cfg.__dict__,
        "mean_lp": {"status": mean_lp.status, "message": mean_lp.message, "objective": mean_lp.objective_value, **mean_lp.metadata},
        "robust_lp": {"status": robust_lp.status, "message": robust_lp.message, "objective": robust_lp.objective_value, **robust_lp.metadata},
        "artifact_note": "All evaluation metrics are computed out-of-sample on eval scenarios generated with a different seed.",
    })
    print("Wrote project artifacts to", root)
    print(summary.to_string(index=False))
    return summary

if __name__ == "__main__":
    run_project(Path(__file__).resolve().parents[2])
