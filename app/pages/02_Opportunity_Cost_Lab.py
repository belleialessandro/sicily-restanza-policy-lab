import streamlit as st

from app.state import PRESET_NAMES, apply_preset_to_shared_state, init_shared_state
from src.charts import make_cost_vs_dwl_chart, make_same_target_budget_chart
from src.config import ALTERNATIVE_POLICIES, DEFAULT_POLICY, SCENARIO_PRESETS
from src.ingest import load_outflow_baseline
from src.opportunity_cost import (
    breakeven_deadweight_loss_grid,
    compare_policy_allocations,
    compute_breakeven_deadweight_loss,
)

st.set_page_config(page_title="Opportunity Cost Lab", layout="wide")
st.title("2. Opportunity Cost & Break-Even Frontier")

init_shared_state()

baseline = load_outflow_baseline()
annual_outflow_ref = float(baseline["annual_outflow"])
st.caption(f"Outflow baseline: ~{annual_outflow_ref:,.0f}/year — Source: {baseline['source']}")

st.warning(
    "**Net vs. Gross Unit Costs:** *Reddito di Restanza* is shown at its "
    "**net cost per additional stayer** (after deducting deadweight loss). By contrast, the 4 statutory "
    "benchmarks below reflect **gross program unit costs per participant**—they do **not** deduct their own "
    "employer substitution, dropout, or startup failure rates, and training/startup grants target jobs "
    "or firm creation rather than direct migration deterrence."
)

_P2_PRESET_WIDGET_MAP = {
    "shared_dwl_pct": "p2_dwl_pct",
}

if "p2_preset" not in st.session_state:
    st.session_state["p2_preset"] = st.session_state["shared_preset_name"]
if "p2_budget_m" not in st.session_state:
    st.session_state["p2_budget_m"] = st.session_state["shared_budget_m"]
if "p2_annual_grant" not in st.session_state:
    st.session_state["p2_annual_grant"] = (
        int(st.session_state["shared_monthly_grant"]) * int(DEFAULT_POLICY.grant_months)
    )
if "p2_dwl_pct" not in st.session_state:
    st.session_state["p2_dwl_pct"] = st.session_state["shared_dwl_pct"]


def _on_p2_preset_change() -> None:
    apply_preset_to_shared_state(
        st.session_state["p2_preset"],
        widget_map=_P2_PRESET_WIDGET_MAP,
    )


def _sync_p2_slider(shared_key: str, widget_key: str) -> None:
    st.session_state[shared_key] = st.session_state[widget_key]


def _sync_p2_annual_grant() -> None:
    st.session_state["shared_monthly_grant"] = int(
        round(st.session_state["p2_annual_grant"] / DEFAULT_POLICY.grant_months)
    )


with st.sidebar:
    st.header("Policy Comparison Controls")

    preset_name = st.selectbox(
        "Behavioral Scenario Preset",
        options=PRESET_NAMES,
        key="p2_preset",
        on_change=_on_p2_preset_change,
        help="Synced with Page 1. Updating this adjusts the assumed deadweight loss.",
    )
    preset = SCENARIO_PRESETS[preset_name]
    st.caption(preset.rationale)

    budget_m = st.slider(
        "Annual Budget (€ Millions)",
        min_value=0.5,
        max_value=25.0,
        step=0.5,
        key="p2_budget_m",
        on_change=_sync_p2_slider,
        args=("shared_budget_m", "p2_budget_m"),
    )
    annual_grant = st.slider(
        "Annual Grant per Recipient (€)",
        min_value=3_000,
        max_value=12_000,
        step=600,
        key="p2_annual_grant",
        on_change=_sync_p2_annual_grant,
    )
    dwl_pct = st.slider(
        "Assumed Deadweight Loss (%)",
        min_value=10,
        max_value=95,
        step=5,
        key="p2_dwl_pct",
        on_change=_sync_p2_slider,
        args=("shared_dwl_pct", "p2_dwl_pct"),
        help="Share of Restanza recipients who would stay in Sicily anyway.",
    )
    alt_names = [p.name for p in ALTERNATIVE_POLICIES]
    selected_alt_name = st.selectbox("Break-Even Benchmark Policy", options=alt_names, index=0)

selected_alt = next(p for p in ALTERNATIVE_POLICIES if p.name == selected_alt_name)
restanza_cost_per_net = annual_grant / (1.0 - (dwl_pct / 100.0))
implied_retained = (budget_m * 1_000_000.0) / restanza_cost_per_net
be_dwl_pct = compute_breakeven_deadweight_loss(float(annual_grant), selected_alt.unit_cost_eur) * 100.0

df_comp = compare_policy_allocations(
    annual_budget_eur=budget_m * 1_000_000.0,
    restanza_cost_per_net_retained=restanza_cost_per_net,
)
df_grid = breakeven_deadweight_loss_grid(
    annual_grant_eur=float(annual_grant),
    alternative_unit_cost_eur=selected_alt.unit_cost_eur,
    baseline_annual_outflow=annual_outflow_ref,
)

c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(make_same_target_budget_chart(df_comp), width="stretch")
with c2:
    st.plotly_chart(make_cost_vs_dwl_chart(df_grid, selected_alt.name), width="stretch")

if be_dwl_pct <= 0.0:
    takeaway = (
        f"Because the €{annual_grant:,.0f}/yr Restanza grant already exceeds **{selected_alt.name}**'s "
        f"gross unit cost (€{selected_alt.unit_cost_eur:,.0f}), Restanza costs more per unit even at 0% deadweight loss."
    )
else:
    comparison = "exceeds" if dwl_pct > be_dwl_pct else "is below"
    outcome = "more expensive than" if dwl_pct > be_dwl_pct else "cheaper than"
    takeaway = (
        f"At €{annual_grant:,.0f}/yr per recipient, Restanza breaks even with **{selected_alt.name}**'s gross unit cost "
        f"(€{selected_alt.unit_cost_eur:,.0f}) at **{be_dwl_pct:.0f}% deadweight loss**. "
        f"Your current **{dwl_pct}%** assumption {comparison} that threshold—making Restanza's net cost "
        f"(**€{restanza_cost_per_net:,.0f}**/stayer) **{outcome}** the benchmark's gross cost for reaching ~{implied_retained:.1f} youth."
    )

st.info(
    f"**Break-Even Summary:** {takeaway}\n\n"
    f"**Statutory Benchmark Note ({selected_alt.name}):** {selected_alt.notes}"
)

st.subheader("Fixed-Budget Reach vs. Same-Headcount Budget")
st.caption(
    "Note time-horizon differences: *Reddito di Restanza* is a 12-month grant, *Bonus Giovani Sud* runs up to 24 months, "
    "and *Resto al Sud 2.0* is a one-off startup voucher."
)
st.dataframe(
    df_comp[
        [
            "policy",
            "unit_cost_eur",
            "unit_label",
            "reach_at_budget",
            "budget_for_same_target_eur",
            "budget_delta_vs_restanza_eur",
        ]
    ].style.format(
        {
            "unit_cost_eur": "€{:,.0f}",
            "reach_at_budget": "{:,.1f}",
            "budget_for_same_target_eur": "€{:,.0f}",
            "budget_delta_vs_restanza_eur": "€{:+,.0f}",
        }
    ),
    width="stretch",
    hide_index=True,
)
