import streamlit as st

from src.charts import make_cost_vs_dwl_chart, make_same_target_budget_chart
from src.config import ALTERNATIVE_POLICIES, DEFAULT_POLICY, DEFAULT_PRIORS
from src.opportunity_cost import breakeven_deadweight_loss_grid, compare_policy_allocations

st.set_page_config(page_title="Opportunity Cost Lab", layout="wide")
st.title("2. Opportunity Cost & Break-Even Frontier")

with st.sidebar:
    st.header("Policy Comparison Controls")
    budget_m = st.slider(
        "Annual Budget (€ Millions)",
        min_value=0.5,
        max_value=25.0,
        value=float(DEFAULT_POLICY.enacted_annual_budget_eur / 1_000_000),
        step=0.5,
    )
    annual_grant = st.slider(
        "Annual Grant per Recipient (€)",
        min_value=3_000,
        max_value=12_000,
        value=int(DEFAULT_POLICY.max_annual_grant_eur),
        step=500,
    )
    dwl_pct = st.slider(
        "Assumed Deadweight Loss (%)",
        min_value=10,
        max_value=95,
        value=int(DEFAULT_PRIORS.deadweight_loss_mean * 100),
        step=5,
    )
    alt_names = [p.name for p in ALTERNATIVE_POLICIES]
    selected_alt_name = st.selectbox("Break-Even Benchmark Policy", options=alt_names, index=0)

selected_alt = next(p for p in ALTERNATIVE_POLICIES if p.name == selected_alt_name)
restanza_cost_per_net = annual_grant / (1.0 - (dwl_pct / 100.0))

df_comp = compare_policy_allocations(
    annual_budget_eur=budget_m * 1_000_000.0,
    restanza_cost_per_net_retained=restanza_cost_per_net,
)
df_grid = breakeven_deadweight_loss_grid(
    annual_grant_eur=float(annual_grant),
    alternative_unit_cost_eur=selected_alt.unit_cost_eur,
)

c1, c2 = st.columns(2)
with c1:
    st.plotly_chart(make_same_target_budget_chart(df_comp), use_container_width=True)
with c2:
    st.plotly_chart(make_cost_vs_dwl_chart(df_grid, selected_alt.name), use_container_width=True)

st.subheader("Fixed-Budget Reach vs. Same-Target Cost")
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
    use_container_width=True,
    hide_index=True,
)