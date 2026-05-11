from __future__ import annotations

import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt


def plot_topology(G: nx.Graph, links_df: pd.DataFrame, out_path: str):
    pos = {n: (G.nodes[n]["x"], G.nodes[n]["y"]) for n in G.nodes}
    plt.figure(figsize=(10, 6))
    widths = [max(1.0, G.edges[e]["capacity_gbps"] / 18.0) for e in G.edges]
    nx.draw_networkx_edges(G, pos, width=widths, alpha=0.65)
    nx.draw_networkx_nodes(G, pos, node_size=900)
    nx.draw_networkx_labels(G, pos, font_size=10)
    edge_labels = {(u, v): f"{int(d['capacity_gbps'])}G/{int(d['latency_ms'])}ms" for u, v, d in G.edges(data=True)}
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=7)
    plt.title("Synthetic SDN WAN topology: capacity/latency labels")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close()


def bar_metric(summary: pd.DataFrame, metric: str, ylabel: str, title: str, out_path: str):
    plt.figure(figsize=(10.5, 5.8))
    labels = summary["solution"].tolist()
    values = summary[metric].to_numpy(dtype=float)
    plt.bar(labels, values)
    plt.xticks(rotation=35, ha="right")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close()


def plot_frontier(frontier_df: pd.DataFrame, out_path: str):
    plt.figure(figsize=(8.5, 5.6))
    plt.plot(frontier_df["rho"], frontier_df["mean_normalized_delay_ms"], marker="o", label="delay")
    plt.xlabel("CVaR risk weight ρ")
    plt.ylabel("Mean normalized delay (ms)")
    plt.title("Latency trade-off as risk penalty increases")
    plt.tight_layout()
    plt.savefig(out_path.replace(".png", "_delay.png"), dpi=220)
    plt.close()

    plt.figure(figsize=(8.5, 5.6))
    plt.plot(frontier_df["rho"], frontier_df["cvar90_overflow_norm"], marker="o")
    plt.xlabel("CVaR risk weight ρ")
    plt.ylabel("CVaR90 overflow severity")
    plt.title("Risk frontier: tail overflow decreases as ρ increases")
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close()


def plot_heatmap(edge_eval_df: pd.DataFrame, solution: str, out_path: str):
    pivot = edge_eval_df[edge_eval_df["solution"] == solution].pivot_table(
        index="edge", columns="scenario_id", values="utilization", aggfunc="mean"
    )
    # Sort by mean utilization to make the bottleneck structure obvious.
    pivot = pivot.loc[pivot.mean(axis=1).sort_values(ascending=False).index]
    plt.figure(figsize=(12, 7))
    plt.imshow(pivot.to_numpy(), aspect="auto")
    plt.yticks(np.arange(len(pivot.index)), pivot.index, fontsize=7)
    plt.xticks([])
    plt.colorbar(label="utilization")
    plt.title(f"Edge utilization heatmap: {solution}")
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close()


def plot_traffic_profile(demand_df: pd.DataFrame, out_path: str):
    tmp = demand_df.groupby(["scenario_id", "hour"], as_index=False)["demand_gbps"].sum()
    plt.figure(figsize=(9, 5.3))
    plt.scatter(tmp["hour"], tmp["demand_gbps"], s=18, alpha=0.75)
    plt.xlabel("hour of day")
    plt.ylabel("total demand (Gbps)")
    plt.title("Synthetic traffic matrix profile with diurnal and burst variation")
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)
    plt.close()
