import streamlit as st

from src.config import DEFAULT_POLICY
from src.ingest import load_outflow_baseline

st.set_page_config(
    page_title="Sicily 'Reddito di Restanza' — Policy Lab",
    page_icon="📊",
    layout="wide",
)

baseline = load_outflow_baseline()
annual_outflow_ref = float(baseline["annual_outflow"])

st.title("Sicily *Reddito di Restanza* — Policy & Opportunity Cost Lab")
st.markdown(
    """
    **Core Question:**  
    *Does €500/month for one year actually change who leaves Sicily—or what would it take to buy the same retention more cheaply?*
    """
)

st.divider()

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Enacted Annual Budget",
    f"€{DEFAULT_POLICY.enacted_annual_budget_eur / 1_000_000:.1f}M",
    help="Experimental allocation in the 2027–2029 regional budget (vs. €25M originally proposed).",
)
c2.metric(
    "Max Annual Grant / Youth",
    f"€{DEFAULT_POLICY.max_annual_grant_eur:,.0f}",
    f"€{DEFAULT_POLICY.monthly_grant_eur:.0f}/mo × {DEFAULT_POLICY.grant_months} mo",
)
c3.metric(
    "Max Full Recipients / Yr",
    f"~{DEFAULT_POLICY.max_full_recipients_enacted:.0f}",
    help="Even if every single euro goes to someone who would otherwise leave, €1M ÷ €6,000 caps reach at ~167 people/year.",
)
c4.metric(
    "Ref. Annual Youth Outflow",
    f"~{annual_outflow_ref:,.0f}",
    help=f"Source: {baseline['source']}",
)

st.subheader("Key Concepts")
g1, g2 = st.columns(2)
with g1:
    st.markdown(
        """
        - **Deadweight Loss ("paying people who would stay anyway"):**  
          The bonus checks age (18–25) and household income (≤€35,000), *not* whether someone truly planned to leave Sicily. If 80% of recipients were staying anyway, only **1 in 5** grants changes a migration decision.
        - **Year-1 Delay vs. 3-Year Persistence:**  
          A 12-month payment can persuade someone to postpone leaving for a year—and then leave once the checks stop. *3-year persistence* tracks how many of those marginal stayers are still in Sicily two years later.
        """
    )
with g2:
    st.markdown(
        """
        - **Person-Years Bought:**  
          Instead of counting only who stays at one snapshot in time, *person-years* sums the extra years lived in Sicily across Years 1, 2, and 3.
        - **Opportunity Cost & Break-Even:**  
          Every euro spent on *Reddito di restanza* cannot be spent on hiring subsidies, student housing, training, or startup vouchers. Page 2 shows where *Restanza* is cheaper—or more expensive—than those 2026 Italian benchmarks.
        """
    )

st.markdown(
    """
    ### Dashboard Sections
    Use the sidebar to switch between the two analytical views:
    1. **Retention & Deadweight:** Track how €1M/year narrows from ~167 recipients to net stayers after deadweight loss and post-grant attrition, inspect the Monte Carlo range, and calculate the budget needed to cut annual youth emigration by 1%–10%.
    2. **Opportunity Cost Lab:** Compare *Reddito di restanza* against 2026 Italian hiring, ITS scholarship/training, and startup voucher benchmarks on a same-headcount and break-even basis.
    """
)

with st.expander("Methodology & Key Caveats", expanded=True):
    st.markdown(
        """
        1. **No ex-post evaluation data exists yet:** *Reddito di restanza* is newly enacted (2027–2029). The default **80% deadweight loss** and **35% 3-year persistence** are transparent **ex-ante priors** anchored to cash-transfer literature (*IZA Policy Paper No. 191*), not causal estimates from Sicily. Use the 3 presets (`Base`, `Conservative`, `Optimistic`) and sliders—they stay synced across both pages.
        2. **Gross vs. net benchmark comparison:** On Page 2, *Reddito di restanza* is priced **net after deadweight loss** (e.g., €30,000 per extra stayer at 80% DWL), whereas the 4 statutory benchmarks (*Bonus Giovani Sud*, *INPS ITS*, *ITS Training*, *Resto al Sud 2.0*) are **gross statutory unit costs** per beneficiary. Those alternatives carry their own employer substitution, dropout, or startup failure rates—and not all directly prevent emigration.
        3. **Outflow denominator nuance:** The ~6,580/yr baseline reflects **2013–2025 ISTAT deregistrations of young Italian graduates** (`Tav. 10 & 16`). Broader youth migration (including non-graduates) is larger (~11,000/yr order-of-magnitude CNEL fallback in `src/config.py`).
        """
    )
