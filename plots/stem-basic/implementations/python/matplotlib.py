"""anyplot.ai
stem-basic: Basic Stem Plot
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the single series of this basic variant
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SAMPLE = "Sample Index (n)"  # role: x
AMPLITUDE = "Amplitude (V)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
np.random.seed(42)
n_samples = np.arange(0, 30)
df = pd.DataFrame(
    {
        SAMPLE: n_samples,
        AMPLITUDE: np.exp(-n_samples / 10) * np.cos(n_samples * 0.8) + np.random.randn(len(n_samples)) * 0.05,
    }
)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

markerline, stemlines, _ = ax.stem(df[SAMPLE], df[AMPLITUDE], basefmt=" ")
ax.axhline(0, linewidth=1.5, color=INK_SOFT, zorder=1)
plt.setp(stemlines, linewidth=2, color=IMPRINT_PALETTE[0], zorder=2)
plt.setp(markerline, markersize=12, color=IMPRINT_PALETTE[0], markeredgecolor=PAGE_BG, markeredgewidth=2, zorder=3)

# Style
title = "stem-basic · python · matplotlib · anyplot.ai"
ax.set_xlabel(SAMPLE, fontsize=10, color=INK)
ax.set_ylabel(AMPLITUDE, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
