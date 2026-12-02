""" anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: semantic colors (in-spec = brand green, out-of-spec = Imprint red)
SEMANTIC = {"In-spec": "#009E73", "Out-of-spec": "#AE3030"}

# Columns: set these to your table's column names
MACHINE = "Production Machine"  # role: x
WEIGHT = "Fill Weight (g)"  # role: y
ERROR = "Lower error (g)"  # role: error
ERROR_UP = "Upper error (g)"  # role: extra
STATUS = "Compliance"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("machines.csv")
# Fill weight across 6 machines: 1-3 well calibrated (symmetric errors), 4-6 drifting (asymmetric)
df = pd.DataFrame(
    {
        MACHINE: ["Machine 1", "Machine 2", "Machine 3", "Machine 4", "Machine 5", "Machine 6"],
        WEIGHT: [498.2, 499.8, 502.3, 507.5, 511.8, 518.4],
        ERROR: [1.5, 1.2, 2.1, 2.8, 3.2, 4.1],
        ERROR_UP: [1.5, 1.2, 2.1, 4.5, 6.8, 8.3],
        STATUS: ["In-spec"] * 3 + ["Out-of-spec"] * 3,
    }
)

# Plot
x = np.arange(len(df))
low = (df[WEIGHT] - df[ERROR]).min()
high = (df[WEIGHT] + df[ERROR_UP]).max()
pad = 0.08 * (high - low)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One errorbar call per group: one color per group, same cap width and line weight everywhere
for i, group in enumerate(df[STATUS].unique()):
    rows = df[df[STATUS] == group]
    color = SEMANTIC.get(group, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)])
    ax.errorbar(
        x[rows.index],
        rows[WEIGHT],
        yerr=[rows[ERROR], rows[ERROR_UP]],
        fmt="o",
        markersize=8,
        color=color,
        ecolor=color,
        elinewidth=2.5,
        capsize=7,
        capthick=2.5,
        markeredgecolor=PAGE_BG,
        markeredgewidth=0.8,
        label=group,
    )

# Style
title = "errorbar-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(MACHINE, fontsize=10, color=INK)
ax.set_ylabel(WEIGHT, fontsize=10, color=INK)
ax.set_xticks(x, df[MACHINE])
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK_SOFT)
ax.set_axisbelow(True)
ax.set_ylim(low - pad, high + pad)

leg = ax.legend(title=STATUS, fontsize=8, title_fontsize=8, loc="upper left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Save
fig.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
