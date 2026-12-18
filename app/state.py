import streamlit as st

from src.config import DEFAULT_POLICY, DEFAULT_PRIORS, SCENARIO_PRESETS

PRESET_NAMES: list[str] = list(SCENARIO_PRESETS.keys())


def init_shared_state() -> None:
    """Initialize cross-page session state keys for synced policy controls."""
    default_preset_name = PRESET_NAMES[0]
    default_preset = SCENARIO_PRESETS[default_preset_name]

    defaults: dict[str, object] = {
        "shared_preset_name": default_preset_name,
        "shared_budget_m": float(DEFAULT_POLICY.enacted_annual_budget_eur / 1_000_000.0),
        "shared_monthly_grant": int(DEFAULT_POLICY.monthly_grant_eur),
        "shared_dwl_pct": int(round(default_preset.deadweight_loss_mean * 100)),
        "shared_dwl_sd_pct": int(round(default_preset.deadweight_loss_sd * 100)),
        "shared_yr3_mean_pct": int(round(default_preset.three_year_retention_mean * 100)),
        "shared_yr3_sd_pct": int(round(default_preset.three_year_retention_sd * 100)),
        "shared_n_sim": int(DEFAULT_PRIORS.n_simulations),
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def apply_preset_to_shared_state(
    preset_name: str,
    widget_map: dict[str, str] | None = None,
) -> None:
    """
    Sync shared behavioral priors (and optionally active page widget keys)
    to the chosen preset.
    """
    preset = SCENARIO_PRESETS[preset_name]
    st.session_state["shared_preset_name"] = preset_name
    st.session_state["shared_dwl_pct"] = int(round(preset.deadweight_loss_mean * 100))
    st.session_state["shared_dwl_sd_pct"] = int(round(preset.deadweight_loss_sd * 100))
    st.session_state["shared_yr3_mean_pct"] = int(round(preset.three_year_retention_mean * 100))
    st.session_state["shared_yr3_sd_pct"] = int(round(preset.three_year_retention_sd * 100))

    if widget_map:
        for shared_key, widget_key in widget_map.items():
            st.session_state[widget_key] = st.session_state[shared_key]
