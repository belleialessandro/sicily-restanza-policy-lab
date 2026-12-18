from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DEFAULT_PRIORS

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
PROCESSED_OUTFLOW_FILE = PROCESSED_DIR / "sicily_youth_outflow.csv"


def ensure_data_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def build_processed_outflow_from_csv(
    raw_csv_path: str | Path,
    year_col: str = "year",
    outflow_col: str = "youth_outflow",
    output_path: str | Path = PROCESSED_OUTFLOW_FILE,
) -> pd.DataFrame:
    """
    Read a raw annual youth outflow CSV, validate required columns,
    clean numeric values, and save to data/processed/.
    """
    raw_path = Path(raw_csv_path)
    out_path = Path(output_path)
    ensure_data_dirs()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw data file not found: {raw_path}")

    df = pd.read_csv(raw_path)
    missing = {year_col, outflow_col} - set(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns in {raw_path}: {sorted(missing)}")

    cleaned = (
        df[[year_col, outflow_col]]
        .rename(columns={year_col: "year", outflow_col: "youth_outflow"})
        .dropna()
        .copy()
    )
    cleaned["year"] = pd.to_numeric(cleaned["year"], errors="coerce")
    cleaned["youth_outflow"] = pd.to_numeric(cleaned["youth_outflow"], errors="coerce")
    cleaned = cleaned.dropna(subset=["year", "youth_outflow"]).copy()
    if not cleaned.empty:
        if not np.all(np.isfinite(cleaned["year"])) or not np.all(np.isfinite(cleaned["youth_outflow"])):
            raise ValueError("Outflow series must contain finite values only.")
        cleaned["year"] = cleaned["year"].astype(int)
    cleaned = cleaned.sort_values("year").reset_index(drop=True)

    if cleaned.empty or (cleaned["youth_outflow"] <= 0).any():
        raise ValueError("Cleaned outflow series must be non-empty with strictly positive values.")

    cleaned.to_csv(out_path, index=False)
    return cleaned


def load_outflow_baseline(
    processed_path: str | Path = PROCESSED_OUTFLOW_FILE,
    default_annual_outflow: float = DEFAULT_PRIORS.baseline_annual_youth_outflow,
) -> dict[str, object]:
    """
    Return the latest annual outflow benchmark and metadata.
    Uses the processed dataset if present; otherwise falls back to config defaults.
    """
    if not np.isfinite(default_annual_outflow) or default_annual_outflow <= 0.0:
        raise ValueError("default_annual_outflow must be finite and strictly positive.")

    path = Path(processed_path)
    if path.exists():
        df = pd.read_csv(path)
        if not df.empty and {"year", "youth_outflow"}.issubset(df.columns):
            numeric_years = pd.to_numeric(df["year"], errors="coerce")
            numeric_outflow = pd.to_numeric(df["youth_outflow"], errors="coerce")
            valid = numeric_years.notna() & numeric_outflow.notna() & np.isfinite(numeric_outflow) & (numeric_outflow > 0)
            if valid.any():
                valid_df = df.loc[valid].copy()
                valid_df["year"] = numeric_years.loc[valid].astype(int)
                valid_df["youth_outflow"] = numeric_outflow.loc[valid].astype(float)
                latest_avg = float(valid_df["youth_outflow"].mean())
                min_yr, max_yr = int(valid_df["year"].min()), int(valid_df["year"].max())
                return {
                    "annual_outflow": latest_avg,
                    "source": f"Processed CSV ({min_yr}–{max_yr} average, n={len(valid_df)} yrs)",
                    "df": valid_df,
                }

    return {
        "annual_outflow": float(default_annual_outflow),
        "source": "Default config prior (CNEL 2011–2024 order-of-magnitude benchmark)",
        "df": None,
    }


if __name__ == "__main__":
    ensure_data_dirs()
    sample_raw = RAW_DIR / "sicily_youth_outflow_raw.csv"
    if sample_raw.exists():
        out = build_processed_outflow_from_csv(sample_raw)
        print(f"Saved {len(out)} rows to {PROCESSED_OUTFLOW_FILE}")
    else:
        print(
            f"No raw file found at {sample_raw}. "
            "Drop an ISTAT/CNEL CSV there with columns 'year,youth_outflow' and re-run."
        )