import numpy as np
import pandas as pd

from src.config import DEFAULT_POLICY, DEFAULT_PRIORS


def _validate_finite(name: str, value: float) -> None:
    """Raise ValueError if a numeric parameter is NaN or infinite."""
    if not np.isfinite(value):
        raise ValueError(f"{name} must be finite.")


def _safe_unit_cost(annual_budget_eur: float, retained: np.ndarray) -> np.ndarray:
    """Compute fiscal cost per retained unit without zero-division warnings."""
    if annual_budget_eur == 0.0:
        return np.full_like(retained, np.nan, dtype=float)
    out = np.full_like(retained, np.inf, dtype=float)
    return np.divide(annual_budget_eur, retained, out=out, where=retained > 1e-9)


def simulate_retention(
    annual_budget_eur: float = DEFAULT_POLICY.enacted_annual_budget_eur,
    annual_grant_eur: float = DEFAULT_POLICY.max_annual_grant_eur,
    deadweight_loss_mean: float = DEFAULT_PRIORS.deadweight_loss_mean,
    deadweight_loss_sd: float = DEFAULT_PRIORS.deadweight_loss_sd,
    three_year_retention_mean: float = DEFAULT_PRIORS.three_year_retention_share_mean,
    three_year_retention_sd: float = DEFAULT_PRIORS.three_year_retention_share_sd,
    baseline_annual_outflow: float = DEFAULT_PRIORS.baseline_annual_youth_outflow,
    n_sim: int = DEFAULT_PRIORS.n_simulations,
    seed: int | None = DEFAULT_PRIORS.random_seed,
) -> pd.DataFrame:
    """
    Monte Carlo simulation of Sicily's Reddito di Restanza.

    Returns a DataFrame with one row per simulation draw covering:
      - max_recipients: budget ceiling assuming full annual payout
      - deadweight_loss: share of recipients who would have stayed anyway
      - net_year1_retained: additional youth staying in Year 1 due to the grant
      - three_year_retention_share: share of Year-1 marginal stayers still in Sicily at Year 3
      - net_year3_retained: additional youth still retained by Year 3 (non-delayed)
      - person_years_3yr: total net additional person-years over a 3-year window
                          (Year 1 marginal stayers + linear decay to Year 3)
      - outflow_reduction_pct_yr1: % drop in annual youth outflow (Year 1)
      - cost_per_yr1_retained: fiscal cost per net additional Year-1 stayer (€)
      - cost_per_yr3_retained: fiscal cost per net additional Year-3 stayer (€)
      - cost_per_person_year: fiscal cost per net additional person-year (€)
    """
    _validate_finite("annual_budget_eur", annual_budget_eur)
    _validate_finite("annual_grant_eur", annual_grant_eur)
    _validate_finite("deadweight_loss_mean", deadweight_loss_mean)
    _validate_finite("deadweight_loss_sd", deadweight_loss_sd)
    _validate_finite("three_year_retention_mean", three_year_retention_mean)
    _validate_finite("three_year_retention_sd", three_year_retention_sd)
    _validate_finite("baseline_annual_outflow", baseline_annual_outflow)

    if annual_budget_eur < 0:
        raise ValueError("annual_budget_eur must be non-negative.")
    if annual_grant_eur <= 0:
        raise ValueError("annual_grant_eur must be strictly positive.")
    if baseline_annual_outflow <= 0:
        raise ValueError("baseline_annual_outflow must be strictly positive.")
    if not (0.0 <= deadweight_loss_mean <= 1.0):
        raise ValueError("deadweight_loss_mean must be in [0, 1].")
    if deadweight_loss_sd < 0.0:
        raise ValueError("deadweight_loss_sd must be non-negative.")
    if not (0.0 <= three_year_retention_mean <= 1.0):
        raise ValueError("three_year_retention_mean must be in [0, 1].")
    if three_year_retention_sd < 0.0:
        raise ValueError("three_year_retention_sd must be non-negative.")
    if not isinstance(n_sim, (int, np.integer)) or isinstance(n_sim, bool) or n_sim <= 0:
        raise ValueError("n_sim must be a positive integer.")

    rng = np.random.default_rng(seed)

    max_recipients = annual_budget_eur / annual_grant_eur

    dwl = np.clip(
        rng.normal(deadweight_loss_mean, deadweight_loss_sd, size=n_sim),
        0.01,
        0.99,
    )
    yr3_share = np.clip(
        rng.normal(three_year_retention_mean, three_year_retention_sd, size=n_sim),
        0.01,
        1.0,
    )

    net_yr1 = max_recipients * (1.0 - dwl)
    net_yr3 = net_yr1 * yr3_share

    # Year 1: net_yr1; Year 2: midpoint between Year 1 and Year 3; Year 3: net_yr3
    net_yr2 = 0.5 * (net_yr1 + net_yr3)
    person_years_3yr = net_yr1 + net_yr2 + net_yr3

    outflow_reduction_pct_yr1 = (net_yr1 / baseline_annual_outflow) * 100.0

    cost_per_yr1 = _safe_unit_cost(annual_budget_eur, net_yr1)
    cost_per_yr3 = _safe_unit_cost(annual_budget_eur, net_yr3)
    cost_per_py = _safe_unit_cost(annual_budget_eur, person_years_3yr)

    return pd.DataFrame(
        {
            "max_recipients": np.full(n_sim, max_recipients),
            "deadweight_loss": dwl,
            "net_year1_retained": net_yr1,
            "three_year_retention_share": yr3_share,
            "net_year3_retained": net_yr3,
            "person_years_3yr": person_years_3yr,
            "outflow_reduction_pct_yr1": outflow_reduction_pct_yr1,
            "cost_per_yr1_retained": cost_per_yr1,
            "cost_per_yr3_retained": cost_per_yr3,
            "cost_per_person_year": cost_per_py,
        }
    )


