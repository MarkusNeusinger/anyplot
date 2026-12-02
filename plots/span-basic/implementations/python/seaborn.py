"""anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MultipleLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
YEAR = "Year"  # role: extra
SALES = "Sales (thousands $)"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, one row per data point; span rows fill start, end,
# direction and label (the first direction listed is drawn vertically, any other horizontally)
np.random.seed(42)
years = 2005 + (np.arange(84) + 1) / 12  # monthly points, as fractional years
recession_start, recession_end = 2007 + 11 / 12, 2009 + 6 / 12
in_recession = (years >= recession_start) & (years <= recession_end)
base_trend = np.linspace(95, 155, 84)
recession_effect = np.zeros(84)
recession_effect[in_recession] = -32 * np.sin(np.linspace(0, np.pi, in_recession.sum()))
df = pd.DataFrame({YEAR: years, SALES: base_trend + recession_effect + np.random.randn(84) * 7})
df.loc[:1, START] = [recession_start, 120.0]
df.loc[:1, END] = [recession_end, 140.0]
df.loc[:1, DIRECTION] = ["vertical", "horizontal"]
df.loc[:1, LABEL] = ["Recession", "Target Zone"]

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Spans first, so the semi-transparent fills and dashed edges sit under the line.
# Matte red marks the "bad" period (the vertical span), blue a neutral threshold band.
spans = df.dropna(subset=[DIRECTION])
for _, span in spans.iterrows():
    is_vertical = span[DIRECTION] == spans[DIRECTION].iloc[0]
    color = IMPRINT_PALETTE[4] if is_vertical else IMPRINT_PALETTE[2]
    span_fill, span_edge = (ax.axvspan, ax.axvline) if is_vertical else (ax.axhspan, ax.axhline)
    span_fill(span[START], span[END], alpha=0.22, color=color, zorder=0)
    for edge in (span[START], span[END]):
        span_edge(edge, color=color, alpha=0.45, linewidth=1, linestyle="--")
    # Direct in-plot label instead of a legend; the free axis is placed in axes fractions
    middle = span[START] + (span[END] - span[START]) / 2
    if is_vertical:
        ax.text(middle, 0.95, span[LABEL], transform=ax.get_xaxis_transform(), rotation=90, va="top", ha="center")
    else:
        ax.text(0.024, middle, span[LABEL], transform=ax.get_yaxis_transform(), va="center", ha="left")
    ax.texts[-1].set(fontsize=8, fontweight="medium", color=color)

# Line — semi-transparent spans keep it visible underneath
sns.lineplot(data=df.dropna(subset=[YEAR]), x=YEAR, y=SALES, ax=ax, linewidth=2.5, color=BRAND)
ax.set_xlim(df[YEAR].min(), df[YEAR].max())

# Style
ax.set_title("span-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(YEAR, fontsize=10, color=INK)
ax.set_ylabel(SALES, fontsize=10, color=INK)
ax.xaxis.set_major_locator(MultipleLocator(1))
ax.xaxis.set_major_formatter("{x:.0f}")
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax, offset=6)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

fig.subplots_adjust(left=0.10, right=0.97, top=0.88, bottom=0.14)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
