import pandas as pd
import streamlit as st

from src.config import DEFAULT_POLICY, DEFAULT_PRIORS, SCENARIO_PRESETS
from src.ingest import load_outflow_baseline
from src.charts import make_retention_distribution_chart
from src.config import DEFAULT_POLICY, DEFAULT_PRIORS
from src.retention_model import (
    required_budget_for_outflow_target,
    simulate_retention,
    summarize_retention,
)

st.set_page_config(page_title="Retention & Deadweight", layout="wide")
st.title("1. Additionality, Persistence & Macro Scale")

baseline = load_outflow_baseline()
annual_outflow_ref = float(baseline["annual_outflow"])
st.caption(f"Outflow baseline: ~{annual_outflow_ref:,.0f}/year — Source: {baseline['source']}")

with st.sidebar:
    st.header("Simulation Controls")

    preset_name = st.selectbox(
        "Behavioral Scenario Preset",
        options=list(SCENARIO_PRESETS.keys()),
        index=0,
    )
    preset = SCENARIO_PRESETS[preset_name]
    st.caption(preset.rationale)

    budget_m = st.slider(
        "Annual Budget (€ Millions)",
        min_value=0.5,
        max_value=25.0,
        value=float(DEFAULT_POLICY.enacted_annual_budget_eur / 1_000_000),
        step=0.5,
    )
    monthly_grant = st.slider(
        "Monthly Grant (€)",
        min_value=250,
        max_value=1000,
        value=int(DEFAULT_POLICY.monthly_grant_eur),
        step=50,
    )
    dwl_mean = (
        st.slider(
            "Expected Deadweight Loss (%)",
            min_value=10,
            max_value=95,
            value=int(preset.deadweight_loss_mean * 100),
            step=5,
        )
        / 100.0
    )
    dwl_sd = (
        st.slider(
            "Deadweight Loss Std. Dev. (pp)",
            min_value=2,
            max_value=20,
            value=int(preset.deadweight_loss_sd * 100),
            step=1,
        )
        / 100.0
    )
    yr3_mean = (
        st.slider(
            "3-Year Persistence of Marginal Stayers (%)",
            min_value=10,
            max_value=100,
            value=int(preset.three_year_retention_mean * 100),
            step=5,
            help="Share of Year-1 marginal stayers still in Sicily by Year 3.",
        )
        / 100.0
    )
    n_sim = st.select_slider(
        "Monte Carlo Draws",
        options=[2_000, 5_000, 10_000, 25_000],
        value=DEFAULT_PRIORS.n_simulations,
    )

df_sim = simulate_retention(
    annual_budget_eur=budget_m * 1_000_000.0,
    annual_grant_eur=monthly_grant * 12.0,
    deadweight_loss_mean=dwl_mean,
    deadweight_loss_sd=dwl_sd,
    three_year_retention_mean=yr3_mean,
    n_sim=n_sim,
)
summary = summarize_retention(df_sim)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Max Full Recipients / Yr", f"{summary['max_recipients']:,.0f}")
c2.metric(
    "Median Net Year-1 Retained",
    f"{summary['net_yr1_median']:.1f}",
    f"P10–P90: {summary['net_yr1_p10']:.1f}–{summary['net_yr1_p90']:.1f}",
)
c3.metric(
    "Median Outflow Cut (Yr 1)",
    f"{summary['outflow_reduction_pct_yr1_median']:.2f}%",
)
c4.metric(
    "Median Cost / Net Yr-1 Stayer",
    f"€{summary['cost_per_yr1_median']:,.0f}",
)

st.plotly_chart(make_retention_distribution_chart(df_sim), use_container_width=True)

st.subheader("Persistence: Year-1 Delay vs. 3-Year Retention")
p1, p2, p3 = st.columns(3)
p1.metric("Median Net Retained at Year 3", f"{summary['net_yr3_median']:.1f}")
p2.metric("Median Person-Years (3-Yr Window)", f"{summary['person_years_3yr_median']:.1f}")
p3.metric("Median Cost / Person-Year", f"€{summary['cost_per_person_year_median']:,.0f}")

st.subheader("What Annual Budget Would Be Required to Move the Needle?")
targets = [1.0, 2.5, 5.0, 10.0]
rows = [
    {
        "Target Yr-1 Outflow Cut (%)": f"{t:.1f}%",
        "Net Retained Youth Needed / Yr": DEFAULT_PRIORS.baseline_annual_youth_outflow * (t / 100.0),
        "Required Annual Budget (€M)": required_budget_for_outflow_target(
            target_reduction_pct=t,
            annual_grant_eur=monthly_grant * 12.0,
            deadweight_loss=dwl_mean,
        )
        / 1_000_000.0,
    }
    for t in targets
]
st.dataframe(
    pd.DataFrame(rows).style.format(
        {
            "Net Retained Youth Needed / Yr": "{:,.0f}",
            "Required Annual Budget (€M)": "€{:,.1f}M",
        }
    ),
    use_container_width=True,
    hide_index=True,
)