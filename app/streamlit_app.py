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
    help="Annual allocation in the 2027–2029 budget cycle (vs. €25M originally proposed).",
)
c2.metric(
    "Max Annual Grant / Youth",
    f"€{DEFAULT_POLICY.max_annual_grant_eur:,.0f}",
    f"€{DEFAULT_POLICY.monthly_grant_eur:.0f}/mo × {DEFAULT_POLICY.grant_months} mo",
)
c3.metric(
    "Max Full Recipients / Yr",
    f"~{DEFAULT_POLICY.max_full_recipients_enacted:.0f}",
    help="Hard budget ceiling assuming full annual payout per recipient.",
)
c4.metric(
    "Ref. Annual Youth Outflow",
    f"~{annual_outflow_ref:,.0f}",
    help=f"Source: {baseline['source']}",
)

st.markdown(
    """
    ### How to Use This Dashboard
    Use the sidebar to switch between the two analytical labs:
    1. **Retention & Deadweight:** Test how **deadweight loss** (paying youth who would stay anyway) and **1-year delay vs. 3-year persistence** change the real net retention, person-years bought, and the budget required to cut youth emigration by 1%, 5%, or 10%.
    2. **Opportunity Cost Lab:** Compare *Reddito di restanza* against alternative policies (**hiring co-financing**, **mobility/housing support**, **targeted STEM/ITS training**, and **youth entrepreneurship**) on a fixed-budget and same-target basis, and inspect the **break-even deadweight loss curve**.
    """
)

st.info(
    "All simulations use configurable behavioral priors in `src/config.py`, and the 3 behavioral "
    "scenario presets stay synchronized across both dashboard pages. Results represent "
    "order-of-magnitude scenario estimates rather than causal forecasts."
)
