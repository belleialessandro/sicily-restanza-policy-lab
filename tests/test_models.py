import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from app.state import apply_preset_to_shared_state, init_shared_state
from src.charts import (
    make_budget_waterfall_chart,
    make_cost_vs_dwl_chart,
    make_macro_scale_chart,
    make_retention_distribution_chart,
    make_same_target_budget_chart,
)
from src.config import ALTERNATIVE_POLICIES, DEFAULT_POLICY, SCENARIO_PRESETS
from src.ingest import build_processed_outflow_from_csv, load_outflow_baseline
from src.opportunity_cost import (
    breakeven_deadweight_loss_grid,
    compare_policy_allocations,
    compute_breakeven_deadweight_loss,
)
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


def test_simulation_reproducibility():
    df1 = simulate_retention(n_sim=500, seed=99)
    df2 = simulate_retention(n_sim=500, seed=99)
    pd.testing.assert_frame_equal(df1, df2)


def test_person_years_formula_and_summary_percentiles():
    df = simulate_retention(n_sim=1_000, seed=11)
    expected_py = 1.5 * (df["net_year1_retained"] + df["net_year3_retained"])
    assert np.allclose(df["person_years_3yr"], expected_py)

    summary = summarize_retention(df)
    assert summary["net_yr1_p10"] <= summary["net_yr1_median"] <= summary["net_yr1_p90"]


def test_zero_budget_simulation():
    df = simulate_retention(annual_budget_eur=0.0, n_sim=100, seed=5)
    assert (df["max_recipients"] == 0.0).all()
    assert (df["net_year1_retained"] == 0.0).all()
    assert df["cost_per_yr1_retained"].isna().all()
    assert df["cost_per_yr3_retained"].isna().all()
    assert df["cost_per_person_year"].isna().all()


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        simulate_retention(annual_budget_eur=-100.0)
    with pytest.raises(ValueError):
        simulate_retention(annual_grant_eur=0.0)
    with pytest.raises(ValueError):
        simulate_retention(baseline_annual_outflow=0.0)
    with pytest.raises(ValueError):
        simulate_retention(n_sim=0)
    with pytest.raises(ValueError):
        simulate_retention(deadweight_loss_mean=1.5)
    with pytest.raises(ValueError):
        simulate_retention(deadweight_loss_sd=-0.1)
    with pytest.raises(ValueError):
        simulate_retention(three_year_retention_mean=-0.05)
    with pytest.raises(ValueError):
        simulate_retention(three_year_retention_sd=-0.1)
    with pytest.raises(ValueError):
        simulate_retention(annual_budget_eur=float("nan"))
    with pytest.raises(ValueError):
        summarize_retention(pd.DataFrame())
    with pytest.raises(ValueError):
        required_budget_for_outflow_target(target_reduction_pct=0.0)
    with pytest.raises(ValueError):
        required_budget_for_outflow_target(target_reduction_pct=150.0)
    with pytest.raises(ValueError):
        required_budget_for_outflow_target(target_reduction_pct=5.0, deadweight_loss=1.0)
    with pytest.raises(ValueError):
        required_budget_for_outflow_target(target_reduction_pct=5.0, annual_grant_eur=0.0)
    with pytest.raises(ValueError):
        required_budget_for_outflow_target(target_reduction_pct=5.0, baseline_annual_outflow=-1.0)


def test_config_invariants():
    assert np.isclose(DEFAULT_POLICY.max_annual_grant_eur, 6_000.0)
    assert len(SCENARIO_PRESETS) >= 3
    for preset in SCENARIO_PRESETS.values():
        assert 0.0 <= preset.deadweight_loss_mean <= 1.0
        assert preset.deadweight_loss_sd >= 0.0
        assert 0.0 <= preset.three_year_retention_mean <= 1.0
        assert preset.three_year_retention_sd >= 0.0
    assert len(ALTERNATIVE_POLICIES) == 4
    assert all(p.unit_cost_eur > 0.0 for p in ALTERNATIVE_POLICIES)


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
    # Exact break-even at 1 - 6000 / 14000 = 57.14%
    assert np.isclose(
        grid["breakeven_deadweight_loss_pct"].iloc[0],
        (1.0 - 6_000.0 / 14_000.0) * 100.0,
    )


