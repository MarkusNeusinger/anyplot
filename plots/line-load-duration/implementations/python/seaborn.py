"""anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical positions 1→3 for three load regions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Seaborn theme with full theme-adaptive RC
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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
BASE, INTERMEDIATE, PEAK = "Base load", "Intermediate load", "Peak load"
REGION_COLORS = {BASE: IMPRINT_PALETTE[0], INTERMEDIATE: IMPRINT_PALETTE[1], PEAK: IMPRINT_PALETTE[2]}
TIER_SHARES = {"base": 0.4, "intermediate": 0.675, "peak": 0.875}  # generation tiers as a share of the peak load
TIER_STEP = 50  # MW, tiers are rounded to this step

# Columns: set these to your table's column names
HOUR = "Hours of Year (ranked)"  # role: hour
LOAD = "Power Demand (MW)"  # role: load_mw
REGION = "Load region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
np.random.seed(42)
hours_in_year = 8760
base_load = 400
peak_load_max = 1200
t = np.linspace(0, 1, hours_in_year)
load_profile = base_load + (peak_load_max - base_load) * (
    0.5 * np.sin(2 * np.pi * t) ** 2
    + 0.25 * np.sin(2 * np.pi * t * 365 / 7) ** 2
    + 0.15 * np.random.normal(0, 1, hours_in_year)
    + 0.1 * np.sin(2 * np.pi * t * 365) ** 2
)
load_profile = np.clip(load_profile, base_load * 0.9, peak_load_max * 1.05)
df = pd.DataFrame({HOUR: np.arange(hours_in_year), LOAD: np.sort(load_profile)[::-1]})

# Plot: reads only df and the constants above
hours = df[HOUR].to_numpy()
load_sorted = df[LOAD].to_numpy()
n_hours = len(df)
peak_cap, intermediate_cap, base_cap = (
    round(np.nanmax(load_sorted) * TIER_SHARES[k] / TIER_STEP) * TIER_STEP for k in ("peak", "intermediate", "base")
)
total_energy_gwh = np.trapezoid(load_sorted, hours) / 1000
df[REGION] = np.where(load_sorted > intermediate_cap, PEAK, np.where(load_sorted > base_cap, INTERMEDIATE, BASE))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Filled regions under the load duration curve
ax.fill_between(
    hours, load_sorted, intermediate_cap, where=(load_sorted > intermediate_cap), color=REGION_COLORS[PEAK], alpha=0.25
)
ax.fill_between(
    hours,
    np.minimum(load_sorted, intermediate_cap),
    base_cap,
    where=(load_sorted > base_cap),
    color=REGION_COLORS[INTERMEDIATE],
    alpha=0.25,
)
ax.fill_between(hours, np.minimum(load_sorted, base_cap), 0, color=REGION_COLORS[BASE], alpha=0.25)

# Load duration curve — seaborn hue mapping colors each segment by load region
# hue_order starts with Base load so the legend's first entry is #009E73 (Imprint brand green)
sns.lineplot(
    data=df,
    x=HOUR,
    y=LOAD,
    hue=REGION,
    hue_order=[BASE, INTERMEDIATE, PEAK],
    palette=REGION_COLORS,
    linewidth=2.5,
    legend=True,
    ax=ax,
)
# Thin silhouette overlay to unify hue-segment transitions
sns.lineplot(data=df, x=HOUR, y=LOAD, color=INK, linewidth=0.8, alpha=0.3, legend=False, ax=ax)

# Style the seaborn auto-legend via move_legend (removes default "region" title)
sns.move_legend(ax, "upper right", fontsize=8, framealpha=0.92, title="")
ax.get_legend().get_title().set_visible(False)

# Capacity tier horizontal markers — labels at x=70% to separate from zone text labels
cap_x = n_hours * 0.70
for capacity, label, color in [
    (peak_cap, f"Peak cap. ({peak_cap:,} MW)", REGION_COLORS[PEAK]),
    (intermediate_cap, f"Interm. cap. ({intermediate_cap:,} MW)", REGION_COLORS[INTERMEDIATE]),
    (base_cap, f"Base cap. ({base_cap:,} MW)", REGION_COLORS[BASE]),
]:
    ax.axhline(y=capacity, color=color, linestyle="--", linewidth=1.2, alpha=0.7)
    ax.text(cap_x, capacity - 18, label, fontsize=8, color=color, fontweight="semibold", va="top")

# Zone labels — centered within each load region
peak_hours = int(np.sum(load_sorted > intermediate_cap))
base_hours = int(np.sum(load_sorted > base_cap))

ax.text(
    peak_hours * 0.35,
    (float(load_sorted[:peak_hours].mean()) + intermediate_cap) / 2,
    "PEAK",
    fontsize=9,
    fontweight="bold",
    color=REGION_COLORS["Peak load"],
    ha="center",
    va="center",
    alpha=0.85,
)
ax.text(
    (peak_hours + base_hours) / 2,
    base_cap + (intermediate_cap - base_cap) * 0.25,
    "INTERMEDIATE",
    fontsize=9,
    fontweight="bold",
    color=REGION_COLORS["Intermediate load"],
    ha="center",
    va="center",
    alpha=0.85,
)
ax.text(
    (base_hours + n_hours) / 2,
    base_cap / 2,
    "BASE",
    fontsize=9,
    fontweight="bold",
    color=REGION_COLORS["Base load"],
    ha="center",
    va="center",
    alpha=0.85,
)

# Total energy annotation — top-center of plot with Imprint-compliant callout box
ax.text(
    n_hours * 0.28,
    np.nanmax(load_sorted) * 0.97,
    f"Total Energy: {total_energy_gwh:,.0f} GWh/year",
    fontsize=8,
    fontweight="semibold",
    color=INK,
    bbox={
        "boxstyle": "round,pad=0.4",
        "facecolor": ELEVATED_BG,
        "edgecolor": INK_SOFT,
        "alpha": 0.95,
        "linewidth": 0.8,
    },
)

# Style
sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_xlim(0, n_hours)
ax.set_ylim(0, np.nanmax(load_sorted) * 1.08)
ax.set_title("line-load-duration · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(HOUR, fontsize=10, color=INK)
ax.set_ylabel(LOAD, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Save — no bbox_inches so figsize × dpi lands exactly at 3200 × 1800 px
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
