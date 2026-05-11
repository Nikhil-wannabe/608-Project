# Sanity Check Report

## Executive verdict
This rebuilt project is academically stronger and more defensible than the earlier RL-only version. The centerpiece is now a convex robust optimization model with CVaR tail-risk control, supported by generated datasets, solver outputs, and out-of-sample evaluation.

## Checks passed

| Check | Result | Evidence |
|---|---|---|
| Solo project framing | PASS | Docs and slide source name only Nikhil Bramhandam |
| Non-toy model | PASS | Scenario-based CVaR LP with splittable multi-commodity flow |
| Actual dataset artifacts | PASS | CSV files under `data/raw` and `data/processed` |
| Reproducible run | PASS | `python scripts/run_all.py` regenerates outputs |
| Out-of-sample evaluation | PASS | Training seed and evaluation seed differ |
| Oracle not oversold | PASS | Oracle labeled as benchmark, not deployable policy |
| Convexity claim accurate | PASS | LP variables and constraints are linear |
| Results plausible | PASS | Shortest path has low delay but high overload; robust LP reduces tail risk |

## Numerical sanity

- ShortestPath CVaR90 overflow: 5.677
- RobustCVaR-LP CVaR90 overflow: 3.086
- Relative CVaR90 improvement over ShortestPath: 45.6%
- Relative CVaR90 improvement over MeanDemand-LP: 15.8%
- OraclePerScenarioLP CVaR90 overflow: 2.740

## Interpretation discipline
Say this:

> RobustCVaR-LP is the strongest deployable fixed policy in the experiment and substantially reduces out-of-sample tail congestion relative to static and mean-demand baselines.

Do not say this:

> The model solves SDN traffic engineering globally for all real networks.

That would be nonsense with a blazer on.
