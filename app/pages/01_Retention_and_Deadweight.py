import pandas as pd
import streamlit as st

from app.state import PRESET_NAMES, apply_preset_to_shared_state, init_shared_state
from src.charts import (
    make_budget_waterfall_chart,
    make_macro_scale_chart,
    make_retention_distribution_chart,
)
from src.config import DEFAULT_POLICY, SCENARIO_PRESETS
from src.ingest import load_outflow_baseline
from src.retention_model import (
    required_budget_for_outflow_target,
    simulate_retention,
    summarize_retention,
)

st.set_page_config(page_title="Retention & Deadweight", layout="wide")
st.title("1. Additionality, Persistence & Macro Scale")

init_shared_state()

baseline = load_outflow_baseline()
annual_outflow_ref = float(baseline["annual_outflow"])
st.caption(f"Outflow baseline: ~{annual_outflow_ref:,.0f}/year — Source: {baseline['source']}")

_P1_PRESET_WIDGET_MAP = {
    "shared_dwl_pct": "p1_dwl_pct",
    "shared_dwl_sd_pct": "p1_dwl_sd_pct",
    "shared_yr3_mean_pct": "p1_yr3_mean_pct",
}

if "p1_preset" not in st.session_state:
    st.session_state["p1_preset"] = st.session_state["shared_preset_name"]
if "p1_budget_m" not in st.session_state:
    st.session_state["p1_budget_m"] = st.session_state["shared_budget_m"]
if "p1_monthly_grant" not in st.session_state:
    st.session_state["p1_monthly_grant"] = st.session_state["shared_monthly_grant"]
if "p1_dwl_pct" not in st.session_state:
    st.session_state["p1_dwl_pct"] = st.session_state["shared_dwl_pct"]
if "p1_dwl_sd_pct" not in st.session_state:
    st.session_state["p1_dwl_sd_pct"] = st.session_state["shared_dwl_sd_pct"]
if "p1_yr3_mean_pct" not in st.session_state:
    st.session_state["p1_yr3_mean_pct"] = st.session_state["shared_yr3_mean_pct"]
if "p1_n_sim" not in st.session_state:
    st.session_state["p1_n_sim"] = st.session_state["shared_n_sim"]


def _on_p1_preset_change() -> None:
    apply_preset_to_shared_state(
        st.session_state["p1_preset"],
        widget_map=_P1_PRESET_WIDGET_MAP,
    )


def _sync_p1_slider(shared_key: str, widget_key: str) -> None:
    st.session_state[shared_key] = st.session_state[widget_key]


with st.sidebar:
    st.header("Simulation Controls")

    preset_name = st.selectbox(
        "Behavioral Scenario Preset",
        options=PRESET_NAMES,
        key="p1_preset",
        on_change=_on_p1_preset_change,
        help="Synced across both dashboard pages. Changing this updates the sliders below.",
    )
    preset = SCENARIO_PRESETS[preset_name]
    st.caption(preset.rationale)

    budget_m = st.slider(
        "Annual Budget (€ Millions)",
        min_value=0.5,
        max_value=25.0,
        step=0.5,
        key="p1_budget_m",
        on_change=_sync_p1_slider,
        args=("shared_budget_m", "p1_budget_m"),
    )
    monthly_grant = st.slider(
        "Monthly Grant (€)",
        min_value=250,
        max_value=1000,
        step=50,
        key="p1_monthly_grant",
        on_change=_sync_p1_slider,
        args=("shared_monthly_grant", "p1_monthly_grant"),
    )
    dwl_pct = st.slider(
        "Expected Deadweight Loss (%)",
        min_value=10,
        max_value=95,
        step=5,
        key="p1_dwl_pct",
        on_change=_sync_p1_slider,
        args=("shared_dwl_pct", "p1_dwl_pct"),
        help="Share of grant recipients who would have stayed in Sicily over the next 12 months even without the bonus.",
    )
    dwl_sd_pct = st.slider(
        "Deadweight Loss Uncertainty (±pp)",
        min_value=2,
        max_value=20,
        step=1,
        key="p1_dwl_sd_pct",
        on_change=_sync_p1_slider,
        args=("shared_dwl_sd_pct", "p1_dwl_sd_pct"),
        help="Standard deviation (percentage points) around the expected deadweight loss across Monte Carlo runs.",
    )
    yr3_mean_pct = st.slider(
        "3-Year Persistence of Extra Stayers (%)",
        min_value=10,
        max_value=100,
        step=5,
        key="p1_yr3_mean_pct",
        on_change=_sync_p1_slider,
        args=("shared_yr3_mean_pct", "p1_yr3_mean_pct"),
        help="Share of Year-1 marginal stayers still living in Sicily by Year 3 (two years after the 1-year grant ends).",
    )
    n_sim = st.select_slider(
        "Monte Carlo Draws",
        options=[2_000, 5_000, 10_000, 25_000],
        key="p1_n_sim",
        on_change=_sync_p1_slider,
        args=("shared_n_sim", "p1_n_sim"),
    )

