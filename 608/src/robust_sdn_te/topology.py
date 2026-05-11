from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import networkx as nx
import pandas as pd

Edge = Tuple[str, str]

@dataclass(frozen=True)
class Commodity:
    commodity_id: str
    source: str
    target: str
    base_gbps: float
    class_name: str
    priority: float


def canonical_edge(u: str, v: str) -> Edge:
    return tuple(sorted((u, v)))  # type: ignore[return-value]


def build_topology() -> nx.Graph:
    """Builds a small but non-trivial SDN WAN-style topology.

    The graph is synthetic but deliberately designed to contain:
    - core/edge asymmetry,
    - multiple non-identical paths,
    - bottleneck-prone east-west links,
    - southern fallback routes.
    """
    G = nx.Graph()
    nodes = {
        "NYC": (0.92, 0.74, "east"),
        "NJC": (0.84, 0.66, "east"),
        "DC": (0.76, 0.50, "east"),
        "ATL": (0.66, 0.28, "south"),
        "MIA": (0.82, 0.07, "south"),
        "CHI": (0.52, 0.63, "central"),
        "DAL": (0.44, 0.30, "central"),
        "DEN": (0.32, 0.53, "west"),
        "SEA": (0.12, 0.82, "west"),
        "SF": (0.10, 0.55, "west"),
        "LA": (0.14, 0.25, "west"),
    }
    for node, (x, y, region) in nodes.items():
        G.add_node(node, x=x, y=y, region=region)

    # u, v, capacity_gbps, latency_ms, risk_weight
    links = [
        ("NYC", "NJC", 78, 2.0, 0.08),
        ("NYC", "CHI", 52, 16.0, 0.18),
        ("NYC", "DC", 58, 7.0, 0.14),
        ("NJC", "DC", 64, 4.5, 0.11),
        ("DC", "ATL", 50, 10.0, 0.15),
        ("ATL", "MIA", 40, 9.0, 0.24),
        ("ATL", "DAL", 48, 15.0, 0.20),
        ("CHI", "DC", 45, 13.0, 0.22),
        ("CHI", "DAL", 46, 14.5, 0.22),
        ("CHI", "DEN", 48, 18.0, 0.20),
        ("DAL", "DEN", 42, 13.0, 0.23),
        ("DEN", "SEA", 40, 23.0, 0.25),
        ("DEN", "SF", 45, 18.0, 0.21),
        ("DEN", "LA", 38, 19.0, 0.25),
        ("SEA", "SF", 42, 15.0, 0.20),
        ("SF", "LA", 55, 8.0, 0.16),
        ("LA", "DAL", 36, 22.0, 0.27),
        ("MIA", "DAL", 30, 24.0, 0.30),
        ("SF", "DAL", 32, 25.0, 0.32),
        ("SEA", "CHI", 34, 28.0, 0.31),
    ]
    for u, v, cap, lat, risk in links:
        G.add_edge(u, v, capacity_gbps=float(cap), latency_ms=float(lat), risk_weight=float(risk))
    return G


def build_commodities() -> List[Commodity]:
    return [
        Commodity("k01", "NYC", "LA", 20.0, "video", 1.2),
        Commodity("k02", "NJC", "SF", 18.0, "ai-sync", 1.4),
        Commodity("k03", "DC", "SEA", 14.0, "backup", 0.8),
        Commodity("k04", "MIA", "CHI", 13.0, "enterprise", 1.0),
        Commodity("k05", "ATL", "SF", 15.0, "analytics", 1.0),
        Commodity("k06", "DAL", "NYC", 17.0, "transactional", 1.5),
        Commodity("k07", "SEA", "MIA", 12.0, "bulk", 0.7),
        Commodity("k08", "LA", "DC", 16.0, "interactive", 1.3),
        Commodity("k09", "SF", "CHI", 13.0, "cache-fill", 0.9),
        Commodity("k10", "DEN", "NJC", 11.0, "enterprise", 1.1),
        Commodity("k11", "MIA", "SEA", 10.0, "backup", 0.7),
        Commodity("k12", "CHI", "LA", 16.0, "video", 1.2),
    ]


def graph_to_frames(G: nx.Graph, commodities: List[Commodity]):
    node_rows = []
    for n, data in G.nodes(data=True):
        node_rows.append({"node": n, **data})
    link_rows = []
    for i, (u, v, data) in enumerate(G.edges(data=True), start=1):
        link_rows.append({
            "edge_id": f"e{i:02d}",
            "u": u,
            "v": v,
            "edge": "--".join(canonical_edge(u, v)),
            "capacity_gbps": data["capacity_gbps"],
            "latency_ms": data["latency_ms"],
            "risk_weight": data["risk_weight"],
        })
    demand_rows = [c.__dict__ for c in commodities]
    return pd.DataFrame(node_rows), pd.DataFrame(link_rows), pd.DataFrame(demand_rows)
