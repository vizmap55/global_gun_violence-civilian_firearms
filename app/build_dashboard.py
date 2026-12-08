"""Build the interactive dashboard: docs/index.html (one self-contained page, plotly.js from CDN).

Run from the project root after the notebooks (it reads data/processed/ and reports/model_robustness.csv):
    python app/build_dashboard.py

docs/ can be served as-is with GitHub Pages (Settings → Pages → Branch: main, folder: /docs).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import statsmodels.formula.api as smf
from plotly.offline import get_plotlyjs_version
from scipy.stats import spearmanr

from src import viz
from src.data import PROCESSED, REPORTS

OUT = ROOT / "docs" / "index.html"
REPO_URL = "https://github.com/vizmap55/-DA-global_gun_violence-civilian_firearms"
FONT = '"Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif'
GROUPS = [("유럽·중앙아시아", viz.SERIES[0]), ("중남미·카리브", viz.SERIES[1]), ("기타 지역", "#9c9c9c")]
SHIFT = 0.01  # 04_modeling과 같은 0 처리 상수


def base_layout(**kw) -> dict:
    axis = dict(gridcolor=viz.GRID, linecolor=viz.AXIS, zeroline=False, tickfont=dict(color=viz.INK_2, size=12),
                title=dict(font=dict(color=viz.INK_2, size=13)))
    layout = dict(
        font=dict(family=FONT, color=viz.INK, size=13),
        paper_bgcolor="white", plot_bgcolor="white",
        margin=dict(l=70, r=20, t=20, b=60),
        hoverlabel=dict(bgcolor="white", bordercolor=viz.AXIS, font=dict(family=FONT, color=viz.INK, size=13)),
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", font=dict(size=12)),
        xaxis=dict(axis), yaxis=dict(axis),
    )
    for k, v in kw.items():
        if k in ("xaxis", "yaxis"):
            layout[k].update(v)
        else:
            layout[k] = v
    return layout


def pow2_ticks(lo: float, hi: float):
    k = np.arange(np.floor(np.log2(lo)), np.ceil(np.log2(hi)) + 1)
    k = k[k % 2 == 0] if len(k) > 9 else k
    return [float(2 ** v) for v in k], [f"{2 ** v:g}배" if v >= 0 else f"1/{2 ** -v:g}" for v in k]


# ------------------------------------------------------------------ data
country = pd.read_csv(PROCESSED / "country_analysis.csv")
m = country[country.in_main_sample].copy().set_index("iso3", drop=False)
m["group"] = m.region_ko.where(m.region_ko.isin(["유럽·중앙아시아", "중남미·카리브"]), "기타 지역")
m["log_fh"] = np.log(m.firearm_homicide_rate_avg + SHIFT)
m["log_guns"] = np.log(m.firearms_per_100_people)
m["log_gdp"] = np.log(m.gdp_per_capita_usd_avg)
REGION = "C(region_ko, Treatment('유럽·중앙아시아'))"

# 부분회귀: 소득·지역으로 설명되는 부분을 뺀 잔차 (04_modeling 3절과 같은 계산)
ctrl = "log_gdp + " + REGION
m["px"] = np.exp(smf.ols("log_guns ~ " + ctrl, m).fit().resid)
m["py"] = np.exp(smf.ols("log_fh ~ " + ctrl, m).fit().resid)
slope = np.polyfit(np.log(m.px), np.log(m.py), 1)[0]

COLS = {"guns": "firearms_per_100_people", "fh": "firearm_homicide_rate_avg", "h": "homicide_rate_avg",
        "share": "firearm_share_pct_avg", "gini": "gini_index_avg", "gdp": "gdp_per_capita_usd_avg"}
XV = {"guns": "총기 보유율 (인구 100명당 정)", "gini": "지니계수 (0 = 완전 평등)", "gdp": "1인당 GDP (USD)"}
YV = {"fh": "총기 살인율 (10만 명당)", "h": "전체 살인율 (10만 명당)", "share": "살인 중 총기 비중 (%)"}
rho = {}
for x in XV:
    for y in YV:
        d = m[[COLS[x], COLS[y]]].dropna()
        rho[f"{x}|{y}"] = {"rho": round(float(spearmanr(d.iloc[:, 0], d.iloc[:, 1]).statistic), 2), "n": len(d)}


def clean(v):
    return None if pd.isna(v) else float(v)


countries = {
    iso: {"name": r.country, "region": r.region_ko, "income": r.income_ko, "group": r.group,
          **{k: clean(r[c]) for k, c in COLS.items()}, "px": float(r.px), "py": float(r.py)}
    for iso, r in m.iterrows()
}

# ------------------------------------------------------------------ fig 1: explorer
fig1 = go.Figure()
for grp, color in GROUPS:
    s = m[m.group == grp]
    fig1.add_scatter(x=s[COLS["guns"]], y=s[COLS["fh"]].clip(lower=SHIFT), customdata=s.index, mode="markers",
                     name=f"{grp} ({len(s)})", hovertemplate="%{hovertext}<extra></extra>",
                     marker=dict(size=10, color=color, opacity=0.9, line=dict(color="white", width=1)))
fig1.add_scatter(x=[], y=[], mode="markers+text", name="선택한 국가", showlegend=False, hoverinfo="skip",
                 textposition="top center", textfont=dict(size=13, color=viz.INK),
                 marker=dict(size=18, color="rgba(0,0,0,0)", line=dict(color=viz.INK, width=2)))
fig1.update_layout(base_layout(xaxis=dict(type="log", title=dict(text=XV["guns"])),
                               yaxis=dict(type="log", title=dict(text=YV["fh"]))))

# ------------------------------------------------------------------ fig 2: partial regression
fig2 = go.Figure()
xt, xl = pow2_ticks(m.px.min(), m.px.max())
yt, yl = pow2_ticks(m.py.min(), m.py.max())
xs = np.geomspace(m.px.min(), m.px.max(), 40)
fig2.add_scatter(x=xs, y=xs ** slope, mode="lines", name=f"기울기 {slope:.2f}", hoverinfo="skip",
                 line=dict(color=viz.INK, width=2))
for grp, color in GROUPS:
    s = m[m.group == grp]
    fig2.add_scatter(x=s.px, y=s.py, customdata=s.index, mode="markers", name=f"{grp} ({len(s)})",
                     hovertemplate="%{hovertext}<extra></extra>",
                     hovertext=[f"<b>{r.country}</b> · {r.region_ko}<br>총기 보유율: 예상의 {r.px:.2f}배"
                                f"<br>총기 살인율: 예상의 {r.py:.2f}배" for r in s.itertuples()],
                     marker=dict(size=10, color=color, opacity=0.9, line=dict(color="white", width=1)))
fig2.add_scatter(x=[], y=[], mode="markers+text", name="선택한 국가", showlegend=False, hoverinfo="skip",
                 textposition="top center", textfont=dict(size=13, color=viz.INK),
                 marker=dict(size=18, color="rgba(0,0,0,0)", line=dict(color=viz.INK, width=2)))
fig2.update_layout(base_layout(
    xaxis=dict(type="log", tickvals=xt, ticktext=xl, title=dict(text="총기 보유율: 같은 소득·지역에서 예상되는 값의 몇 배인가")),
    yaxis=dict(type="log", tickvals=yt, ticktext=yl, title=dict(text="총기 살인율: 예상되는 값의 몇 배인가")),
    shapes=[dict(type="line", xref="x", yref="paper", x0=1, x1=1, y0=0, y1=1, line=dict(color=viz.AXIS, width=1)),
            dict(type="line", xref="paper", yref="y", x0=0, x1=1, y0=1, y1=1, line=dict(color=viz.AXIS, width=1))]))

# ------------------------------------------------------------------ fig 3: robustness
rob = pd.read_csv(REPORTS / "model_robustness.csv")
main_coef = rob.loc[rob.구분 == "기준", "coef"].item()
labels = [f"{r.구분} · {r.모형} ({int(r.n)})" for r in rob.itertuples()]
fig3 = go.Figure()
for sig, name in [(True, "95% 구간이 0보다 위"), (False, "95% 구간이 0을 포함")]:
    s = rob[rob.유의 == sig]
    fig3.add_scatter(
        x=s.coef, y=[labels[i] for i in s.index], mode="markers", name=name,
        error_x=dict(type="data", symmetric=False, array=s.hi - s.coef, arrayminus=s.coef - s.lo,
                     color="#c2c2c2", thickness=2.5, width=0),
        marker=dict(size=11, color=viz.SERIES[0] if sig else "white", line=dict(color=viz.SERIES[0], width=2)),
        hovertemplate=[f"<b>{r.모형}</b><br>계수 {r.coef:.2f} (95% 구간 {r.lo:.2f}–{r.hi:.2f})<br>"
                       f"p = {r.p:.3f} · {int(r.n)}개국<extra></extra>" for r in s.itertuples()])
fig3.update_layout(base_layout(
    height=640, margin=dict(l=20, r=20, t=20, b=60),
    xaxis=dict(title=dict(text="총기 보유율의 탄력성 · 막대 = 95% 신뢰구간 · 점선 = 주 모형")),
    yaxis=dict(categoryorder="array", categoryarray=labels[::-1], showgrid=False, automargin=True),
    shapes=[dict(type="line", xref="x", yref="paper", x0=0, x1=0, y0=0, y1=1, line=dict(color=viz.AXIS, width=1)),
            dict(type="line", xref="x", yref="paper", x0=main_coef, x1=main_coef, y0=0, y1=1,
                 line=dict(color=viz.INK_2, width=1, dash="dash"))]))

# ------------------------------------------------------------------ fig 4: Western Europe 700 years
lr = pd.read_csv(PROCESSED / "long_run_clean.csv")
lr["log_rate"] = np.log(lr.homicide_rate)
KO = {"Belgium": "벨기에", "Corsica and Sardinia": "코르시카·사르데냐", "England and Wales": "잉글랜드·웨일스",
      "France": "프랑스", "Germany": "독일", "Ireland": "아일랜드", "Italy": "이탈리아", "Netherlands": "네덜란드",
      "Spain": "스페인", "Sweden": "스웨덴", "Sweden and Finland": "스웨덴·핀란드", "Switzerland": "스위스"}
lr["name"] = lr.country.map(KO)
hist, annual = lr[lr.series_type == "historical_estimate"], lr[lr.series_type == "annual"]
pre = hist[hist.year <= 1937]
fe = smf.ols("log_rate ~ C(year) + C(country)", pre).fit()   # 05_long_run_europe 2절과 같은 경로
years = sorted(pre.year.unique())
period_eff = np.array([fe.params.get(f"C(year)[T.{y}]", 0.0) for y in years])
country_eff = np.median([fe.params.get(f"C(country)[T.{c}]", 0.0) for c in sorted(pre.country.unique())])
path = np.exp(fe.params["Intercept"] + period_eff + country_eff)
bal = annual[annual.year.between(1954, 2022)]
n_years = bal.groupby("country").year.nunique()
bal = bal[bal.country.isin(n_years[n_years == n_years.max()].index)]
modern = bal.groupby("year").homicide_rate.median()

has_h = country.dropna(subset=["homicide_rate_avg"])
refs = [(has_h[has_h.region_ko == "중남미·카리브"].homicide_rate_avg.median(), "오늘의 중남미·카리브 중앙값"),
        (has_h.loc[has_h.iso3 == "USA", "homicide_rate_avg"].item(), "오늘의 미국"),
        (has_h.homicide_rate_avg.median(), "오늘의 세계 중앙값")]

fig4 = go.Figure()
for c, d in annual.groupby("country"):
    fig4.add_scatter(x=d.year, y=d.homicide_rate, mode="lines", line=dict(color="#d0d0d0", width=1),
                     name="국가별 연간 통계", legendgroup="annual", showlegend=c == "France",
                     hovertemplate=f"<b>{KO[c]}</b> %{{x}}년<br>살인율 %{{y:.2f}}<extra></extra>")
fig4.add_scatter(x=hist.year, y=hist.homicide_rate, mode="markers", name="국가·지역별 역사적 추정치",
                 marker=dict(size=7, color="#b5b5b5", line=dict(color="white", width=0.5)),
                 hovertemplate=[f"<b>{r.name}</b> {r.year}년 전후<br>살인율 {r.homicide_rate:.1f} (역사적 추정치)"
                                "<extra></extra>" for r in hist.itertuples()])
fig4.add_scatter(x=years, y=path, mode="lines+markers", name="추정 중앙값 (국가 구성 고정, 1250–1937)",
                 line=dict(color=viz.SERIES[0], width=3), marker=dict(size=8, line=dict(color="white", width=1)),
                 hovertemplate="%{x}년 전후<br>추정 중앙값 %{y:.1f}<extra></extra>")
fig4.add_scatter(x=modern.index, y=modern.values, mode="lines", name=f"연간 중앙값 (같은 {bal.country.nunique()}개국)",
                 line=dict(color=viz.SERIES[0], width=3), hovertemplate="%{x}년<br>중앙값 %{y:.2f}<extra></extra>")
fig4.update_layout(base_layout(
    height=560,
    xaxis=dict(range=[1220, 2030], title=dict(text="연도")),
    yaxis=dict(type="log", range=[np.log10(0.05), np.log10(120)], tickvals=[0.1, 0.3, 1, 3, 10, 30, 100],
               title=dict(text="살인율 (10만 명당) · 로그 축")),
    shapes=[dict(type="line", xref="paper", yref="y", x0=0, x1=1, y0=v, y1=v,
                 line=dict(color=viz.INK_2, width=1, dash="dash")) for v, _ in refs],
    annotations=[dict(xref="paper", yref="y", x=1, y=np.log10(v), text=f"{lab} {v:.1f}", showarrow=False,
                      xanchor="right", yanchor="bottom", font=dict(size=12, color=viz.INK)) for v, lab in refs]))

# ------------------------------------------------------------------ page
data = {"countries": countries, "rho": rho, "xv": XV, "yv": YV, "shift": SHIFT}
figs = {k: json.loads(f.to_json()) for k, f in {"fig1": fig1, "fig2": fig2, "fig3": fig3, "fig4": fig4}.items()}
options = "\n".join(f'<option value="{iso}">{c["name"]}</option>'
                    for iso, c in sorted(countries.items(), key=lambda kv: kv[1]["name"]))

TEMPLATE = (Path(__file__).parent / "dashboard_template.html").read_text(encoding="utf-8")
html = (TEMPLATE
        .replace("__PLOTLY_SRC__", f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js")
        .replace("__OPTIONS__", options)
        .replace("__SLOPE__", f"{slope:.2f}")
        .replace("__SLOPE_X2__", f"{2 ** slope:.2f}")
        .replace("__REPO_URL__", REPO_URL)
        .replace("__DATA__", json.dumps(data, ensure_ascii=False))
        .replace("__FIGS__", json.dumps(figs, ensure_ascii=False)))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} KB)")
