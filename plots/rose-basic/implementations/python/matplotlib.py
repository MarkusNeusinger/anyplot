""" anyplot.ai
rose-basic: Basic Rose Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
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

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [85, 72, 95, 110, 145, 160, 180, 165, 130, 105, 90, 80],
    }
)

# Plot: reads only df and the constants above
categories = df[MONTH].tolist()
values = df[RAINFALL].to_numpy(dtype=float)

# Equal-angle segments, one per category
n_categories = len(categories)
angles = np.linspace(0, 2 * np.pi, n_categories, endpoint=False)

# Square canvas (2400x2400 px at 400 dpi) — a circular chart fills a square frame
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Orientation - set BEFORE plotting
ax.set_theta_zero_location("N")  # 12 o'clock start
ax.set_theta_direction(-1)  # Clockwise

# Bar width fills the circle, leaving a small angular gap between wedges
width = 2 * np.pi / n_categories * 0.9

# Per-wedge alpha scaled by value: single color with varying saturation
alpha_min, alpha_max = 0.55, 0.95
span = np.nanmax(values) - np.nanmin(values)
alphas = alpha_min + (values - np.nanmin(values)) / (span if span else 1.0) * (alpha_max - alpha_min)
bars = ax.bar(angles, np.nan_to_num(values), width=width, bottom=0, color=BRAND)
for bar, a in zip(bars, alphas, strict=True):
    bar.set_alpha(float(np.nan_to_num(a, nan=alpha_min)))

# Category labels around the circumference
ax.set_xticks(angles)
ax.set_xticklabels(categories, fontsize=9, fontweight="bold", color=INK_SOFT)

# Radial gridlines and tick labels, in the angular gap between the first two wedges (15°).
# A page-colored box keeps each label clear of any wedge edge it meets.
ax.set_ylim(0, np.nanmax(values) * 1.15)
ax.set_rlabel_position(15)
ax.tick_params(axis="y", labelsize=8, colors=INK_MUTED)
for label in ax.get_yticklabels():
    label.set_bbox({"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5, "alpha": 0.9})
ax.grid(True, alpha=0.2, linestyle="--", linewidth=1, color=INK)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(1.2)

# Title — fontsize scaled down from the 12pt/67-char landscape baseline for the 2400px square canvas
title = "Monthly Rainfall (mm) · rose-basic · python · matplotlib · anyplot.ai"
square_char_budget = round(67 * 2400 / 3200)
title_fontsize = 12 if len(title) <= square_char_budget else max(8, round(12 * square_char_budget / len(title)))
ax.set_title(title, fontsize=title_fontsize, fontweight="bold", color=INK, pad=20)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
