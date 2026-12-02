"""anyplot.ai
rug-basic: Basic Rug Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint palette: position 1 is the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
core_values = np.concatenate(
    [
        np.random.normal(25, 4, 50),  # tight cluster
        np.random.normal(55, 7, 35),  # wider cluster
        np.random.normal(75, 3, 15),  # small cluster at the high end
    ]
)
outliers = np.array([5.2, 7.8, 95.3, 98.6])  # extremes at both ends
df = pd.DataFrame({RESPONSE_TIME: np.concatenate([core_values, outliers])})

# Plot
values = df[RESPONSE_TIME].dropna().to_numpy()
pad = (values.max() - values.min()) * 0.04

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One small, equal-height tick per observation; alpha lets dense clusters read darker
ax.eventplot(
    values,
    orientation="horizontal",
    lineoffsets=0.03,
    linelengths=0.048,
    linewidths=2.0,
    colors=IMPRINT_PALETTE[0],
    alpha=0.5,
)

ax.set_xlim(values.min() - pad, values.max() + pad)
ax.set_ylim(0, 0.4)

# The rug is one-dimensional: hide the y axis
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

ax.set_xlabel(RESPONSE_TIME, fontsize=10, color=INK)
ax.set_title("rug-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=14)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
