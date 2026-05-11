# 20-Slide Content Source

Project: Risk-Aware Robust Traffic Engineering for Software-Defined Networks using CVaR-Constrained Multi-Commodity Flow
Student: Nikhil Bramhandam
Course: EE 608 Applied Modeling and Optimization

## Presentation style

- Academic-tech, not startup confetti.
- Palette: dark navy, white, cyan/teal accents.
- Use one visual per slide.
- Keep math readable. Do not dump equations like the audience personally insulted you.
- Recommended figures: topology, traffic profile, comparison bars, risk frontier, heatmaps.

---

## Slide 1 — Title

**Risk-Aware Robust Traffic Engineering for Software-Defined Networks**

Subtitle: CVaR-Constrained Multi-Commodity Flow under Traffic and Capacity Uncertainty

Nikhil Bramhandam
EE 608 Applied Modeling and Optimization
GitHub: [insert link]

Visual: `figures/topology_capacity_latency.png`

---

## Slide 2 — Individual Contribution

This project was completed individually by Nikhil Bramhandam.

Contributions:

- Defined the robust optimization model.
- Designed the synthetic SDN/WAN dataset generator.
- Implemented candidate-path routing and LP solvers.
- Built baselines and oracle benchmark.
- Ran out-of-sample evaluation and generated figures.
- Prepared final technical interpretation and slide content.

Visual: contribution checklist.

---

## Slide 3 — Problem Description

Shortest-path routing minimizes delay but often overloads bottleneck links when traffic shifts.

This project studies adaptive traffic engineering for SDN-style WANs.

Goal:

> Select routing fractions across candidate paths to reduce congestion and tail-risk under uncertain demand and link degradation.

Why it matters:

- WAN demand changes over time.
- Link capacity can degrade.
- SDN controllers can centrally manage routing.
- Robust optimization gives safer decisions than optimizing only an average case.

Visual: congested shortest path vs balanced routing.

---

## Slide 4 — Optimization Model

Decision variable:

```text
y_kp ∈ [0, 1]
```

`y_kp` is the fraction of commodity `k` assigned to candidate path `p`.

Objective:

```text
minimize
    mean peak utilization
  + overflow penalty
  + latency penalty
  + CVaR90 overflow penalty
```

Core constraints:

```text
Σ_p y_kp = 1
L_se(y) ≤ C_se θ_s
L_se(y) - z_se ≤ C_se
q_s - η - ξ_s ≤ 0
```

Visual: equation block + path-flow diagram.

---

## Slide 5 — Proposed Solution Overview

Pipeline:

1. Build SDN/WAN topology.
2. Generate source-destination commodities.
3. Generate five candidate paths per commodity.
4. Generate stochastic demand and capacity scenarios.
5. Solve robust CVaR linear program.
6. Evaluate out-of-sample against baselines and oracle.

Visual: system pipeline.

---

## Slide 6 — Dataset and Scenario Design

Synthetic but structured dataset:

- 11 nodes.
- 20 links.
- 12 commodities.
- 60 candidate paths.
- 140 training scenarios.
- 50 evaluation scenarios.

Scenario uncertainty includes:

- diurnal demand variation,
- regional hotspots,
- lognormal traffic noise,
- demand shocks,
- risk-weighted link degradation.

Visual: `figures/traffic_profile_train.png`

---

## Slide 7 — Feasible Set

Feasible set:

```text
Y = { y | Σ_p y_kp = 1, y_kp ≥ 0 for every commodity k }
```

Interpretation:

- Every commodity must be completely routed.
- Flow can be split over candidate paths.
- Overflow slack keeps stressed scenarios mathematically feasible.
- The optimizer is still penalized heavily for overflow.

Convexity:

The feasible set is a product of simplices, so it is convex.

---

## Slide 8 — Convexity and Solvability

The final model is a linear program.

Why:

- routing variables are continuous fractions;
- load is linear in routing fractions;
- peak utilization is modeled with linear upper-bound variables;
- overflow is modeled with linear slack variables;
- CVaR is linearized using auxiliary variables.

Conclusion:

The model is convex and numerically solvable using LP solvers.

Visual: convex LP structure diagram.

---

## Slide 9 — CVaR Tail-Risk Modeling

Average-case optimization can hide rare but severe overload events.

CVaR90 focuses on the worst 10% of overflow outcomes.

CVaR linearization:

```text
CVaR_β(q) = η + 1/((1-β)S) Σ_s ξ_s
ξ_s ≥ q_s - η
ξ_s ≥ 0
```

