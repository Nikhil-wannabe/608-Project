from __future__ import annotations

from itertools import islice
from typing import Dict, List, Tuple
import networkx as nx
import pandas as pd

from .topology import Commodity, canonical_edge


def path_edges(path: List[str]) -> List[Tuple[str, str]]:
    return [canonical_edge(path[i], path[i + 1]) for i in range(len(path) - 1)]


def path_latency(G: nx.Graph, path: List[str]) -> float:
    return float(sum(G.edges[u, v]["latency_ms"] for u, v in zip(path[:-1], path[1:])))


def path_risk(G: nx.Graph, path: List[str]) -> float:
    return float(sum(G.edges[u, v]["risk_weight"] for u, v in zip(path[:-1], path[1:])))


def generate_candidate_paths(G: nx.Graph, commodities: List[Commodity], k_paths: int = 5) -> pd.DataFrame:
    rows = []
    for c in commodities:
        simple_paths = list(islice(nx.shortest_simple_paths(G, c.source, c.target, weight="latency_ms"), k_paths))
        for rank, path in enumerate(simple_paths, start=1):
            edges = path_edges(path)
            rows.append({
                "commodity_id": c.commodity_id,
                "path_id": f"{c.commodity_id}_p{rank}",
                "rank": rank,
                "source": c.source,
                "target": c.target,
                "nodes": ">".join(path),
                "edges": "|".join(["--".join(e) for e in edges]),
                "hop_count": len(path) - 1,
                "latency_ms": path_latency(G, path),
                "path_risk": path_risk(G, path),
            })
    return pd.DataFrame(rows)
