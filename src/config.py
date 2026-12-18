from dataclasses import dataclass

import numpy as np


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
        if self.max_annual_grant_eur <= 0:
            raise ValueError("max_annual_grant_eur must be strictly positive.")
        return self.enacted_annual_budget_eur / self.max_annual_grant_eur

    def __post_init__(self) -> None:
        if self.enacted_annual_budget_eur < 0:
            raise ValueError("enacted_annual_budget_eur must be non-negative.")
        if self.proposed_annual_budget_eur < 0:
            raise ValueError("proposed_annual_budget_eur must be non-negative.")
        if self.monthly_grant_eur <= 0 or self.grant_months <= 0:
            raise ValueError("monthly_grant_eur and grant_months must be strictly positive.")
        if self.min_age > self.max_age:
            raise ValueError("min_age must not exceed max_age.")


@dataclass(frozen=True)
class BehavioralPriors:
    # Share of recipients who would have stayed anyway over the next 12 months
    deadweight_loss_mean: float = 0.80
    deadweight_loss_sd: float = 0.10

    # Of those who stay in Year 1 *because* of the grant, share still in Sicily by Year 3
    # (captures pure 1-year delay vs. multi-year retention)
    three_year_retention_share_mean: float = 0.35
    three_year_retention_share_sd: float = 0.12

    # Reference annual youth outflow fallback when processed ISTAT CSV is absent
    # (CNEL 2011–2024 order-of-magnitude total youth outflow benchmark)
    baseline_annual_youth_outflow: float = 11_000.0
    n_simulations: int = 10_000
    random_seed: int = 42

    def __post_init__(self) -> None:
        if not (0.0 <= self.deadweight_loss_mean <= 1.0) or self.deadweight_loss_sd < 0.0:
            raise ValueError("deadweight_loss_mean must be in [0, 1] and sd non-negative.")
        if (
            not (0.0 <= self.three_year_retention_share_mean <= 1.0)
            or self.three_year_retention_share_sd < 0.0
        ):
            raise ValueError("three_year_retention_share_mean must be in [0, 1] and sd non-negative.")
        if not np.isfinite(self.baseline_annual_youth_outflow) or self.baseline_annual_youth_outflow <= 0:
            raise ValueError("baseline_annual_youth_outflow must be finite and strictly positive.")
        if self.n_simulations <= 0:
            raise ValueError("n_simulations must be a positive integer.")


@dataclass(frozen=True)
class AlternativePolicyBenchmark:
    name: str
    unit_cost_eur: float
    unit_label: str
    notes: str

    def __post_init__(self) -> None:
        if not np.isfinite(self.unit_cost_eur) or self.unit_cost_eur <= 0.0:
            raise ValueError("unit_cost_eur must be finite and strictly positive.")


DEFAULT_POLICY = RestanzaPolicyConfig()
DEFAULT_PRIORS = BehavioralPriors()

@dataclass(frozen=True)
class ScenarioPreset:
    name: str
    deadweight_loss_mean: float
    deadweight_loss_sd: float
    three_year_retention_mean: float
    rationale: str
    three_year_retention_sd: float = DEFAULT_PRIORS.three_year_retention_share_sd

    def __post_init__(self) -> None:
        if not (0.0 <= self.deadweight_loss_mean <= 1.0) or self.deadweight_loss_sd < 0.0:
            raise ValueError("Preset deadweight_loss_mean must be in [0, 1] and sd non-negative.")
        if not (0.0 <= self.three_year_retention_mean <= 1.0) or self.three_year_retention_sd < 0.0:
            raise ValueError("Preset three_year_retention_mean must be in [0, 1] and sd non-negative.")


SCENARIO_PRESETS: dict[str, ScenarioPreset] = {
    "Base (Balanced Prior)": ScenarioPreset(
        name="Base (Balanced Prior)",
        deadweight_loss_mean=0.80,
        deadweight_loss_sd=0.10,
        three_year_retention_mean=0.35,
        three_year_retention_sd=0.12,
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
        three_year_retention_sd=0.08,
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
        three_year_retention_sd=0.12,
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
        unit_label="annual permanent hire exemption (€650/mo max, up to 24 mos)",
        notes=(
            "2026 Bonus Giovani ZES Unica ceiling (D.L. 62/2026 Art. 2; INPS Circ. 55/2026): "
            "100% employer social-contribution exemption (excl. INAIL) up to €650/month "
            "(€7,800/year) for 12–24 months on permanent hires of disadvantaged under-35s. "
            "Requires net headcount increase; exposed to employer substitution effects."
        ),
    ),
    AlternativePolicyBenchmark(
        name="Off-Site Student Housing / Mobility (INPS ITS 2026/27)",
        unit_cost_eur=4_000.0,
        unit_label="student scholarship / year",
        notes=(
            "Official INPS 2026/2027 ITS Academy off-site scholarship (€4,000/year; "
            "120 national slots for dependents of public-sector employees studying ≥100 km "
            "away in another province). Useful housing-cost proxy, though narrow eligibility."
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
        unit_label="one-off startup voucher (under 35, South)",
        notes=(
            "Invitalia / PN Giovani, Donne e Lavoro FSE+ 2021–2027 non-repayable 100% "
            "startup voucher up to €40,000 (up to €50,000 with +€10,000 digital/green/"
            "innovation top-up; alternative 75%/70% investment grants up to €120k/€200k). "
            "Excludes primary agriculture, fishing, aquaculture, and current operating expenses."
        ),
    ),
)