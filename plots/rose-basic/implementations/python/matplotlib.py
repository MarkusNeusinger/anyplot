"""anyplot.ai
rose-basic: Basic Rose Chart
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — position 1 is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [85, 72, 95, 110, 145, 160, 180, 165, 130, 105, 90, 80],
    }
)

# Plot
values = df[RAINFALL].to_numpy()
months = df[MONTH].tolist()
n_categories = len(df)
angles = np.linspace(0, 2 * np.pi, n_categories, endpoint=False)

# Square canvas (2400x2400 px at 400 dpi) — a circular chart fills a square frame
# far better than 16:9, which leaves dead space on both sides.
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Orientation - set BEFORE plotting
ax.set_theta_zero_location("N")  # 12 o'clock start
ax.set_theta_direction(-1)  # Clockwise

# Bar width to fill the circle, leaving a small angular gap between wedges for
# separation — no edge stroke needed on top of that gap
width = 2 * np.pi / n_categories * 0.9

# One opaque brand-green fill, identical in both themes; a page-colored edge
# separates neighboring wedges.
ax.set_axisbelow(False)  # gridlines stay visible across the wedges
ax.bar(angles, values, width=width, bottom=0, color=BRAND, edgecolor=PAGE_BG, linewidth=1)

# Month labels around the circumference
ax.set_xticks(angles)
ax.set_xticklabels(months, fontsize=9, fontweight="bold", color=INK_SOFT)

# Radial gridlines and tick labels — position them in the angular gap between
# Jan and Feb (15°) instead of the default 0° so they never sit on top of a wedge.
ax.set_ylim(0, values.max() * 1.1)
ax.set_rlabel_position(15)
ax.tick_params(axis="y", labelsize=8, colors=INK_MUTED)
for label in ax.get_yticklabels():
    label.set_bbox({"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5})
ax.grid(True, alpha=0.35, linestyle="-", linewidth=1, color=INK)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(1.2)

# Title — scale fontsize down from the 12pt/67-char landscape baseline for this
# narrower (2400px) square canvas so a mandated title this length doesn't overflow.
title = "Monthly Rainfall (mm) · rose-basic · python · matplotlib · anyplot.ai"
square_char_budget = round(67 * 2400 / 3200)
title_fontsize = 12 if len(title) <= square_char_budget else max(8, round(12 * square_char_budget / len(title)))
ax.set_title(title, fontsize=title_fontsize, fontweight="bold", color=INK, pad=20)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
