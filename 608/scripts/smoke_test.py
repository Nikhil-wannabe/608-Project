from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
required = [
    'data/raw/nodes.csv',
    'data/raw/links.csv',
    'data/raw/commodities.csv',
    'data/processed/candidate_paths.csv',
    'data/processed/train_traffic_scenarios.csv',
    'data/processed/train_capacity_scenarios.csv',
    'data/processed/eval_traffic_scenarios.csv',
    'data/processed/eval_capacity_scenarios.csv',
    'results/summary_metrics.csv',
    'results/risk_frontier.csv',
    'docs/technical_report.md',
    'docs/slide_content_20.md',
]
missing = [p for p in required if not (ROOT / p).exists()]
if missing:
    raise SystemExit(f'Missing required artifacts: {missing}')

paths = pd.read_csv(ROOT / 'data/processed/candidate_paths.csv')
counts = paths.groupby('commodity_id')['path_id'].count()
if not (counts == 5).all():
    raise SystemExit('Each commodity must have exactly five candidate paths.')

summary = pd.read_csv(ROOT / 'results/summary_metrics.csv')
required_solutions = {
    'ShortestPath', 'ECMP-5Path', 'LatencyRiskSoftmax', 'GreedyMeanMinimax',
    'MeanDemand-LP', 'RobustCVaR-LP', 'OraclePerScenarioLP'
}
actual = set(summary['solution'])
if not required_solutions.issubset(actual):
    raise SystemExit(f'Missing solution rows: {required_solutions - actual}')

sp = summary[summary.solution == 'ShortestPath'].iloc[0]
rob = summary[summary.solution == 'RobustCVaR-LP'].iloc[0]
if not rob.cvar90_overflow_norm < sp.cvar90_overflow_norm:
    raise SystemExit('Robust CVaR LP should reduce CVaR overflow vs shortest path in this benchmark.')

print('SMOKE TEST PASSED: core artifacts and sanity checks are valid.')
