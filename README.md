# Sicily *Reddito di Restanza* — Policy & Opportunity Cost Lab

**Core Question:**  
*Does €500/month for one year actually change who leaves Sicily—or what would it take to buy the same retention more cheaply?*

More formally: under realistic behavioral and budget assumptions, how many **net additional person-years** of youth retention does Sicily’s **€1M/year** *Reddito di restanza* buy, what is its implied **cost per net prevented departure**, and under what conditions do alternative allocations—hiring co-financing, student/commuter mobility & housing support, or targeted skills funding—dominate it on the efficiency frontier?

## Policy Baseline (2027–2029 Budget Context)
- **Transfer:** Up to **€500/month for 12 months** (max **€6,000/year** per recipient).
- **Eligibility:** Youth aged **18–25** resident in Sicily, household income up to **€35,000/year**, earmarked for housing/rent, study, training, work tools, driving license, mobility, or business launch.
- **Budget:** **€1M/year** enacted (vs. **€25M/year** initially proposed), capping full annual grants at **~166 recipients/year** against an average youth outflow of roughly **10,000–12,000/year** (163,000 in 2011–2024 per CNEL).

## Repository Structure
- `src/config.py` — Policy parameters, behavioral priors (deadweight loss, persistence/delay), and alternative policy benchmarks.
- `src/ingest.py` — Public data loading and normalization (ISTAT, AlmaLaurea, CNEL/budget figures).
- `src/retention_model.py` — Additionality, multi-year persistence (person-years), stay-vs.-leave NPV, and Monte Carlo simulation.
- `src/opportunity_cost.py` — Break-even thresholds and budget comparisons across alternative youth policies.
- `src/charts.py` — Reusable Plotly figure builders.
- `app/streamlit_app.py` & `app/pages/` — Interactive multi-page Streamlit dashboard.
- `tests/` — Unit tests for budget constraints, edge cases, and break-even math.