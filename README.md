<div align="center">

# 📊 Sicily *Reddito di Restanza* — Policy & Opportunity Cost Lab

**An ex-ante policy evaluation & Monte Carlo simulation tool assessing the retention efficiency of Sicily's youth cash transfer.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Multi--Page%20App-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Interactive%20Charts-3F4F75?logo=plotly&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?logo=pytest&logoColor=white)

</div>

---

## 🎯 Core Question

> **Does €500/month for one year actually change who leaves Sicily—or what would it take to buy the same retention more cheaply?**

More formally: under realistic behavioral and budget assumptions, how many **net additional person-years** of youth retention does Sicily’s **€1M/year** *Reddito di restanza* buy, what is its implied **cost per net prevented departure**, and under what conditions do alternative allocations—hiring co-financing, off-site student housing/mobility support, ITS training, or youth entrepreneurship vouchers—dominate it on the efficiency frontier?

---

## 📌 Policy Context & Baseline Numbers

| Parameter | Value | Details |
| :--- | :---: | :--- |
| **Measure** | *Reddito di restanza* (ARS) | Up to **€500/month for 12 months** (max **€6,000/year** per beneficiary) |
| **Eligibility** | Age 18–25, Sicily | Resident in Sicily, household income ≤ **€35,000/year** (rent, tuition, training, tools, mobility, startup) |
| **Enacted Budget** | **€1M/year** | Experimental **2027–2029** allocation vs. **€25M/year** originally proposed — caps full annual grants at **~166.7 recipients/year** |
| **Outflow Baseline** | **~6,580 / year** | 2013–2025 ISTAT average for young Italian graduates (`85,543` total; peak `8,952` in 2023). *Note: `src/config.py` falls back to `11,000/yr` (CNEL total youth outflow benchmark) if `data/processed/sicily_youth_outflow.csv` has not been generated.* |

---

## 🧠 Why Deadweight Loss Matters 

When a government offers **€500/month for one year** to young people aged 18–25 under an income cap—without checking whether they actually planned to leave—most recipients are already going to stay in Sicily over the next 12 months (studying, living at home, or working locally). Paying people who would have stayed anyway is called **deadweight loss**: money spent without changing the outcome.

In the **Base scenario (`80%` deadweight loss)**, roughly **4 out of 5 recipients** would have stayed regardless of the bonus, so only **1 in 5** represents a *net additional* stayer:
* With a **€1M/year** budget (~166.7 max full recipients), **~33.3 net additional youth** stay in Year 1—a **~0.51% reduction** in the average annual outflow of ~6,580 young graduates.
* That raises the effective fiscal cost from **€6,000 per recipient** to **€30,000 per net retained youth** (`€6,000 / (1 - 0.80)`).
* Because a newly approved measure has no ex-post data yet, `80%` is presented as a sensible **middle-of-the-road baseline**, paired with interactive sliders and **Conservative (`90%`)** / **Optimistic (`65%`)** presets so anyone can stress-test the result.

---

## 📈 Key Analytical Takeaways *(Base Scenario, €1M Budget)*

* **Net Year-1 Retention:** **~33.3 additional youth/year** (~0.51% of the 2013–2025 annual young-graduate outflow average).
* **Effective Cost per Net Year-1 Stayer:** **€30,000** (`€1,000,000 / 33.3`).
* **3-Year Persistence & Person-Years:** With **35% 3-year persistence** among Year-1 marginal stayers (`~11.7` still retained at Year 3 and linear Year-2 interpolation), the budget buys **~67.5 net additional person-years** over a 3-year window (**~€14,815 per person-year**).

### Opportunity Cost vs. 2026 Italian Statutory Benchmarks
*Budget required to reach the same **~33.3** target retention headcount:*

| Policy Allocation | Statutory Unit Cost | Same-Target Budget | Delta vs. *Restanza* |
| :--- | :---: | :---: | :---: |
| ***Reddito di restanza* (Net Retained)** | **€30,000 / yr** *(at 80% DWL)* | **€1,000,000** | — |
| **Bonus Giovani Sud 2026** *(€650/mo × 12, up to 24 mos)* | €7,800 / yr | €260,000 | `-€740,000` |
| **INPS ITS Academy 2026/27** *(off-site scholarship)* | €4,000 / yr | €133,333 | `-€866,667` |
| **ITS Academy Training** *(co-funding tuition proxy)* | €2,000 / yr | €66,667 | `-€933,333` |
| **Resto al Sud 2.0** *(one-off voucher; up to €50k w/ top-up)* | €40,000 *(one-off)* | €1,333,333 | `+€333,333` |

> *Note: Benchmark figures reflect **gross statutory/program unit costs per beneficiary**, not net causal retention costs, as each alternative carries its own substitution or failure rate.*

---

## 🎛️ Behavioral Scenarios & Assumptions