Reason for using CVaR:

It directly penalizes tail congestion rather than only mean congestion.

---

## Slide 10 — Compared Methods

Methods:

1. ShortestPath
2. ECMP-5Path
3. LatencyRiskSoftmax
4. GreedyMeanMinimax
5. MeanDemand-LP
6. RobustCVaR-LP
7. OraclePerScenarioLP

Important:

OraclePerScenarioLP is not deployable. It is an optimistic benchmark because it sees the test scenario in advance.

Visual: method comparison ladder.

---

## Slide 11 — Validation Method

Validation design:

- Train/optimize on 140 generated scenarios.
- Evaluate on 50 unseen scenarios.
- Use identical evaluation scenarios for all methods.
- Report congestion, delay, overload, and tail-risk metrics.

Metrics:

- mean maximum utilization,
- p95 maximum utilization,
- mean overflow,
- CVaR90 overflow,
- overload rate,
- mean normalized delay.

---

## Slide 12 — Main Result: Mean Max Utilization

Mean max utilization:

- ShortestPath: 1.769
- MeanDemand-LP: 1.193
- RobustCVaR-LP: 1.077
- OraclePerScenarioLP: 0.973

Interpretation:

RobustCVaR-LP substantially reduces congestion compared with static shortest-path routing.

Visual: `figures/comparison_mean_max_utilization.png`

---

## Slide 13 — Main Result: Tail Overflow Risk

CVaR90 overflow severity:

- ShortestPath: 5.677
- MeanDemand-LP: 3.667
- RobustCVaR-LP: 3.086
- OraclePerScenarioLP: 2.740

Interpretation:

Robust optimization improves worst-case tail behavior compared with average-case optimization.

Visual: `figures/comparison_cvar90_overflow.png`

---

## Slide 14 — Main Result: Overload Rate

Out-of-sample overload rate:

- ShortestPath: 100.0%
- MeanDemand-LP: 68.0%
- RobustCVaR-LP: 58.0%
- OraclePerScenarioLP: 26.0%

Interpretation:

The robust policy does not eliminate overload, but it sharply reduces it under uncertainty.

Visual: `figures/comparison_overload_rate.png`

---

## Slide 15 — Heatmap Evidence

ShortestPath concentrates traffic on low-latency bottlenecks.

RobustCVaR-LP spreads traffic across alternate paths to reduce bottleneck pressure.

Use side-by-side visuals:

- `figures/heatmap_shortest_path_utilization.png`
- `figures/heatmap_robust_cvar_utilization.png`

Key message:

The improvement is structural, not just a lucky average.

---

## Slide 16 — Key Insight 1

Optimizing for average demand is not enough.

MeanDemand-LP improves over simple routing but remains exposed to tail scenarios.

Evidence:

- MeanDemand-LP CVaR90 overflow: 3.667
- RobustCVaR-LP CVaR90 overflow: 3.086

Conclusion:

Tail-risk modeling changes the routing policy in useful ways.

---

## Slide 17 — Key Insight 2

There is a congestion-latency trade-off.

ShortestPath has low delay but high overload.
RobustCVaR-LP accepts slightly higher latency to reduce congestion risk.

Evidence:

- ShortestPath mean delay: 43.680 ms
- RobustCVaR-LP mean delay: 46.607 ms

Visual: `figures/comparison_delay.png`

---

## Slide 18 — Major Conclusion 1

The proposed robust CVaR optimization model is viable for the simulated SDN traffic-engineering problem.

It is stronger than shortest path, ECMP, heuristic routing, and mean-demand LP under out-of-sample uncertainty.

Most defensible claim:

> RobustCVaR-LP is the best deployable fixed policy tested in this experiment.

---

## Slide 19 — Major Conclusion 2

Limitations:

- Synthetic data, not real ISP traces.
- Splittable flow assumption.
- Small WAN topology.
- No live SDN controller deployment.
- Link failures modeled as degradation, not total outages.
- Candidate-path restriction may exclude better paths.

Conclusion:

The model is academically strong and reproducible, but not production validation.

---

## Slide 20 — Future Work

Future improvements:

- Use real traffic matrices.
- Add Mininet + Ryu/OpenDaylight deployment.
- Extend to mixed-integer unsplittable routing.
- Add full link-failure survivability constraints.
- Add online receding-horizon control.
- Compare against commercial MILP solvers.

Closing:

Robust SDN traffic engineering is a good fit for optimization because the controller can act centrally, uncertainty is measurable, and tail-risk matters more than pretty average-case numbers.
