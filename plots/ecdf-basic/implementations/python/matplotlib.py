""" anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order (single series uses the first)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (°C)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("sensors.csv")
# IoT sensor temperature readings (°C) — bimodal mix of offices and server rooms
np.random.seed(7)
office = np.random.normal(loc=22.0, scale=1.8, size=160)
servers = np.random.normal(loc=18.5, scale=0.9, size=90)
df = pd.DataFrame({TEMPERATURE: np.concatenate([office, servers])})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Native ECDF step function: rises 1/n at each observation, no binning or smoothing
ax.ecdf(df[TEMPERATURE].dropna(), color=IMPRINT_PALETTE[0], linewidth=2.5)

# Chrome
title = "Sensor Temperatures · ecdf-basic · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK)
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel("Cumulative Proportion", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_ylim(0, 1.02)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.grid(True, alpha=0.15, linewidth=0.8, color=INK)

fig.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
