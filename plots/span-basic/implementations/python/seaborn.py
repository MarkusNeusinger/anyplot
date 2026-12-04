""" anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
SPAN_RECESSION = IMPRINT_PALETTE[4]  # matte red — semantic anchor for a "bad" economic period
SPAN_TARGET = IMPRINT_PALETTE[2]  # blue — neutral threshold band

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

# Constants
VERTICAL = "vertical"  # a span along the x-axis
HORIZONTAL = "horizontal"  # a span along the y-axis

# Columns: set these to your table's column names
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
LABEL = "Label"  # role: extra
MONTH = "Date"  # role: extra
SALES = "Sales (thousands $)"  # role: extra

# Data: replace this block with your own span table, for example df = pd.read_csv("spans.csv")
# Monthly sales revenue with the 2007-2009 recession and a target sales zone
np.random.seed(42)
months = pd.date_range(start="2005-01", periods=84, freq="ME")
spans = pd.DataFrame(
    {
        START: [mdates.date2num(pd.Timestamp("2007-12-01")), 120.0],
        END: [mdates.date2num(pd.Timestamp("2009-06-30")), 140.0],
        DIRECTION: [VERTICAL, HORIZONTAL],
        LABEL: ["Recession", "Target Zone"],
    }
)
in_recession = (mdates.date2num(months) >= spans.loc[0, START]) & (mdates.date2num(months) <= spans.loc[0, END])
base_trend = np.linspace(95, 155, 84)
recession_effect = np.zeros(84)
recession_effect[in_recession] = -32 * np.sin(np.linspace(0, np.pi, in_recession.sum()))
series = pd.DataFrame({MONTH: months, SALES: base_trend + recession_effect + np.random.randn(84) * 7})
df = pd.concat([series, spans], ignore_index=True)  # one table: sales rows, then one row per span

# Plot — see default-style-guide.md "Visual Sizing Defaults" for the canvas + sizing values
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# Split the one table back into the sales rows and the span rows; dates are re-typed because the mixed table is object-typed
spans = df.dropna(subset=[START, END]).reset_index(drop=True)
series = df.dropna(subset=[MONTH]).copy()
series[MONTH] = pd.to_datetime(series[MONTH])
series[SALES] = pd.to_numeric(series[SALES])
# The first direction in the table runs along the x-axis (bounds are date numbers); every other one along the y-axis
spans[START] = pd.to_numeric(spans[START])
spans[END] = pd.to_numeric(spans[END])
spans["_vertical"] = spans[DIRECTION] == spans[DIRECTION].iloc[0]

# Span colours by direction: matte red for the adverse period, blue for the neutral threshold band
for _, span in spans.iterrows():
    fill, edge = (ax.axvspan, ax.axvline) if span["_vertical"] else (ax.axhspan, ax.axhline)
    color = SPAN_RECESSION if span["_vertical"] else SPAN_TARGET
    fill(span[START], span[END], alpha=0.22, color=color, zorder=0)
    edge(span[START], color=color, alpha=0.5, linewidth=1, linestyle="--")
    edge(span[END], color=color, alpha=0.5, linewidth=1, linestyle="--")

# Line — semi-transparent spans keep it visible underneath
sns.lineplot(data=series, x=MONTH, y=SALES, ax=ax, linewidth=2.5, color=BRAND)

# Direct in-plot labels replace a legend; INK keeps them readable on the tinted fills in both themes
ax.set_xlim(series[MONTH].min(), series[MONTH].max())
y_min, y_max = ax.get_ylim()
for _, span in spans.iterrows():
    if span["_vertical"]:
        ax.text(
            span[START] + (span[END] - span[START]) / 2,
            y_max - 0.05 * (y_max - y_min),
            span[LABEL],
            rotation=90,
            va="top",
            ha="center",
            fontsize=8,
            fontweight="medium",
            color=INK,
        )
    else:
        ax.text(
            series[MONTH].min() + pd.DateOffset(months=2),
            (span[START] + span[END]) / 2,
            span[LABEL],
            va="center",
            ha="left",
            fontsize=8,
            fontweight="medium",
            color=INK,
        )

# Style
ax.set_title("span-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(SALES, fontsize=10, color=INK)
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax, offset=6)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

fig.subplots_adjust(left=0.10, right=0.97, top=0.88, bottom=0.14)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
