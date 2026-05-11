# EE 608 Project Artifacts: Risk-Aware Robust SDN Traffic Engineering

This package contains a complete reproducible optimization and modeling project for EE 608.
It does **not** contain a final slide deck. It contains the actual technical artifacts needed to build one.

## Project title
**Risk-Aware Robust Traffic Engineering for Software-Defined Networks using CVaR-Constrained Multi-Commodity Flow**

## Why this version is stronger
The earlier project was a basic RL simulation. This version is a graduate-level optimization project:

- stochastic traffic scenarios, not one toy matrix;
- link degradation scenarios, not clean fantasy-network nonsense;
- candidate-path multi-commodity flow;
- convex scenario-based LP;
- CVaR tail-risk objective;
- out-of-sample evaluation;
- oracle lower-bound benchmark;
- risk frontier analysis;
- reproducible datasets and figures.

## Run
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/run_all.py
```

## Main outputs

- `data/raw/nodes.csv`
- `data/raw/links.csv`
- `data/raw/commodities.csv`
- `data/processed/candidate_paths.csv`
- `data/processed/train_traffic_scenarios.csv`
- `data/processed/train_capacity_scenarios.csv`
- `data/processed/eval_traffic_scenarios.csv`
- `data/processed/eval_capacity_scenarios.csv`
- `results/summary_metrics.csv`
- `results/scenario_level_evaluation.csv`
- `results/edge_level_evaluation.csv`
- `results/risk_frontier.csv`
- `figures/*.png`
- `docs/technical_report.md`
- `docs/slide_content_20.md`

## Methods compared

1. ShortestPath
2. ECMP-5Path
3. LatencyRiskSoftmax
4. GreedyMeanMinimax
5. MeanDemand-LP
6. RobustCVaR-LP
7. OraclePerScenarioLP

## Correct claim
RobustCVaR-LP gives a strong non-anticipative out-of-sample policy with lower tail risk than static routing baselines. It does **not** beat the oracle per-scenario LP, because the oracle sees each test scenario before routing. That would be cheating dressed in a lab coat.
