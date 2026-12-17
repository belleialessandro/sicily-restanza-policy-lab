import numpy as np
import pytest

from src.retention_model import (
    required_budget_for_outflow_target,
    simulate_retention,
    summarize_retention,
)


def test_simulation_shapes_and_bounds():
    df = simulate_retention(n_sim=2_000, seed=123)
    assert len(df) == 2_000
    assert (df["deadweight_loss"] > 0.0).all()
    assert (df["deadweight_loss"] < 1.0).all()
    assert (df["net_year3_retained"] <= df["net_year1_retained"]).all()
    assert (df["person_years_3yr"] >= df["net_year1_retained"]).all()


def test_budget_linearity():
    s1 = summarize_retention(simulate_retention(annual_budget_eur=1_000_000, seed=7))
    s2 = summarize_retention(simulate_retention(annual_budget_eur=2_000_000, seed=7))
    assert np.isclose(s2["net_yr1_median"], 2.0 * s1["net_yr1_median"])
    assert np.isclose(s2["cost_per_yr1_median"], s1["cost_per_yr1_median"])


def test_required_budget_calculation():
    # To cut 11,000 outflow by 1% (110 net stayers) with 80% DWL -> 550 recipients * 6,000 € = 3.3M €
    budget = required_budget_for_outflow_target(
        target_reduction_pct=1.0,
        annual_grant_eur=6_000.0,
        deadweight_loss=0.80,
        baseline_annual_outflow=11_000.0,
    )
    assert np.isclose(budget, 3_300_000.0)


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        simulate_retention(annual_budget_eur=-100.0)
    with pytest.raises(ValueError):
        simulate_retention(annual_grant_eur=0.0)

from src.opportunity_cost import breakeven_deadweight_loss_grid, compare_policy_allocations


def test_opportunity_cost_comparison_and_breakeven():
    comp = compare_policy_allocations(
        annual_budget_eur=1_000_000.0,
        restanza_cost_per_net_retained=30_000.0,
    )
    assert len(comp) >= 2
    assert np.isclose(comp.loc[0, "reach_at_budget"], 1_000_000.0 / 30_000.0)

    grid = breakeven_deadweight_loss_grid(
        annual_grant_eur=6_000.0,
        alternative_unit_cost_eur=14_000.0,
    )
    # At 10% DWL, cost is 6000 / 0.9 = 6666.67 < 14000 (True)
    assert bool(grid["restanza_dominates"].iloc[0]) is True
    # At 90% DWL, cost is 6000 / 0.1 = 60000 > 14000 (False)
    assert bool(grid["restanza_dominates"].iloc[-1]) is False

from src.ingest import build_processed_outflow_from_csv, load_outflow_baseline


def test_ingest_roundtrip(tmp_path):
    raw_file = tmp_path / "raw.csv"
    out_file = tmp_path / "processed.csv"
    raw_file.write_text("year,youth_outflow\n2022,10800\n2023,11200\n2024,11000\n")

    df = build_processed_outflow_from_csv(raw_file, output_path=out_file)
    assert len(df) == 3

    baseline = load_outflow_baseline(processed_path=out_file)
    assert np.isclose(baseline["annual_outflow"], 11_000.0)