from dataclasses import dataclass

@dataclass(frozen=True)
class ExperimentConfig:
    seed: int = 608
    k_paths: int = 5
    train_scenarios: int = 140
    eval_scenarios: int = 50
    beta_cvar: float = 0.90
    robust_rho: float = 2.0
    overflow_weight: float = 6.0
    delay_weight: float = 0.0009
    theta_weight: float = 1.0
    solver_method: str = "highs"