def summarize_retention(df_sim: pd.DataFrame) -> dict[str, float]:
    """Return median and P10–P90 summary metrics from a simulation DataFrame."""
    required_cols = {
        "max_recipients",
        "net_year1_retained",
        "net_year3_retained",
        "person_years_3yr",
        "outflow_reduction_pct_yr1",
        "cost_per_yr1_retained",
        "cost_per_yr3_retained",
        "cost_per_person_year",
    }
    missing = required_cols - set(df_sim.columns)
    if missing:
        raise ValueError(f"df_sim missing required columns: {sorted(missing)}")
    if df_sim.empty:
        raise ValueError("df_sim must not be empty.")
    return {
        "max_recipients": float(df_sim["max_recipients"].iloc[0]),
        "net_yr1_p10": float(np.percentile(df_sim["net_year1_retained"], 10)),
        "net_yr1_median": float(np.percentile(df_sim["net_year1_retained"], 50)),
        "net_yr1_p90": float(np.percentile(df_sim["net_year1_retained"], 90)),
        "net_yr3_median": float(np.percentile(df_sim["net_year3_retained"], 50)),
        "person_years_3yr_median": float(np.percentile(df_sim["person_years_3yr"], 50)),
        "outflow_reduction_pct_yr1_median": float(
            np.percentile(df_sim["outflow_reduction_pct_yr1"], 50)
        ),
        "cost_per_yr1_median": float(
            np.percentile(df_sim["cost_per_yr1_retained"], 50)
        ),
        "cost_per_yr3_median": float(
            np.percentile(df_sim["cost_per_yr3_retained"], 50)
        ),
        "cost_per_person_year_median": float(
            np.percentile(df_sim["cost_per_person_year"], 50)
        ),
    }


def required_budget_for_outflow_target(
    target_reduction_pct: float,
    annual_grant_eur: float = DEFAULT_POLICY.max_annual_grant_eur,
    deadweight_loss: float = DEFAULT_PRIORS.deadweight_loss_mean,
    baseline_annual_outflow: float = DEFAULT_PRIORS.baseline_annual_youth_outflow,
) -> float:
    """
    Estimate the annual budget needed to cut Year-1 youth outflow by target_reduction_pct
    given a fixed annual grant and deadweight loss rate.
    """
    _validate_finite("target_reduction_pct", target_reduction_pct)
    _validate_finite("annual_grant_eur", annual_grant_eur)
    _validate_finite("deadweight_loss", deadweight_loss)
    _validate_finite("baseline_annual_outflow", baseline_annual_outflow)

    if not (0.0 < target_reduction_pct <= 100.0):
        raise ValueError("target_reduction_pct must be in (0, 100].")
    if annual_grant_eur <= 0.0:
        raise ValueError("annual_grant_eur must be strictly positive.")
    if not (0.0 <= deadweight_loss < 1.0):
        raise ValueError("deadweight_loss must be in [0, 1).")
    if baseline_annual_outflow <= 0.0:
        raise ValueError("baseline_annual_outflow must be strictly positive.")

    target_net_retained = baseline_annual_outflow * (target_reduction_pct / 100.0)
    required_recipients = target_net_retained / (1.0 - deadweight_loss)
    return required_recipients * annual_grant_eur