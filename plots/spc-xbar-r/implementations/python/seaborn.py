""" anyplot.ai
spc-xbar-r: Statistical Process Control Chart (X-bar/R)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — Imprint palette + adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # primary data series
BLUE = IMPRINT_PALETTE[2]  # center line
OOC_COLOR = IMPRINT_PALETTE[4]  # Imprint semantic red — out-of-control / error
WARN_COLOR = "#DDCC77"  # Imprint semantic amber — warning / caution limits

# Seaborn theme with Imprint chrome tokens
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
        "grid.alpha": 0.12,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants — standard control chart constants for subgroup size 5
A2, D3, D4 = 0.577, 0.0, 2.114

# Columns: set these to your table's column names
SAMPLE_ID = "Sample Number"  # role: sample_id
SAMPLE_MEAN = "Sample Mean (mm)"  # role: sample_mean
SAMPLE_RANGE = "Sample Range (mm)"  # role: sample_range
CENTER_LINE = "Center line (mm)"  # role: center_line
UCL = "UCL (mm)"  # role: ucl
LCL = "LCL (mm)"  # role: lcl
UPPER_WARNING = "Upper warning (mm)"  # role: upper_warning
LOWER_WARNING = "Lower warning (mm)"  # role: lower_warning

# Data: replace this block with your own table, for example df = pd.read_csv("subgroups.csv")
# Injection molding measurements (target 3.200 mm), 30 subgroups of 5
np.random.seed(7)
n_samples, subgroup_size, target, process_std = 30, 5, 3.200, 0.008
measurements = np.random.normal(target, process_std, (n_samples, subgroup_size))

# OOC signals at samples 9/17/26 — down/up/down pattern
measurements[8] -= 0.030
measurements[16] += 0.027
measurements[25] -= 0.028

df = pd.DataFrame(
    {
        SAMPLE_ID: np.arange(1, n_samples + 1),
        SAMPLE_MEAN: measurements.mean(axis=1),
        SAMPLE_RANGE: measurements.max(axis=1) - measurements.min(axis=1),
    }
)

# Plot: reads only df and the constants above
# Control limits per chart from the standard constants (X-bar: A2 * R-bar, R: D3 / D4 * R-bar)
xbar_bar, r_bar = df[SAMPLE_MEAN].mean(), df[SAMPLE_RANGE].mean()
r_ucl, r_lcl = D4 * r_bar, D3 * r_bar
limits = pd.DataFrame(
    {
        CENTER_LINE: [xbar_bar, r_bar],
        UCL: [xbar_bar + A2 * r_bar, r_ucl],
        LCL: [xbar_bar - A2 * r_bar, r_lcl],
        UPPER_WARNING: [xbar_bar + (2 / 3) * A2 * r_bar, r_bar + (2 / 3) * (r_ucl - r_bar)],
        LOWER_WARNING: [xbar_bar - (2 / 3) * A2 * r_bar, max(0.0, r_bar - (2 / 3) * (r_bar - r_lcl))],
    },
    index=["X̄ Chart", "R Chart"],
)
panels = list(zip(limits.index, [SAMPLE_MEAN, SAMPLE_RANGE], strict=True))

CHART, VALUE, OOC = "Chart", "Value", "OOC"
long = pd.concat(
    [
        pd.DataFrame(
            {
                SAMPLE_ID: df[SAMPLE_ID],
                CHART: label,
                VALUE: df[value],
                OOC: (df[value] > limits.loc[label, UCL]) | (df[value] < limits.loc[label, LCL]),
            }
        )
        for label, value in panels
    ],
    ignore_index=True,
)

# FacetGrid — seaborn's multi-panel layout API (dual-panel, shared x-axis)
g = sns.FacetGrid(
    long, row=CHART, row_order=list(limits.index), height=2.25, aspect=8 / 2.25, sharex=True, sharey=False
)
g.figure.set_dpi(400)
g.figure.patch.set_facecolor(PAGE_BG)

# Map data lines via seaborn's map_dataframe
g.map_dataframe(
    sns.lineplot, x=SAMPLE_ID, y=VALUE, color=BRAND, linewidth=2.5, marker="o", markersize=5, zorder=3, errorbar=None
)


# Map OOC markers via sns.scatterplot for out-of-control detection
def plot_ooc(data, **kwargs):
    ax = plt.gca()
    ooc = data[data[OOC]]
    if not ooc.empty:
        sns.scatterplot(
            data=ooc,
            x=SAMPLE_ID,
            y=VALUE,
            ax=ax,
            color=OOC_COLOR,
            s=120,
            zorder=5,
            marker="D",
            edgecolor=PAGE_BG,
            linewidth=1.5,
            legend=False,
        )


g.map_dataframe(plot_ooc)

# Suppress default FacetGrid row labels (added manually as ax.text below)
g.set_titles(template="")

# Per-panel control limits, labels, and annotations
fill_alpha = 0.11 if THEME == "light" else 0.2
for ax, (label, value) in zip(g.axes[:, 0], panels, strict=True):
    cl, ucl, lcl, uw, lw = limits.loc[label, [CENTER_LINE, UCL, LCL, UPPER_WARNING, LOWER_WARNING]]
    ax.set_facecolor(PAGE_BG)
    ax.fill_between(df[SAMPLE_ID], lw, uw, alpha=fill_alpha, color=BRAND, zorder=1)
    ax.axhline(cl, color=BLUE, linewidth=2, label=f"CL = {cl:.4f}")
    ax.axhline(ucl, color=OOC_COLOR, linewidth=1.5, linestyle="--", label=f"UCL = {ucl:.4f}")
    ax.axhline(lcl, color=OOC_COLOR, linewidth=1.5, linestyle="--", label=f"LCL = {lcl:.4f}")
    ax.axhline(uw, color=WARN_COLOR, linewidth=1, linestyle=":", label=f"+2σ = {uw:.4f}")
    ax.axhline(lw, color=WARN_COLOR, linewidth=1, linestyle=":", label=f"−2σ = {lw:.4f}")
    ax.set_xlim(df[SAMPLE_ID].min() - 0.5, df[SAMPLE_ID].max() + 0.5)
    ax.margins(y=0.08)  # room for the out-of-control diamonds at the panel edge
    ax.set_ylabel(value, fontsize=10, color=INK)
    ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(1.01, 1), borderaxespad=0, framealpha=0.9)
    ax.tick_params(axis="both", labelsize=8)
    ax.text(
        0.01,
        0.95,
        label,
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        va="top",
        color=INK,
        bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 2},
        zorder=6,
    )
    ax.yaxis.grid(True, alpha=0.12, linewidth=0.8)

# Main title on top panel; x-axis label on bottom panel only
title = "spc-xbar-r · python · seaborn · anyplot.ai"
g.axes[0, 0].set_title(title, fontsize=12, fontweight="medium", pad=10, color=INK)
g.axes[1, 0].set_xlabel(SAMPLE_ID, fontsize=10, color=INK)
g.axes[0, 0].set_xlabel("")

# Spine cleanup and canvas finalization — 3200×1800 px (figsize=(8,4.5), dpi=400)
sns.despine(fig=g.figure, top=True, right=True)
g.figure.set_size_inches(8, 4.5)
plt.subplots_adjust(hspace=0.12, left=0.09, right=0.84, top=0.92, bottom=0.11)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