| Scenario | Deadweight Loss | DWL Std. Dev. | 3-Year Persistence | Rationale |
| :--- | :---: | :---: | :---: | :--- |
| **Base** *(Balanced Prior)* | `80%` | `10 pp` | `35%` | Unconditional eligibility creates high deadweight loss; 1-year horizon implies moderate post-grant attrition. |
| **Conservative** *(Data-Anchored)* | `90%` | `5 pp` | `15%` | Closer to baseline non-migrating shares; aligns with evidence (*IZA Policy Paper No. 191*) that short-term transfers often delay rather than prevent departure. |
| **Optimistic** *(Best Case for Policy)* | `65%` | `10 pp` | `55%` | Assumes higher self-selection among marginal movers and local job absorption keeping over half by Year 3. |

---

## 🗂️ Repository Structure

```text
sicily-restanza-policy-lab/
├── data/
│   ├── raw/                     # Raw CSVs (sicily_youth_outflow_raw.csv from ISTAT Tav. 10 & 16)
│   └── processed/               # Cleaned outputs generated by src/ingest.py
├── src/
│   ├── __init__.py
│   ├── config.py                # Policy constants, scenario presets, and 2026 benchmark unit costs
│   ├── ingest.py                # CSV validation, cleaning, and config fallback
│   ├── retention_model.py       # Monte Carlo additionality, 3-year persistence, and outflow solver
│   ├── opportunity_cost.py      # Fixed-budget reach, same-target budget, and break-even DWL grid
│   └── charts.py                # Reusable Plotly visualizations
├── app/
│   ├── __init__.py
│   ├── state.py                 # Cross-page Streamlit session-state sync for presets & controls
│   ├── streamlit_app.py         # Main landing page
│   └── pages/
│       ├── 01_Retention_and_Deadweight.py
│       └── 02_Opportunity_Cost_Lab.py
├── tests/
│   └── test_models.py           # Unit tests for models, break-even math, and data ingestion
├── requirements.txt
└── README.md
```

---

## 🚀 Quickstart

```bash
# 1. Clone and enter the repository
git clone https://github.com/belleialessandro/sicily-restanza-policy-lab.git
cd sicily-restanza-policy-lab

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Ingest the raw ISTAT dataset into data/processed/
python -m src.ingest

# 5. Run the unit test suite
python -m pytest -v

# 6. Launch the multi-page Streamlit dashboard
PYTHONPATH=. streamlit run app/streamlit_app.py
```

*(If `data/raw/sicily_youth_outflow_raw.csv` is not present, the app gracefully falls back to the default prior in `src/config.py`.)*

---

## 📚 Data Sources & References

* **Youth Graduate Outflow (2013–2025):** [ISTAT — Demo (*Trasferimenti di residenza*, `Tavola 10` & `Tavola 16`)](https://demo.istat.it/tavole/?t=apr4) — Italian graduates aged `0–24` and `25–34` (`25–39` in 2013–2015) deregistered from Sicily for other Italian regions (`Tav. 16`) and abroad (`Tav. 10`).
* **Macro Context (2011–2024):** [CNEL — Rapporto *"L'attrattività dell'Italia per i giovani"*](https://www.cnel.it/comunicazione-e-stampa/notizie/news/detail/2025/12/04/rapporto-cnel-l-attrattivita-dell-italia-per-i-giovani-dei-paesi-avanzati-le-principali-evidenze) — order-of-magnitude human capital outflow benchmark.
* **Transfer Persistence Literature:** *IZA Policy Paper No. 191* (*"Do Cash Transfers Deter Migration?"*) — empirical evidence on temporary deterrence effects of short-term cash transfers.
* **2026 Policy Benchmarks:**
  * *Bonus Giovani Sud 2026*: [INPS Portal](https://www.inps.it) — D.L. 30 aprile 2026, n. 62 (Art. 2, converted by L. 112/2026) & Circolare INPS n. 55 del 14 maggio 2026 (€650/month ZES Unica ceiling, 100% employer contribution exemption excl. INAIL, 12–24 months for permanent hires of disadvantaged under-35s).
  * *INPS ITS Academy 2026/27*: [INPS — Borse di studio ITS Academy](https://www.inps.it/prestazioni-servizi/borse-di-studio-per-la-frequenza-di-istituti-tecnici-superiori-its) (€4,000/year off-site student housing scholarship; 120 national slots for dependents of public-sector employees studying ≥100 km away in another province).
  * *Resto al Sud 2.0*: [Invitalia](https://www.invitalia.it) — PN *Giovani, Donne e Lavoro* FSE+ 2021–2027 (non-repayable 100% startup voucher up to €40,000, or up to €50,000 with +€10,000 digital/green/innovation top-up; alternative 75%/70% investment grants up to €120k/€200k).

