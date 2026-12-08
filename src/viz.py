"""Shared chart style so every figure in the project reads as one system.

Colors follow a validated categorical order (fixed, never cycled) and a
recessive chrome: hairline grid, gray axes, text in ink colors only.
"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

# Categorical slots, in fixed order. Scatter/choropleth forms use at most the first 3.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]

INK = "#191919"          # primary text
INK_2 = "#666666"        # axis ticks, labels, subtitles
GRID = "#e7e7e7"         # hairline gridlines
AXIS = "#c2c2c2"         # baseline / axis
SURFACE = "#ffffff"
MUTED = "#c2c2c2"        # de-emphasised marks (e.g. "no data")

# Sequential blue ramp (light -> dark) for magnitude.
SEQ_BLUE = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


KOREAN_FONTS = ["Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans KR"]


def _korean_font() -> list[str]:
    """First installed Korean-capable font (Windows / macOS / Linux), then a default fallback."""
    installed = {f.name for f in font_manager.fontManager.ttflist}
    return [f for f in KOREAN_FONTS if f in installed][:1] + ["DejaVu Sans"]


def set_style() -> None:
    """Apply the project chart style (Korean-capable font included)."""
    plt.rcParams.update({
        "font.family": _korean_font(),
        "axes.unicode_minus": False,
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "figure.dpi": 110,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlecolor": INK,
        "axes.labelcolor": INK_2,
        "axes.labelsize": 10,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "lines.linewidth": 2,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "text.color": INK,
    })


def titles(ax, title: str, sub: str | None = None) -> None:
    """Left-aligned title (state the finding) with an optional secondary line under it."""
    ax.set_title(title, pad=24 if sub else 10)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, color=INK_2, fontsize=9.5, va="bottom")


def fig_titles(fig, title: str, sub: str | None = None) -> None:
    """Figure-level title for multi-panel charts (same look as `titles`)."""
    fig.text(0.01, 1.06 if sub else 1.01, title, fontsize=13, fontweight="bold", color=INK, ha="left", va="bottom")
    if sub:
        fig.text(0.01, 1.01, sub, fontsize=9.5, color=INK_2, ha="left", va="bottom")


def source_note(fig, text: str) -> None:
    """Small source / note line at the bottom-left of the figure."""
    fig.text(0.01, -0.02, text, color=INK_2, fontsize=8, ha="left", va="top")


def save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
