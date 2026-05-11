# Technical Report Source

## Project title
Risk-Aware Robust Traffic Engineering for Software-Defined Networks using CVaR-Constrained Multi-Commodity Flow

## Student
Nikhil Bramhandam

## Course alignment
This project is built for EE 608 Applied Modeling and Optimization. The final submission required by the course is a slide-deck-style final report, but this package contains the underlying technical artifacts: model, generated dataset, optimization code, evaluation outputs, figures, and slide content source.

## Abstract
Software-defined networking gives a controller a global view of the network and therefore makes traffic engineering a natural optimization problem. This project models traffic engineering as a stochastic candidate-path multi-commodity flow problem. Instead of optimizing only the mean traffic matrix, the final model optimizes routing fractions against a distribution of generated demand and link-degradation scenarios. The objective combines peak utilization, capacity overflow, latency, and Conditional Value-at-Risk (CVaR) of overload severity. The resulting optimization problem is a linear program solved with SciPy/HiGHS. Out-of-sample evaluation shows that the robust CVaR policy reduces congestion and tail-risk relative to shortest-path routing, ECMP, a latency-risk heuristic, a greedy minimax heuristic, and a deterministic mean-demand LP.

## Problem description
Static shortest-path routing minimizes path latency but can overload central links when traffic demands shift. In an SDN-style WAN, the controller can split commodities across candidate paths and update forwarding behavior centrally. The project asks:

> Can a robust optimization policy reduce congestion under uncertain traffic and link degradation while keeping latency reasonable?

This is an optimization problem because routing decisions must satisfy demand assignment constraints while minimizing a network-wide cost under capacity uncertainty.

## Dataset design
The dataset is synthetic but structured, not random filler. It contains:

- 11 SDN/WAN nodes.
- 20 undirected links with capacity, latency, and risk weights.
- 12 source-destination commodities.
- 60 candidate paths, generated as the first 5 latency-shortest simple paths per commodity.
- 140 training scenarios.
- 50 out-of-sample evaluation scenarios.

Traffic generation includes diurnal load, regional hotspots, lognormal noise, occasional shocks, and link degradation events. This is meant to approximate the type of uncertainty that makes robust optimization useful, without pretending to be an ISP-grade private trace. Because apparently fabricating “real data” would be frowned upon by civilization.

## Decision variables
For each commodity `k` and candidate path `p`, define:

```text
y_kp ∈ [0, 1]
```

where `y_kp` is the fraction of commodity `k` routed on path `p`. The model is splittable candidate-path routing.

For each scenario `s`, define:

```text
θ_s ≥ 0
```

where `θ_s` upper-bounds the maximum link utilization in scenario `s`.

For each scenario `s` and edge `e`, define:

```text
z_se ≥ 0
```

where `z_se` is capacity overflow slack.

For CVaR linearization:

```text
η ≥ 0, ξ_s ≥ 0
```

## Core constraints
Each commodity must be fully assigned across its candidate paths:

```text
Σ_p y_kp = 1        for every commodity k
```

For each scenario and link, the selected paths induce load:

```text
L_se(y) = Σ_k Σ_p A_ekp d_sk y_kp
```

where `A_ekp = 1` if edge `e` lies on path `p` for commodity `k`, otherwise 0.

Peak utilization constraint:

```text
L_se(y) ≤ C_se θ_s
```

Overflow slack constraint:

```text
L_se(y) - z_se ≤ C_se
```

CVaR tail-risk linearization uses scenario overflow severity:

```text
q_s = Σ_e z_se / C_e
q_s - η - ξ_s ≤ 0
```

## Objective function
The final robust model solves:

```text
minimize
    (1/S) Σ_s θ_s
  + α (1/(S|E|)) Σ_s Σ_e z_se
  + δ Σ_k Σ_p E[d_sk] ℓ_kp y_kp
  + ρ [ η + (1/((1-β)S)) Σ_s ξ_s ]
```

where:

- `θ_s` controls worst-link utilization,
- `z_se` penalizes overflow,
- `ℓ_kp` is candidate path latency,
- `β = 0.90` for CVaR90,
- `ρ` controls tail-risk aversion.

This is a linear program because the routing fractions, utilization bounds, overflow slacks, and CVaR auxiliary variables enter linearly. No fake “deep learning solves everything” confetti was harmed.

## Methods compared

1. **ShortestPath**: all demand uses the first latency-shortest path.
2. **ECMP-5Path**: equal split across five candidate paths.
3. **LatencyRiskSoftmax**: heuristic split using path latency and path risk.
4. **GreedyMeanMinimax**: routes largest mean demands first to minimize projected maximum utilization.
5. **MeanDemand-LP**: deterministic LP optimized for the average training scenario.
6. **RobustCVaR-LP**: scenario-based robust LP with CVaR90 tail-risk penalty.
7. **OraclePerScenarioLP**: per-scenario LP solved with test demand known in advance. This is an optimistic lower bound, not a deployable policy.

## Results

