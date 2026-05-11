from __future__ import annotations

from typing import List, Tuple
import numpy as np
import pandas as pd
import networkx as nx

from .topology import Commodity, canonical_edge

REGION_PHASE = {"east": 0.05, "central": 0.28, "west": 0.45, "south": 0.18}
CLASS_MULT = {
    "video": 1.10,
    "ai-sync": 1.20,
    "backup": 0.75,
    "enterprise": 0.95,
    "analytics": 1.00,
    "transactional": 0.90,
    "bulk": 0.70,
    "interactive": 1.05,
    "cache-fill": 0.85,
}


def _diurnal(hour: float, phase: float) -> float:
    # Smooth demand curve with a daily peak and a smaller secondary peak.
    return 1.0 + 0.22 * np.sin(2 * np.pi * (hour / 24.0 - phase)) + 0.08 * np.sin(4 * np.pi * (hour / 24.0 - phase))


def generate_traffic_scenarios(
    G: nx.Graph,
    commodities: List[Commodity],
    n: int,
    seed: int,
    split: str,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    demand_rows = []
    edge_rows = []
    edges = [canonical_edge(u, v) for u, v in G.edges()]
    edge_labels = ["--".join(e) for e in edges]

    for s in range(n):
        scenario_id = f"{split}_{s:04d}"
        hour = float(rng.uniform(0, 24))
        global_load = float(rng.lognormal(mean=0.0, sigma=0.12))
        hotspot_region = rng.choice(["none", "east", "west", "central", "south"], p=[0.50, 0.17, 0.17, 0.08, 0.08])
        burst_scale = float(rng.lognormal(0.0, 0.18)) if hotspot_region != "none" else 1.0

        # Link degradation states: correlated with risk weights.
        for (u, v), edge_label in zip(edges, edge_labels):
            risk = float(G.edges[u, v]["risk_weight"])
            p_degrade = min(0.04 + risk * 0.13, 0.12)
            p_severe = min(0.01 + risk * 0.04, 0.035)
            r = rng.random()
            if r < p_severe:
                factor = float(rng.uniform(0.55, 0.72))
                event = "severe_degradation"
            elif r < p_severe + p_degrade:
                factor = float(rng.uniform(0.74, 0.90))
                event = "mild_degradation"
            else:
                factor = 1.0
                event = "normal"
            edge_rows.append({
                "scenario_id": scenario_id,
                "edge": edge_label,
                "capacity_factor": factor,
                "event": event,
            })

        for c in commodities:
            src_region = G.nodes[c.source]["region"]
            dst_region = G.nodes[c.target]["region"]
            region_factor = 0.5 * (_diurnal(hour, REGION_PHASE[src_region]) + _diurnal(hour, REGION_PHASE[dst_region]))
            class_factor = CLASS_MULT[c.class_name]
            hotspot = burst_scale if src_region == hotspot_region or dst_region == hotspot_region else 1.0
            noise = float(rng.lognormal(mean=-0.5 * 0.18**2, sigma=0.18))
            # Low probability shock to avoid toy Gaussian demands.
            shock = float(rng.uniform(1.25, 1.80)) if rng.random() < 0.05 else 1.0
            gbps = c.base_gbps * global_load * region_factor * class_factor * hotspot * noise * shock
            demand_rows.append({
                "scenario_id": scenario_id,
                "hour": hour,
                "hotspot_region": hotspot_region,
                "commodity_id": c.commodity_id,
                "demand_gbps": round(gbps, 4),
            })
    return pd.DataFrame(demand_rows), pd.DataFrame(edge_rows)
