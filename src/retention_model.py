import numpy as np
import pandas as pd

from src.config import DEFAULT_POLICY, DEFAULT_PRIORS


def simulate_retention(
    annual_budget_eur: float = DEFAULT_POLICY.enacted_annual_budget_eur,
    annual_grant_eur: float = DEFAULT_POLICY.max_annual_grant_eur,
    deadweight_loss_mean: float = DEFAULT_PRIORS.deadweight_loss_mean,
    deadweight_loss_sd: float = DEFAULT_PRIORS.deadweight_loss_sd,
    three_year_retention_mean: float = DEFAULT_PRIORS.three_year_retention_share_mean,
    three_year_retention_sd: float = DEFAULT_PRIORS.three_year_retention_share_sd,
    baseline_annual_outflow: float = DEFAULT_PRIORS.baseline_annual_youth_outflow,
    n_sim: int = DEFAULT_PRIORS.n_simulations,
    seed: int = DEFAULT_PRIORS.random_seed,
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
    if annual_budget_eur < 0:
        raise ValueError("annual_budget_eur must be non-negative.")
    if annual_grant_eur <= 0:
        raise ValueError("annual_grant_eur must be strictly positive.")
    if baseline_annual_outflow <= 0:
        raise ValueError("baseline_annual_outflow must be strictly positive.")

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

    cost_per_yr1 = np.where(net_yr1 > 1e-9, annual_budget_eur / net_yr1, np.inf)
    cost_per_yr3 = np.where(net_yr3 > 1e-9, annual_budget_eur / net_yr3, np.inf)
    cost_per_py = np.where(
        person_years_3yr > 1e-9, annual_budget_eur / person_years_3yr, np.inf
    )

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
    if not (0.0 < target_reduction_pct <= 100.0):
        raise ValueError("target_reduction_pct must be in (0, 100].")
    if not (0.0 <= deadweight_loss < 1.0):
        raise ValueError("deadweight_loss must be in [0, 1).")

    target_net_retained = baseline_annual_outflow * (target_reduction_pct / 100.0)
    required_recipients = target_net_retained / (1.0 - deadweight_loss)
    return required_recipients * annual_grant_eur