def test_breakeven_and_opportunity_cost_edge_cases():
    assert np.isclose(compute_breakeven_deadweight_loss(6_000.0, 40_000.0), 0.85)
    assert np.isclose(compute_breakeven_deadweight_loss(6_000.0, 4_000.0), 0.0)

    comp_inf = compare_policy_allocations(
        annual_budget_eur=1_000_000.0,
        restanza_cost_per_net_retained=float("inf"),
    )
    assert comp_inf.loc[0, "reach_at_budget"] == 0.0
    assert comp_inf.loc[0, "budget_for_same_target_eur"] == 0.0

    with pytest.raises(ValueError):
        compare_policy_allocations(restanza_cost_per_net_retained=0.0)
    with pytest.raises(ValueError):
        compare_policy_allocations(target_net_retained_youth=-1.0)
    with pytest.raises(ValueError):
        breakeven_deadweight_loss_grid(baseline_annual_outflow=0.0)


def test_charts_render_and_reject_empty():
    df_sim = simulate_retention(n_sim=200, seed=1)
    fig_ret = make_retention_distribution_chart(df_sim)
    assert isinstance(fig_ret, go.Figure)

    fig_wf = make_budget_waterfall_chart(df_sim, annual_budget_eur=1_000_000.0)
    assert isinstance(fig_wf, go.Figure)

    fig_macro = make_macro_scale_chart(net_yr1_median=33.3, annual_outflow_ref=6_580.0)
    assert isinstance(fig_macro, go.Figure)

    df_comp = compare_policy_allocations()
    fig_comp = make_same_target_budget_chart(df_comp)
    assert isinstance(fig_comp, go.Figure)

    df_grid = breakeven_deadweight_loss_grid(alternative_unit_cost_eur=7_800.0)
    fig_grid = make_cost_vs_dwl_chart(df_grid, "Bonus Giovani Sud 2026")
    assert isinstance(fig_grid, go.Figure)

    with pytest.raises(ValueError):
        make_retention_distribution_chart(pd.DataFrame())
    with pytest.raises(ValueError):
        make_budget_waterfall_chart(pd.DataFrame())
    with pytest.raises(ValueError):
        make_macro_scale_chart(net_yr1_median=-1.0, annual_outflow_ref=6_580.0)
    with pytest.raises(ValueError):
        make_macro_scale_chart(net_yr1_median=10.0, annual_outflow_ref=0.0)
    with pytest.raises(ValueError):
        make_same_target_budget_chart(pd.DataFrame())
    with pytest.raises(ValueError):
        make_cost_vs_dwl_chart(pd.DataFrame(), "Alt")


def test_shared_preset_state_sync():
    init_shared_state()
    apply_preset_to_shared_state(
        "Conservative (Data-Anchored)",
        widget_map={"shared_dwl_pct": "p2_dwl_pct"},
    )
    import streamlit as st

    assert st.session_state["shared_preset_name"] == "Conservative (Data-Anchored)"
    assert st.session_state["shared_dwl_pct"] == 90
    assert st.session_state["shared_yr3_mean_pct"] == 15
    assert st.session_state["shared_yr3_sd_pct"] == 8
    assert st.session_state["p2_dwl_pct"] == 90


def test_ingest_roundtrip(tmp_path):
    raw_file = tmp_path / "raw.csv"
    out_file = tmp_path / "nested" / "processed.csv"
    raw_file.write_text("year,youth_outflow\n2022,10800\n2023,11200\n2024,11000\nbad,500\n")

    df = build_processed_outflow_from_csv(str(raw_file), output_path=out_file)
    assert len(df) == 3

    baseline = load_outflow_baseline(processed_path=out_file)
    assert np.isclose(baseline["annual_outflow"], 11_000.0)

    fallback = load_outflow_baseline(processed_path=tmp_path / "missing.csv")
    assert fallback["df"] is None
    assert fallback["annual_outflow"] > 0.0