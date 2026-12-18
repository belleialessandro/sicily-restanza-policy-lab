import numpy as np
import pandas as pd

from src.config import (
    ALTERNATIVE_POLICIES,
    DEFAULT_POLICY,
    DEFAULT_PRIORS,
    AlternativePolicyBenchmark,
)


def compute_breakeven_deadweight_loss(
    annual_grant_eur: float,
    alternative_unit_cost_eur: float,
) -> float:
    """
    Return the deadweight loss share in [0, 1] above which *Reddito di restanza*
    becomes more expensive per net retained youth than `alternative_unit_cost_eur`.
    """
    if not np.isfinite(annual_grant_eur) or annual_grant_eur <= 0.0:
        raise ValueError("annual_grant_eur must be finite and strictly positive.")
    if not np.isfinite(alternative_unit_cost_eur) or alternative_unit_cost_eur <= 0.0:
        raise ValueError("alternative_unit_cost_eur must be finite and strictly positive.")
    raw = 1.0 - (annual_grant_eur / alternative_unit_cost_eur)
    return float(np.clip(raw, 0.0, 1.0))


def compare_policy_allocations(
    annual_budget_eur: float = DEFAULT_POLICY.enacted_annual_budget_eur,
    restanza_cost_per_net_retained: float = 30_000.0,
    target_net_retained_youth: float | None = None,
    alternatives: tuple[AlternativePolicyBenchmark, ...] = ALTERNATIVE_POLICIES,
) -> pd.DataFrame:
    """
    Compare *Reddito di restanza* against alternative youth policies across two views:
      1. Fixed-budget reach: how many direct/impact units the annual budget buys.
      2. Same-target cost: what budget is needed to hit `target_net_retained_youth`
         (defaults to the implied net retention under `restanza_cost_per_net_retained`).
    """
    if not np.isfinite(annual_budget_eur) or annual_budget_eur < 0.0:
        raise ValueError("annual_budget_eur must be finite and non-negative.")
    if np.isnan(restanza_cost_per_net_retained) or restanza_cost_per_net_retained <= 0.0:
        raise ValueError("restanza_cost_per_net_retained must be strictly positive (or inf).")
    if target_net_retained_youth is not None and (
        not np.isfinite(target_net_retained_youth) or target_net_retained_youth < 0.0
    ):
        raise ValueError("target_net_retained_youth must be finite and non-negative.")

    implied_net_retained = (
        annual_budget_eur / restanza_cost_per_net_retained
        if restanza_cost_per_net_retained > 0 and np.isfinite(restanza_cost_per_net_retained)
        else 0.0
    )
    target_youth = (
        implied_net_retained
        if target_net_retained_youth is None
        else max(0.0, target_net_retained_youth)
    )

    restanza_target_budget = (
        0.0 if target_youth == 0.0 else target_youth * restanza_cost_per_net_retained
    )

    rows: list[dict[str, object]] = [
        {
            "policy": "Reddito di Restanza (Net Retained)",
            "unit_cost_eur": restanza_cost_per_net_retained,
            "unit_label": "net youth retained (Year 1)",
            "reach_at_budget": implied_net_retained,
            "budget_for_same_target_eur": restanza_target_budget,
            "budget_delta_vs_restanza_eur": 0.0,
            "notes": "12-month transfer up to €6,000/yr; cost per net stayer rises sharply with deadweight loss.",
        }
    ]

    for alt in alternatives:
        reach = (
            annual_budget_eur / alt.unit_cost_eur
            if alt.unit_cost_eur > 0
            else np.inf
        )
        same_target_budget = target_youth * alt.unit_cost_eur
        rows.append(
            {
                "policy": alt.name,
                "unit_cost_eur": alt.unit_cost_eur,
                "unit_label": alt.unit_label,
                "reach_at_budget": reach,
                "budget_for_same_target_eur": same_target_budget,
                "budget_delta_vs_restanza_eur": same_target_budget - restanza_target_budget,
                "notes": alt.notes,
            }
        )

    return pd.DataFrame(rows)


def breakeven_deadweight_loss_grid(
    annual_grant_eur: float = DEFAULT_POLICY.max_annual_grant_eur,
    alternative_unit_cost_eur: float = 14_000.0,
    baseline_annual_outflow: float = DEFAULT_PRIORS.baseline_annual_youth_outflow,
) -> pd.DataFrame:
    """
    Compute implied cost per net retained youth across deadweight loss rates [0.10, 0.90]
    and flag where the grant's effective cost per net retained youth exceeds an alternative's unit cost.
    """
    if not np.isfinite(annual_grant_eur) or annual_grant_eur <= 0.0:
        raise ValueError("annual_grant_eur must be finite and strictly positive.")
    if not np.isfinite(alternative_unit_cost_eur) or alternative_unit_cost_eur <= 0.0:
        raise ValueError("alternative_unit_cost_eur must be finite and strictly positive.")
    if not np.isfinite(baseline_annual_outflow) or baseline_annual_outflow <= 0.0:
        raise ValueError("baseline_annual_outflow must be finite and strictly positive.")

    dwl_grid = np.linspace(0.10, 0.90, 17)
    effective_cost = annual_grant_eur / (1.0 - dwl_grid)
    breakeven_dwl = compute_breakeven_deadweight_loss(annual_grant_eur, alternative_unit_cost_eur)
    # Assuming 100% of recipients would have left in a hypothetical zero-cost baseline
    # (kept as a clean reference curve for comparison)
    max_recipients_per_1m = 1_000_000.0 / annual_grant_eur
    net_retained_per_1m = max_recipients_per_1m * (1.0 - dwl_grid)
    outflow_cut_pct = (net_retained_per_1m / baseline_annual_outflow) * 100.0

    return pd.DataFrame(
        {
            "deadweight_loss": dwl_grid,
            "deadweight_loss_pct": dwl_grid * 100.0,
            "effective_cost_per_net_retained_eur": effective_cost,
            "alternative_unit_cost_eur": np.full_like(dwl_grid, alternative_unit_cost_eur),
            "breakeven_deadweight_loss_pct": np.full_like(dwl_grid, breakeven_dwl * 100.0),
            "restanza_dominates": effective_cost < alternative_unit_cost_eur,
            "net_retained_per_1m_eur": net_retained_per_1m,
            "outflow_reduction_pct_per_1m": outflow_cut_pct,
        }
    )