| Solution | Mean max util. | P95 max util. | Mean overflow | CVaR90 overflow | Overload rate | Mean delay |
|---|---:|---:|---:|---:|---:|---:|
| OraclePerScenarioLP | 0.973 | 1.548 | 0.313 | 2.740 | 26.0% | 44.733 |
| RobustCVaR-LP | 1.077 | 1.654 | 0.430 | 3.086 | 58.0% | 46.607 |
| MeanDemand-LP | 1.193 | 1.926 | 0.607 | 3.667 | 68.0% | 44.373 |
| GreedyMeanMinimax | 1.243 | 1.862 | 0.699 | 3.824 | 74.0% | 47.224 |
| LatencyRiskSoftmax | 1.333 | 2.062 | 0.780 | 4.041 | 88.0% | 45.387 |
| ECMP-5Path | 1.314 | 1.746 | 0.973 | 4.649 | 84.0% | 48.081 |
| ShortestPath | 1.769 | 2.859 | 1.765 | 5.677 | 100.0% | 43.680 |

## Interpretation
The robust CVaR LP is the strongest deployable fixed policy. It lowers mean maximum utilization from 1.769 under shortest-path routing to 1.077, and lowers CVaR90 overflow from 5.677 to 3.086. Compared with the mean-demand LP, robust optimization improves tail-risk from 3.667 to 3.086.

The oracle remains better because it is allowed to see the test scenario before optimizing. That is not a practical controller; it is a benchmark. The deployable comparison is RobustCVaR-LP versus static, heuristic, and mean-demand policies.

## Risk frontier

| ρ | Mean max util. | CVaR90 overflow | Mean delay |
|---:|---:|---:|---:|
| 0.00 | 1.071 | 3.155 | 46.203 |
| 0.25 | 1.071 | 3.134 | 46.378 |
| 0.75 | 1.074 | 3.106 | 46.437 |
| 1.50 | 1.075 | 3.095 | 46.483 |
| 2.00 | 1.077 | 3.086 | 46.607 |
| 3.00 | 1.082 | 3.059 | 46.779 |
| 5.00 | 1.089 | 3.043 | 46.943 |

The frontier shows the expected trade-off: increasing risk aversion generally reduces tail overflow but may increase route latency because the optimizer avoids fragile low-latency bottlenecks.

## Figures generated

- `figures/topology_capacity_latency.png`
- `figures/traffic_profile_train.png`
- `figures/comparison_mean_max_utilization.png`
- `figures/comparison_cvar90_overflow.png`
- `figures/comparison_overload_rate.png`
- `figures/comparison_delay.png`
- `figures/risk_frontier_cvar90_overflow.png`
- `figures/risk_frontier_cvar90_overflow_delay.png`
- `figures/heatmap_shortest_path_utilization.png`
- `figures/heatmap_robust_cvar_utilization.png`

## Sanity checks

- The model is convex after choosing splittable candidate-path routing.
- The feasible set is nonempty because every commodity has at least one candidate path and overflow slack prevents infeasibility under stress.
- Evaluation is out-of-sample: training scenarios and evaluation scenarios use different random seeds.
- OraclePerScenarioLP is labeled correctly as an optimistic benchmark, not a real controller.
- ShortestPath has lower delay but much worse congestion, which is exactly the expected trade-off.

## Limitations

- Synthetic traffic is not a replacement for real WAN traces.
- The model uses splittable routing fractions, which assumes SDN forwarding can implement flow splitting or traffic classes.
- Link degradation is modeled statistically, not from measured hardware telemetry.
- Candidate paths are limited to five per commodity.
- The model is centralized and does not include controller delay or flow-rule installation overhead.

## Future work

- Replace synthetic demand with real traffic matrices.
- Add OpenFlow/Mininet prototype validation.
- Add integer or mixed-integer unsplittable routing variants.
- Add robust optimization under full link failures, not only degradation.
- Compare against commercial solver MILP formulations.
- Add online receding-horizon re-optimization.

## References

1. IRTF RFC 7426, Software-Defined Networking: Layers and Architecture Terminology. https://datatracker.ietf.org/doc/html/rfc7426
2. S. Jain et al., “B4: Experience with a Globally-Deployed Software Defined WAN,” ACM SIGCOMM, 2013. https://research.google/pubs/b4-experience-with-a-globally-deployed-software-defined-wan/
3. B. Fortz and M. Thorup, “Internet Traffic Engineering by Optimizing OSPF Weights,” IEEE INFOCOM, 2000. https://www.cs.cornell.edu/courses/cs619/2004fa/documents/ospf_opt.pdf
4. R. T. Rockafellar and S. Uryasev, “Optimization of Conditional Value-at-Risk,” 2000. https://sites.math.washington.edu/~rtr/papers/rtr179-CVaR1.pdf
5. SciPy documentation, `scipy.optimize.linprog(method='highs')`. https://docs.scipy.org/doc/scipy/reference/optimize.linprog-highs.html
6. NetworkX documentation, `shortest_simple_paths`. https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.simple_paths.shortest_simple_paths.html
