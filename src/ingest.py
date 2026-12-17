from pathlib import Path

import pandas as pd

from src.config import DEFAULT_PRIORS

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
PROCESSED_OUTFLOW_FILE = PROCESSED_DIR / "sicily_youth_outflow.csv"


def ensure_data_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def build_processed_outflow_from_csv(
    raw_csv_path: Path,
    year_col: str = "year",
    outflow_col: str = "youth_outflow",
    output_path: Path = PROCESSED_OUTFLOW_FILE,
) -> pd.DataFrame:
    """
    Read a raw annual youth outflow CSV, validate required columns,
    clean numeric values, and save to data/processed/.
    """
    ensure_data_dirs()
    if not raw_csv_path.exists():
        raise FileNotFoundError(f"Raw data file not found: {raw_csv_path}")

    df = pd.read_csv(raw_csv_path)
    missing = {year_col, outflow_col} - set(df.columns)
    if missing:
        raise ValueError(f"Missing expected columns in {raw_csv_path}: {sorted(missing)}")

    cleaned = (
        df[[year_col, outflow_col]]
        .rename(columns={year_col: "year", outflow_col: "youth_outflow"})
        .dropna()
        .copy()
    )
    cleaned["year"] = cleaned["year"].astype(int)
    cleaned["youth_outflow"] = pd.to_numeric(cleaned["youth_outflow"], errors="coerce")
    cleaned = cleaned.dropna(subset=["youth_outflow"]).sort_values("year").reset_index(drop=True)

    if cleaned.empty or (cleaned["youth_outflow"] <= 0).any():
        raise ValueError("Cleaned outflow series must be non-empty with strictly positive values.")

    cleaned.to_csv(output_path, index=False)
    return cleaned


def load_outflow_baseline(
    processed_path: Path = PROCESSED_OUTFLOW_FILE,
    default_annual_outflow: float = DEFAULT_PRIORS.baseline_annual_youth_outflow,
) -> dict[str, object]:
    """
    Return the latest annual outflow benchmark and metadata.
    Uses the processed dataset if present; otherwise falls back to config defaults.
    """
    if processed_path.exists():
        df = pd.read_csv(processed_path)
        if not df.empty and {"year", "youth_outflow"}.issubset(df.columns):
            latest_avg = float(df["youth_outflow"].mean())
            min_yr, max_yr = int(df["year"].min()), int(df["year"].max())
            return {
                "annual_outflow": latest_avg,
                "source": f"Processed CSV ({min_yr}–{max_yr} average, n={len(df)} yrs)",
                "df": df,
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