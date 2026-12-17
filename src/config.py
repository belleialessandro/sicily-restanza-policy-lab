from dataclasses import dataclass


@dataclass(frozen=True)
class RestanzaPolicyConfig:
    enacted_annual_budget_eur: float = 1_000_000.0
    proposed_annual_budget_eur: float = 25_000_000.0
    monthly_grant_eur: float = 500.0
    grant_months: int = 12
    max_household_income_eur: float = 35_000.0
    min_age: int = 18
    max_age: int = 25

    @property
    def max_annual_grant_eur(self) -> float:
        return self.monthly_grant_eur * self.grant_months

    @property
    def max_full_recipients_enacted(self) -> float:
        return self.enacted_annual_budget_eur / self.max_annual_grant_eur


@dataclass(frozen=True)
class BehavioralPriors:
    # Share of recipients who would have stayed anyway over the next 12 months
    deadweight_loss_mean: float = 0.80
    deadweight_loss_sd: float = 0.10

    # Of those who stay in Year 1 *because* of the grant, share still in Sicily by Year 3
    # (captures pure 1-year delay vs. multi-year retention)
    three_year_retention_share_mean: float = 0.35
    three_year_retention_share_sd: float = 0.12

    # Reference annual youth outflow from Sicily (order-of-magnitude benchmark)
    baseline_annual_youth_outflow: float = 11_000.0
    n_simulations: int = 10_000
    random_seed: int = 42


@dataclass(frozen=True)
class AlternativePolicyBenchmark:
    name: str
    unit_cost_eur: float
    unit_label: str
    notes: str


DEFAULT_POLICY = RestanzaPolicyConfig()
DEFAULT_PRIORS = BehavioralPriors()

@dataclass(frozen=True)
class ScenarioPreset:
    name: str
    deadweight_loss_mean: float
    deadweight_loss_sd: float
    three_year_retention_mean: float
    rationale: str


SCENARIO_PRESETS: dict[str, ScenarioPreset] = {
    "Base (Balanced Prior)": ScenarioPreset(
        name="Base (Balanced Prior)",
        deadweight_loss_mean=0.80,
        deadweight_loss_sd=0.10,
        three_year_retention_mean=0.35,
        rationale=(
            "Unconditional eligibility yields high deadweight loss; "
            "1-year duration implies moderate post-grant attrition."
        ),
    ),
    "Conservative (Data-Anchored)": ScenarioPreset(
        name="Conservative (Data-Anchored)",
        deadweight_loss_mean=0.90,
        deadweight_loss_sd=0.05,
        three_year_retention_mean=0.15,
        rationale=(
            "Closer to demographic leaving rates; reflects empirical evidence "
            "(e.g., IZA Policy Paper No. 191) that temporary transfers mostly delay departure."
        ),
    ),
    "Optimistic (Best Case for Policy)": ScenarioPreset(
        name="Optimistic (Best Case for Policy)",
        deadweight_loss_mean=0.65,
        deadweight_loss_sd=0.10,
        three_year_retention_mean=0.55,
        rationale=(
            "Assumes applicants are mostly on the margin of leaving and "
            "local jobs anchor over half of them by Year 3."
        ),
    ),
}

ALTERNATIVE_POLICIES: tuple[AlternativePolicyBenchmark, ...] = (
    AlternativePolicyBenchmark(
        name="Youth Hiring Co-Financing (Bonus Giovani Sud 2026)",
        unit_cost_eur=7_800.0,
        unit_label="annual permanent hire exemption (€650/mo max)",
        notes=(
            "2026 Youth Bonus ceiling for Southern Italy: up to €650/month contribution "
            "exemption (€7,800/year). Exposed to employer substitution effects."
        ),
    ),
    AlternativePolicyBenchmark(
        name="Off-Site Student Housing / Mobility (INPS ITS 2026/27)",
        unit_cost_eur=4_000.0,
        unit_label="student scholarship / year",
        notes=(
            "Official INPS 2026/2027 ITS Academy off-site scholarship (€4,000/year). "
            "Lowers recurring housing costs for technical students."
        ),
    ),
    AlternativePolicyBenchmark(
        name="ITS Academy Training (Public Co-Funding Proxy)",
        unit_cost_eur=2_000.0,
        unit_label="participant / year (conservative tuition proxy)",
        notes=(
            "Based on regional ITS co-funding benchmarks (typically €0–€2,000/biennium "
            "for students alongside FSE+/MIM funding); full state delivery cost is higher."
        ),
    ),
    AlternativePolicyBenchmark(
        name="Youth Entrepreneurship Voucher (Resto al Sud 2.0)",
        unit_cost_eur=40_000.0,
        unit_label="startup voucher (under 35, South)",
        notes=(
            "Invitalia / FSE+ 2021–2027 Resto al Sud 2.0 non-repayable voucher up to "
            "€40,000 (up to €50,000 for qualifying projects); excludes primary agriculture/fishing."
        ),
    ),
)