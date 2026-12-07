"""Cleaning pipeline: raw CSVs -> analysis tables in data/processed/.

Every rule comes from notebooks/01_data_audit.ipynb or the dataset's own
documentation on Kaggle, and is recorded in reports/cleaning_log.csv.

Run from the project root to rebuild everything:
    python -m src.cleaning
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data import PROCESSED, REPORTS, load_all_raw

# Cross-section window: matches the avg_2013_2022_* columns of the source profile.
WINDOW = (2013, 2022)
# Trend windows: total homicide is reported from 2000; firearm homicide only from 2005,
# and with reasonable coverage from 2010. 2023+ is incomplete (reporting lag).
TREND_HOMICIDE = (2000, 2022)
TREND_FIREARM = (2010, 2022)
SMALL_STATE_POP = 500_000

FIREARM_COLS = ["firearm_homicide_rate", "firearm_homicides", "firearm_share_of_homicides_pct"]

REGION_KO = {
    "Europe & Central Asia": "유럽·중앙아시아",
    "Sub-Saharan Africa": "사하라 이남 아프리카",
    "Latin America & Caribbean": "중남미·카리브",
    "East Asia & Pacific": "동아시아·태평양",
    "Middle East, North Africa, Afghanistan & Pakistan": "중동·북아프리카",
    "South Asia": "남아시아",
    "North America": "북미",
}
INCOME_KO = {
    "High income": "고소득",
    "Upper middle income": "중상위소득",
    "Lower middle income": "중하위소득",
    "Low income": "저소득",
}
INCOME_ORDER = ["저소득", "중하위소득", "중상위소득", "고소득"]


class CleaningLog:
    """Collects one entry per applied rule so every change is traceable."""

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, rule: str, table: str, action: str, reason: str, n_rows: int) -> None:
        self.rows.append({"규칙": rule, "테이블": table, "조치": action, "근거": reason, "영향 행 수": n_rows})

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows)


def _add_labels(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["region_ko"] = out["region"].map(REGION_KO)
    out["income_ko"] = pd.Categorical(out["income_group"].map(INCOME_KO), categories=INCOME_ORDER, ordered=True)
    return out


# ------------------------------------------------------------------ panel
def clean_panel(panel: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    """Country-year panel with impossible / broken values blanked. All years kept."""
    p = panel.copy()

    # R1. Engineered, redundant count (= homicide_rate x population / 1e5 per dataset docs).
    p = p.drop(columns="homicides_total_est")
    log.add("R1", "panel", "homicides_total_est 컬럼 제거",
            "데이터셋 문서상 homicide_rate × 인구로 만든 파생값. 원자료 건수는 homicides", len(panel))

    # R2. Too sparse to use.
    p = p.drop(columns="seized_arms_illicit_origin_pct")
    log.add("R2", "panel", "seized_arms_illicit_origin_pct 컬럼 제거", "97% 결측", len(panel))

    # R3. Panama 2006-2011: firearm homicides exceed all homicides (published rates inconsistent).
    m = (p.iso3 == "PAN") & p.year.between(2006, 2011)
    assert (p.loc[m, "firearm_homicide_rate"] > p.loc[m, "homicide_rate"]).all()
    p.loc[m, FIREARM_COLS] = np.nan
    log.add("R3", "panel", "파나마 2006–2011 총기 지표 결측 처리",
            "총기 살인율 > 전체 살인율 (불가능한 값)", int(m.sum()))

    # R4. Brazil 2020: first year of firearm reporting; the rate more than doubles in 2021
    # while total homicide falls - a reporting change flagged in the dataset documentation.
    m = (p.iso3 == "BRA") & (p.year == 2020)
    p.loc[m, FIREARM_COLS] = np.nan
    log.add("R4", "panel", "브라질 2020 총기 지표 결측 처리",
            "보고 방식 변경으로 인한 단절 (2020→2021 총기 살인율 2.3배, 전체 살인율은 감소)", int(m.sum()))

    # R5. IPV female victim rate cannot exceed the female homicide rate it is part of.
    m = p.ipv_female_victim_rate > p.female_homicide_rate
    p.loc[m, "ipv_female_victim_rate"] = np.nan
    log.add("R5", "panel", "IPV 여성 피해율 결측 처리", "부분집합(IPV)이 전체 여성 살인율보다 큼", int(m.sum()))

    return _add_labels(p)


# ------------------------------------------------------------------ country cross-section
def build_country_table(panel_clean: pd.DataFrame, profile: pd.DataFrame,
                        civ: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    """One row per country: 2013-2022 averages from the cleaned panel + 2017 gun ownership."""
    w = panel_clean[panel_clean.year.between(*WINDOW)]
    g = w.groupby("iso3")

    avg_cols = {
        "homicide_rate": "homicide_rate_avg",
        "firearm_homicide_rate": "firearm_homicide_rate_avg",
        "firearm_share_of_homicides_pct": "firearm_share_pct_avg",
        "female_homicide_rate": "female_homicide_rate_avg",
        "male_homicide_rate": "male_homicide_rate_avg",
        "population": "population_avg",
        "gdp_per_capita_usd": "gdp_per_capita_usd_avg",
        "gini_index": "gini_index_avg",
        "unemployment_pct": "unemployment_pct_avg",
        "urban_population_pct": "urban_population_pct_avg",
        "male_15_64_share_pct": "male_15_64_share_pct_avg",
        "military_spending_pct_gdp": "military_spending_pct_gdp_avg",
        "secondary_school_enrollment_pct": "secondary_school_enrollment_pct_avg",
    }
    avgs = g[list(avg_cols)].mean().rename(columns=avg_cols)
    counts = g[["homicide_rate", "firearm_homicide_rate", "gini_index"]].count().rename(columns={
        "homicide_rate": "n_years_homicide",
        "firearm_homicide_rate": "n_years_firearm",
        "gini_index": "n_years_gini",
    })
    log.add("R6", "country", "사회경제 변수를 2013–2022 가용 연도 평균으로 재계산",
            "profile의 2017년 단일 값은 41–69% 결측. 기간 평균이 커버리지가 높고 살인율 기간과 일치", len(avgs))

    base = profile[["iso3", "country", "region", "income_group", "latitude", "longitude",
                    "firearms_per_100_people", "civilian_firearms", "registered_firearms"]]
    out = (base.merge(civ[["iso3", "computation_method"]], on="iso3", how="left")
               .merge(avgs, on="iso3", how="left")
               .merge(counts, on="iso3", how="left"))
    for c in counts.columns:
        out[c] = out[c].fillna(0).astype(int)

    # The UK row in the profile aggregates England & Wales, Scotland and Northern Ireland,
    # so it has no single computation_method in the 2017 table.
    out.loc[out.iso3 == "GBR", "computation_method"] = "aggregate of UK nations"

    out["is_small_state"] = out["population_avg"] < SMALL_STATE_POP
    out["is_usa"] = out["iso3"] == "USA"
    out["in_main_sample"] = out["firearm_homicide_rate_avg"].notna() & out["firearms_per_100_people"].notna()
    log.add("R7", "country", "분석 표본 플래그(in_main_sample), 소국(is_small_state), 미국(is_usa) 표시",
            "총기 살인율 평균과 보유율이 모두 있는 국가 = 메인 표본. 소국·미국은 견고성 점검용", int(out["in_main_sample"].sum()))

    return _add_labels(out)


# ------------------------------------------------------------------ balanced trend panels
def balanced_panel(panel_clean: pd.DataFrame, col: str, window: tuple[int, int],
                   log: CleaningLog, rule: str) -> pd.DataFrame:
    """Countries with a value in every year of the window, so yearly averages compare like with like."""
    w = panel_clean[panel_clean.year.between(*window)]
    n_years = window[1] - window[0] + 1
    complete = w.groupby("iso3")[col].count().loc[lambda s: s == n_years].index
    out = w[w.iso3.isin(complete)][["iso3", "country", "region", "region_ko", "income_group", "income_ko",
                                    "year", col, "population"]].reset_index(drop=True)
    log.add(rule, f"trend_{col}", f"{window[0]}–{window[1]} 매년 {col} 값이 있는 국가만 남긴 균형 패널",
            "불균형 패널의 연도별 평균은 보고 국가 구성 변화로 왜곡됨", len(complete))
    return out


# ------------------------------------------------------------------ long run
def clean_long_run(lr: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    """Tag each point as an annual statistic or a sparse historical estimate (period midpoint)."""
    out = lr.sort_values(["country", "year"]).reset_index(drop=True)
    out["series_type"] = "historical_estimate"
    for country, d in out.groupby("country"):
        gaps = np.diff(d.year.values)
        # Annual run = trailing stretch where every step is one year.
        start = next((i for i in range(len(gaps)) if (gaps[i:] == 1).all()), None)
        if start is not None:
            out.loc[d.index[start:], "series_type"] = "annual"
    n_hist = int((out.series_type == "historical_estimate").sum())
    log.add("R10", "long_run", "series_type 추가 (annual / historical_estimate)",
            "1950년 전후 이전 값은 수십 년 간격의 역사적 추정치(기간 중앙 연도)로 연간 통계와 성격이 다름", n_hist)
    return out


# ------------------------------------------------------------------ run all
def run(save: bool = True) -> dict[str, pd.DataFrame]:
    raw = load_all_raw()
    log = CleaningLog()

    panel_clean = clean_panel(raw["panel"], log)
    country = build_country_table(panel_clean, raw["profile"], raw["civilian_firearms"], log)
    trend_h = balanced_panel(panel_clean, "homicide_rate", TREND_HOMICIDE, log, "R8")
    trend_f = balanced_panel(panel_clean, "firearm_homicide_rate", TREND_FIREARM, log, "R9")
    long_run = clean_long_run(raw["long_run"], log)

    tables = {
        "panel_clean": panel_clean,
        "country_analysis": country,
        "trend_homicide_balanced": trend_h,
        "trend_firearm_balanced": trend_f,
        "long_run_clean": long_run,
    }
    cleaning_log = log.to_frame()

    if save:
        PROCESSED.mkdir(parents=True, exist_ok=True)
        for name, df in tables.items():
            df.to_csv(PROCESSED / f"{name}.csv", index=False, encoding="utf-8-sig")
        cleaning_log.to_csv(REPORTS / "cleaning_log.csv", index=False, encoding="utf-8-sig")

    tables["cleaning_log"] = cleaning_log
    return tables


if __name__ == "__main__":
    out = run()
    for name, df in out.items():
        print(f"{name:26s} {df.shape}")
