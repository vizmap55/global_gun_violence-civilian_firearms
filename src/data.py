"""Paths and loaders for the raw datasets.

The raw CSVs in data/raw/ are never modified; cleaned outputs go to data/processed/.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"
REPORTS = ROOT / "reports"

RAW_FILES = {
    "civilian_firearms": "civilian_firearms_2017.csv",
    "profile": "country_gun_profile.csv",
    "panel": "firearm_homicides_country_year.csv",
    "long_run": "homicide_long_run_western_europe.csv",
}


def load_raw(name: str) -> pd.DataFrame:
    """Load one raw dataset by its short name (see RAW_FILES)."""
    return pd.read_csv(RAW / RAW_FILES[name])


def load_all_raw() -> dict[str, pd.DataFrame]:
    """Load every raw dataset, keyed by short name."""
    return {name: load_raw(name) for name in RAW_FILES}
