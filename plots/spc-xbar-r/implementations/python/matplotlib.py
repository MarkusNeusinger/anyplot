""" anyplot.ai
spc-xbar-r: Statistical Process Control Chart (X-bar/R)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic roles for SPC chart elements
BRAND = "#009E73"  # position 1: main data line (first series)
OOC_COLOR = "#AE3030"  # matte red: out-of-control points (semantic bad/error)
AMBER = "#DDCC77"  # semantic amber: warning limits

# Constants
SUBGROUP_SIZE = 5  # control chart constants below are tabulated for n=5
A2 = 0.577
D3 = 0.0
D4 = 2.114

# Columns: set these to your table's column names
SAMPLE = "Sample Number"  # role: sample_id
MEAN = "Sample Mean, X̄ (mm)"  # role: sample_mean
RANGE = "Sample Range, R (mm)"  # role: sample_range
UCL = "X-bar UCL (mm)"  # role: ucl
LCL = "X-bar LCL (mm)"  # role: lcl
CENTER = "X-bar center line (mm)"  # role: center_line
R_UCL = "R UCL (mm)"  # role: extra
R_LCL = "R LCL (mm)"  # role: extra
R_CENTER = "R center line (mm)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
# CNC shaft diameter measurements (subgroups of n=5), mostly in control with injected shifts
np.random.seed(42)
measurements = np.random.normal(25.0, 0.05, (30, SUBGROUP_SIZE))
measurements[7] += 0.15
measurements[18] -= 0.18
measurements[24] += 0.20
means = measurements.mean(axis=1)
ranges = measurements.max(axis=1) - measurements.min(axis=1)
df = pd.DataFrame(
    {
        SAMPLE: np.arange(1, len(measurements) + 1),
        MEAN: means,
        RANGE: ranges,
        UCL: means.mean() + A2 * ranges.mean(),
        LCL: means.mean() - A2 * ranges.mean(),
        CENTER: means.mean(),
        R_UCL: D4 * ranges.mean(),
        R_LCL: D3 * ranges.mean(),
        R_CENTER: ranges.mean(),
    }
)

# Plot: limits derived from df and the control chart constants
sample_ids = df[SAMPLE].to_numpy()
sample_means = df[MEAN].to_numpy()
sample_ranges = df[RANGE].to_numpy()
x_last = sample_ids.max()

# X-bar chart limits (the 1-sigma and 2-sigma zones are thirds of the distance to the control limits)
xbar_bar = df[CENTER].iloc[0]
xbar_ucl = df[UCL].iloc[0]
xbar_lcl = df[LCL].iloc[0]
xbar_upper_warn = xbar_bar + (2 / 3) * (xbar_ucl - xbar_bar)
xbar_lower_warn = xbar_bar - (2 / 3) * (xbar_bar - xbar_lcl)
xbar_1sigma_upper = xbar_bar + (1 / 3) * (xbar_ucl - xbar_bar)
xbar_1sigma_lower = xbar_bar - (1 / 3) * (xbar_bar - xbar_lcl)

# R chart limits
r_bar = df[R_CENTER].iloc[0]
r_ucl = df[R_UCL].iloc[0]
r_lcl = df[R_LCL].iloc[0]
r_upper_warn = r_bar + (2 / 3) * (r_ucl - r_bar)
r_lower_warn = r_bar - (2 / 3) * (r_bar - r_lcl)
r_1sigma_upper = r_bar + (1 / 3) * (r_ucl - r_bar)
r_1sigma_lower = r_bar - (1 / 3) * (r_bar - r_lcl)

# Identify out-of-control points
xbar_ooc = (sample_means > xbar_ucl) | (sample_means < xbar_lcl)
r_ooc = (sample_ranges > r_ucl) | (sample_ranges < r_lcl)

# Figure — landscape 3200×1800 px (figsize × dpi, no bbox_inches='tight')
fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(8, 4.5), dpi=400, sharex=True, facecolor=PAGE_BG, gridspec_kw={"height_ratios": [3, 2]}
)

# X-bar chart — zone shading (inlined, no helper function)
ax1.axhspan(xbar_1sigma_lower, xbar_1sigma_upper, color=BRAND, alpha=0.07, zorder=0)
ax1.axhspan(xbar_1sigma_upper, xbar_upper_warn, color=AMBER, alpha=0.06, zorder=0)
ax1.axhspan(xbar_lower_warn, xbar_1sigma_lower, color=AMBER, alpha=0.06, zorder=0)
ax1.axhspan(xbar_upper_warn, xbar_ucl, color=OOC_COLOR, alpha=0.05, zorder=0)
ax1.axhspan(xbar_lcl, xbar_lower_warn, color=OOC_COLOR, alpha=0.05, zorder=0)

ax1.plot(
    sample_ids,
    sample_means,
    color=BRAND,
    linewidth=2.0,
    marker="o",
    markersize=5,
    markerfacecolor=BRAND,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.8,
    zorder=3,
    label="Sample Mean",
)
ax1.scatter(
    sample_ids[xbar_ooc],
    sample_means[xbar_ooc],
    color=OOC_COLOR,
    marker="X",
    s=110,
    zorder=4,
    edgecolors=PAGE_BG,
    linewidth=1.0,
    label="Out-of-Control",
)

ax1.axhline(xbar_bar, color=INK_SOFT, linewidth=1.5, linestyle="-", zorder=2)
ax1.axhline(xbar_ucl, color=OOC_COLOR, linewidth=1.5, linestyle="--", zorder=2)
ax1.axhline(xbar_lcl, color=OOC_COLOR, linewidth=1.5, linestyle="--", zorder=2)
ax1.axhline(xbar_upper_warn, color=AMBER, linewidth=1.0, linestyle=":", alpha=0.9, zorder=2)
ax1.axhline(xbar_lower_warn, color=AMBER, linewidth=1.0, linestyle=":", alpha=0.9, zorder=2)

ax1.text(
    x_last + 0.6,
    xbar_ucl,
    "UCL",
    fontsize=8,
    color=OOC_COLOR,
    va="center",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    fontweight="bold",
)
ax1.text(
    x_last + 0.6,
    xbar_lcl,
    "LCL",
    fontsize=8,
    color=OOC_COLOR,
    va="center",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    fontweight="bold",
)
ax1.text(
    x_last + 0.6,
    xbar_bar,
    f"CL={xbar_bar:.3f}",
    fontsize=8,
    color=INK_SOFT,
    va="center",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
)

ax1.set_xlim(sample_ids.min() - 0.5, x_last + 3.5)
ax1.set_ylabel(MEAN, fontsize=10, color=INK)
ax1.set_title("spc-xbar-r · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=8)
ax1.set_facecolor(PAGE_BG)
ax1.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax1.spines[s].set_color(INK_SOFT)
ax1.yaxis.grid(True, alpha=0.12, linewidth=0.7, color=INK)
ax1.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))

leg1 = ax1.legend(fontsize=8, loc="upper left", facecolor=ELEVATED_BG, edgecolor=INK_SOFT)
if leg1:
    plt.setp(leg1.get_texts(), color=INK_SOFT)

# R chart — zone shading (inlined)
ax2.axhspan(max(r_1sigma_lower, 0), r_1sigma_upper, color=BRAND, alpha=0.07, zorder=0)
ax2.axhspan(r_1sigma_upper, r_upper_warn, color=AMBER, alpha=0.06, zorder=0)
ax2.axhspan(max(r_lower_warn, 0), max(r_1sigma_lower, 0), color=AMBER, alpha=0.06, zorder=0)
ax2.axhspan(r_upper_warn, r_ucl, color=OOC_COLOR, alpha=0.05, zorder=0)
ax2.axhspan(r_lcl, max(r_lower_warn, r_lcl), color=OOC_COLOR, alpha=0.05, zorder=0)

ax2.plot(
    sample_ids,
    sample_ranges,
    color=BRAND,
    linewidth=2.0,
    marker="s",
    markersize=4.5,
    markerfacecolor=BRAND,
    markeredgecolor=PAGE_BG,
    markeredgewidth=0.8,
    zorder=3,
    label="Sample Range",
)
if r_ooc.any():
    ax2.scatter(
        sample_ids[r_ooc],
        sample_ranges[r_ooc],
        color=OOC_COLOR,
        marker="X",
        s=100,
        zorder=4,
        edgecolors=PAGE_BG,
        linewidth=1.0,
        label="Out-of-Control",
    )

ax2.axhline(r_bar, color=INK_SOFT, linewidth=1.5, linestyle="-", zorder=2)
ax2.axhline(r_ucl, color=OOC_COLOR, linewidth=1.5, linestyle="--", zorder=2)
ax2.axhline(r_lcl, color=OOC_COLOR, linewidth=1.5, linestyle="--", zorder=2, clip_on=False)
ax2.set_ylim(bottom=r_lcl)
ax2.axhline(r_upper_warn, color=AMBER, linewidth=1.0, linestyle=":", alpha=0.9, zorder=2)
if r_lower_warn > 0:
    ax2.axhline(r_lower_warn, color=AMBER, linewidth=1.0, linestyle=":", alpha=0.9, zorder=2)

ax2.text(
    x_last + 0.6,
    r_ucl,
    "UCL",
    fontsize=8,
    color=OOC_COLOR,
    va="center",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    fontweight="bold",
)
ax2.text(
    x_last + 0.6,
    r_lcl,
    "LCL",
    fontsize=8,
    color=OOC_COLOR,
    va="center",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
    fontweight="bold",
)
ax2.text(
    x_last + 0.6,
    r_bar,
    f"CL={r_bar:.3f}",
    fontsize=8,
    color=INK_SOFT,
    va="center",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.5},
)

ax2.set_xlabel(SAMPLE, fontsize=10, color=INK)
ax2.set_ylabel(RANGE, fontsize=10, color=INK)
ax2.set_facecolor(PAGE_BG)
ax2.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax2.spines[s].set_color(INK_SOFT)
ax2.yaxis.grid(True, alpha=0.12, linewidth=0.7, color=INK)
ax2.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2f"))

leg2 = ax2.legend(fontsize=8, loc="upper left", facecolor=ELEVATED_BG, edgecolor=INK_SOFT)
if leg2:
    plt.setp(leg2.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.08, right=0.88, top=0.93, bottom=0.10, hspace=0.08)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
