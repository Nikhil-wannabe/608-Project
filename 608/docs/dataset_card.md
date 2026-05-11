# Dataset Card

## Name
Synthetic Robust SDN Traffic Engineering Dataset

## Purpose
This dataset supports a graduate-level modeling and optimization project on robust traffic engineering in SDN-style WANs.

## Files

| File | Description |
|---|---|
| `data/raw/nodes.csv` | Node names, coordinates, and regions |
| `data/raw/links.csv` | Edge capacity, latency, and degradation risk |
| `data/raw/commodities.csv` | Source-destination demands with service class and priority |
| `data/processed/candidate_paths.csv` | Five latency-shortest simple paths per commodity |
| `data/processed/train_traffic_scenarios.csv` | Training demand scenarios |
| `data/processed/train_capacity_scenarios.csv` | Training link capacity factors |
| `data/processed/eval_traffic_scenarios.csv` | Out-of-sample evaluation demand scenarios |
| `data/processed/eval_capacity_scenarios.csv` | Out-of-sample evaluation link capacity factors |

## Size

- Nodes: 11
- Links: 20
- Commodities: 12
- Candidate paths: 60
- Training scenarios: 140
- Evaluation scenarios: 50

## Generation process
Traffic demand combines:

- commodity base demand,
- source/destination regional diurnal pattern,
- global load multiplier,
- regional hotspot multiplier,
- lognormal commodity noise,
- low-probability demand shocks.

Capacity scenarios combine:

- nominal link capacity,
- risk-weighted mild degradation,
- risk-weighted severe degradation.

## Intended use
Testing robust, stochastic, and risk-aware routing optimization methods.

## Not intended use
This dataset is not real ISP telemetry and should not be presented as such. It is a controlled benchmark. Lying about data provenance is how projects become cursed.