dwl_mean = dwl_pct / 100.0
dwl_sd = dwl_sd_pct / 100.0
yr3_mean = yr3_mean_pct / 100.0
yr3_sd = st.session_state["shared_yr3_sd_pct"] / 100.0
annual_budget_eur = budget_m * 1_000_000.0
annual_grant_eur = monthly_grant * float(DEFAULT_POLICY.grant_months)

df_sim = simulate_retention(
    annual_budget_eur=annual_budget_eur,
    annual_grant_eur=annual_grant_eur,
    deadweight_loss_mean=dwl_mean,
    deadweight_loss_sd=dwl_sd,
    three_year_retention_mean=yr3_mean,
    three_year_retention_sd=yr3_sd,
    baseline_annual_outflow=annual_outflow_ref,
    n_sim=int(n_sim),
)
summary = summarize_retention(df_sim)

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Max Full Recipients / Yr",
    f"{summary['max_recipients']:,.0f}",
    help="Total people who can receive the full 12-month grant under the annual budget.",
)
c2.metric(
    "Median Extra Youth Kept (Yr 1)",
    f"{summary['net_yr1_median']:.1f}",
    f"Likely range: {summary['net_yr1_p10']:.1f}–{summary['net_yr1_p90']:.1f}",
    help="Median net additional stayers in Year 1 after removing deadweight loss. Likely range = 10th to 90th percentile across simulations.",
)
c3.metric(
    "Median Outflow Cut (Yr 1)",
    f"{summary['outflow_reduction_pct_yr1_median']:.2f}%",
    help="Share of the reference annual youth outflow prevented in Year 1.",
)
c4.metric(
    "Effective Cost / Extra Stayer (Yr 1)",
    f"€{summary['cost_per_yr1_median']:,.0f}",
    help="Total budget divided by net additional Year-1 stayers (rises sharply when deadweight loss is high).",
)

stayed_anyway_med = max(0.0, summary["max_recipients"] - summary["net_yr1_median"])
st.info(
    f"**Scenario Summary:** Under the **{preset_name}** settings "
    f"(€{budget_m:.1f}M/yr budget, {dwl_pct}% deadweight loss), the region pays ~**{summary['max_recipients']:,.0f}** "
    f"young people, but ~**{stayed_anyway_med:,.0f}** would have stayed anyway. That leaves **~{summary['net_yr1_median']:.1f}** "
    f"genuinely retained youth in Year 1 (**€{summary['cost_per_yr1_median']:,.0f}** each) and **~{summary['net_yr3_median']:.1f}** "
    f"still in Sicily by Year 3."
)

col_wf, col_hist = st.columns(2)
with col_wf:
    st.plotly_chart(
        make_budget_waterfall_chart(df_sim, annual_budget_eur=annual_budget_eur),
        width="stretch",
    )
with col_hist:
    st.plotly_chart(make_retention_distribution_chart(df_sim), width="stretch")

st.plotly_chart(
    make_macro_scale_chart(summary["net_yr1_median"], annual_outflow_ref),
    width="stretch",
)

st.subheader("Persistence: 1-Year Delay vs. 3-Year Retention")
p1, p2, p3 = st.columns(3)
p1.metric(
    "Still in Sicily at Year 3",
    f"{summary['net_yr3_median']:.1f}",
    help="Extra Year-1 stayers who remain in Sicily two years after the grant ends.",
)
p2.metric(
    "Total Person-Years Bought (3 Yrs)",
    f"{summary['person_years_3yr_median']:.1f}",
    help="Cumulative extra years lived in Sicily over Years 1–3 (assuming linear attrition between Year 1 and Year 3).",
)
p3.metric(
    "Effective Cost / Person-Year",
    f"€{summary['cost_per_person_year_median']:,.0f}",
    help="Annual budget divided by cumulative extra person-years over the 3-year window.",
)

st.subheader("What Annual Budget Would Be Required to Move the Needle?")
targets = [1.0, 2.5, 5.0, 10.0]
rows = [
    {
        "Target Yr-1 Outflow Cut (%)": f"{t:.1f}%",
        "Net Retained Youth Needed / Yr": annual_outflow_ref * (t / 100.0),
        "Required Annual Budget (€M)": required_budget_for_outflow_target(
            target_reduction_pct=t,
            annual_grant_eur=annual_grant_eur,
            deadweight_loss=dwl_mean,
            baseline_annual_outflow=annual_outflow_ref,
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
    width="stretch",
    hide_index=True,
)

with st.expander("Assumptions & Statistical Caveats"):
    st.markdown(
        """
        - **Prior-driven simulation:** No ex-post program microdata exists yet. Deadweight loss and 3-year persistence are modeled as clipped Normal priors (`[0.01, 0.99]` and `[0.01, 1.00]`) rather than econometrically estimated distributions.
        - **Independence & linear decay:** Deadweight loss and 3-year persistence are drawn independently, and Year-2 retention is linearly interpolated halfway between Year 1 and Year 3.
        - **Full-payout assumption:** `Max Full Recipients` assumes every beneficiary receives the full 12-month grant; partial payouts would spread funds across more people without changing the deadweight-loss ratio unless targeting improves.
        """
    )
