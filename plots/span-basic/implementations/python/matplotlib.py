"""anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series or span in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
VERTICAL = "vertical"  # direction value for a span along the x-axis; any other value spans the y-axis

# Columns: set these to your table's column names
START = "Span start"  # role: start
END = "Span end"  # role: end
DIRECTION = "Span direction"  # role: direction
LABEL = "Span label"  # role: extra
YEAR = "Year"  # role: extra
PRICE = "Price Index"  # role: extra

# Data: replace this block with your own spans, for example df = pd.read_csv("spans.csv"),
# df holds the line the spans mark (Year, Price Index) in its first rows, then one row per span
np.random.seed(42)
years = np.arange(2004, 2016, 0.1)
price = 100 + np.cumsum(np.random.randn(len(years)) * 1.5)
recession = (years >= 2008) & (years < 2010)
price[recession] -= np.linspace(0, 35, recession.sum())
price[years >= 2010] -= 35
spans = pd.DataFrame(
    {
        START: [2008, 70],
        END: [2010, 95],
        DIRECTION: [VERTICAL, "horizontal"],
        LABEL: ["2008–2010 Recession", "RISK ZONE"],
    }
)
df = pd.concat([pd.DataFrame({YEAR: years, PRICE: price - price.min() + 70}), spans], ignore_index=True)

# Plot: reads only df and the constants above
series = df.dropna(subset=[YEAR])
spans = df.dropna(subset=[START])

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.plot(series[YEAR], series[PRICE], linewidth=3, color=IMPRINT_PALETTE[0], label="Stock Price Index")

# Spans in the order of the table, one palette position each; text is anchored with blended
# transforms (data along the span, axes fraction across it) so it stays inside the span
for i, (_, row) in enumerate(spans.iterrows()):
    start, end, direction, label = row[START], row[END], row[DIRECTION], row[LABEL]
    color = IMPRINT_PALETTE[1 + i % (len(IMPRINT_PALETTE) - 1)]
    mid = (start + end) / 2
    if direction == VERTICAL:
        ax.axvspan(start, end, alpha=0.22, color=color, label="Recession Period")
        ax.axvline(start, color=color, alpha=0.6, linewidth=1.2)
        ax.axvline(end, color=color, alpha=0.6, linewidth=1.2)
        ax.text(
            mid,
            0.92,
            label,
            transform=ax.get_xaxis_transform(),
            rotation=90,
            ha="center",
            va="top",
            fontsize=8,
            style="italic",
            color=INK,
            alpha=0.85,
        )
    else:
        ax.axhspan(start, end, alpha=0.22, color=color, label="Risk Zone")
        ax.text(
            0.02,
            mid,
            label,
            transform=ax.get_yaxis_transform(),
            ha="left",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=INK,
            alpha=0.85,
        )

# Style
ax.set_xlabel(YEAR, fontsize=10, color=INK)
ax.set_ylabel(PRICE, fontsize=10, color=INK)
ax.set_title("span-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="bold", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)

leg = ax.legend(fontsize=8, loc="upper right")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_alpha(1.0)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
