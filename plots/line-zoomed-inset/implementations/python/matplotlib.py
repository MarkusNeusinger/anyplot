""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FormatStrFormatter, MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # muted anchor: frame, connectors, inset border

# Imprint palette: all eight positions, one per hub in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LINE_STYLES = ["-", "--", "-.", ":"]

# Constants
WINDOW_DAYS = 30  # the magnified window covers the last 30 days of the record
WINDOW_PAD = 0.15  # share of the window's value range added above and below the lines

# Columns: set these to your table's column names
DAY = "Days since new routing system went live"  # role: x
ON_TIME = "On-time deliveries, 14-day mean (%)"  # role: y
HUB = "Parcel hub"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("on_time.csv")
np.random.seed(42)
days = np.arange(0, 366)
hubs = {"North hub": (95.1, 26.0, 81.0), "Riverside hub": (94.8, 34.0, 79.5), "Airport hub": (95.3, 44.0, 78.0)}
frames = []
for name, (plateau, tau, start) in hubs.items():
    trend = plateau - (plateau - start) * np.exp(-days / tau)
    daily = trend + np.random.normal(0, 0.9, days.size)
    smooth = pd.Series(daily).rolling(14, min_periods=1).mean()
    frames.append(pd.DataFrame({DAY: days, ON_TIME: smooth.round(3), HUB: name}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
x_min, x_max = df[DAY].min(), df[DAY].max()
win_x = (x_max - WINDOW_DAYS, x_max)
inside = df[(df[DAY] >= win_x[0]) & (df[DAY] <= win_x[1])]
y_lo, y_hi = inside[ON_TIME].min(), inside[ON_TIME].max()
pad = (y_hi - y_lo) * WINDOW_PAD
win_y = (y_lo - pad, y_hi + pad)

# Extra room below the data so the inset sits in empty space under the plateau
data_lo, data_hi = df[ON_TIME].min(), df[ON_TIME].max()
span = data_hi - data_lo
main_ylim = (data_lo - 0.85 * span, data_hi + 0.12 * span)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
axins = ax.inset_axes([0.47, 0.07, 0.50, 0.50])
axins.set_facecolor(ELEVATED_BG)

for i, (hub, rows) in enumerate(df.groupby(HUB, sort=False)):
    style = {"color": IMPRINT_PALETTE[i], "linestyle": LINE_STYLES[i % len(LINE_STYLES)], "linewidth": 2.2}
    ax.plot(rows[DAY], rows[ON_TIME], label=hub, **style)
    axins.plot(rows[DAY], rows[ON_TIME], **style)

# Inset limits equal the frame; rows just outside the window are drawn and clipped at the border
axins.set_xlim(*win_x)
axins.set_ylim(*win_y)
axins.tick_params(labelsize=7, colors=INK_SOFT, length=0, pad=2)
axins.yaxis.set_major_locator(MaxNLocator(nbins=5))
axins.yaxis.set_major_formatter(FormatStrFormatter("%.1f"))
axins.xaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
axins.grid(True, alpha=0.12, linewidth=0.6, color=INK)
for spine in axins.spines.values():
    spine.set_color(INK_MUTED)
    spine.set_linewidth(1.0)

indicator = ax.indicate_inset_zoom(axins, edgecolor=INK_MUTED, linewidth=1.0, alpha=1.0)
for connector in indicator.connectors:
    connector.set_linewidth(0.9)
    connector.set_color(INK_MUTED)

# Main axes leave a margin past the window's right side so the frame stands clear of the edge
x_margin = 0.03 * (x_max - x_min)
ax.set_xlim(x_min, x_max + x_margin)
ax.set_ylim(*main_ylim)
ax.yaxis.set_major_locator(MaxNLocator(nbins=8))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}" if 0 <= v <= 100 else ""))

# Style
title = "line-zoomed-inset · python · matplotlib · anyplot.ai"
ax.set_title(
    title, fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12, fontweight="medium", color=INK
)
ax.set_xlabel(DAY, fontsize=10, color=INK)
ax.set_ylabel(ON_TIME, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

if df[HUB].nunique() > 1:
    leg = ax.legend(title=HUB, fontsize=8, title_fontsize=8, loc="lower left", frameon=True)
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    leg.get_title().set_color(INK)
    plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
