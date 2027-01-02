""" anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Spectral type colors — astrophysical convention (semantic exception from Imprint categorical order)
# A-type (#c8ddf0, blue-white) is now clearly distinct from B-type (#4488cc, blue)
spectral_colors = {
    "O": "#2244aa",  # blue-violet (hottest)
    "B": "#4488cc",  # blue
    "A": "#c8ddf0",  # blue-white (distinctly lighter than B)
    "F": "#e8e8b0",  # yellow-white
    "G": "#ffcc00",  # yellow
    "K": "#ee7711",  # orange
    "M": "#cc2200",  # red (coolest)
}

# Constants
SPECTRAL_ORDER = ["O", "B", "A", "F", "G", "K", "M"]  # hot to cool
SUN_TEMPERATURE = 5778  # K
SUN_LUMINOSITY = 1.0  # L/L☉
temp_ranges = {
    "O": (30000, 40000),
    "B": (10000, 30000),
    "A": (7500, 10000),
    "F": (6000, 7500),
    "G": (5200, 6000),
    "K": (3700, 5200),
    "M": (2400, 3700),
}

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L/L$_\\odot$)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Main sequence stars (250): log L follows a piecewise line through the reference points, 0.2 dex scatter
ms_counts = {"O": 8, "B": 20, "A": 30, "F": 35, "G": 45, "K": 55, "M": 57}
ms_log_t = np.log10([2400, 3000, SUN_TEMPERATURE, 10000, 35000, 40000])
ms_log_l = [-3.1, -2.52, 0.0, 1.6, 5.0, 5.2]
all_temps, all_lums, all_types, all_regions = [], [], [], []

for sp, (t_lo, t_hi) in temp_ranges.items():
    n = ms_counts[sp]
    temps = np.random.uniform(t_lo, t_hi, n)
    log_lums = np.interp(np.log10(temps), ms_log_t, ms_log_l) + np.random.normal(0, 0.2, n)
    all_temps.extend(temps)
    all_lums.extend(10**log_lums)
    all_types.extend([sp] * n)
    all_regions.extend(["Main Sequence"] * n)

# Red giants (50)
rg_temps = np.random.uniform(3000, 5200, 50)
rg_lums = 10 ** np.random.uniform(1.0, 3.0, 50)
all_temps.extend(rg_temps)
all_lums.extend(rg_lums)
all_types.extend(np.where(rg_temps >= 3700, "K", "M").tolist())
all_regions.extend(["Red Giants"] * 50)

# Supergiants (35): 100,000 to 800,000 solar luminosities
sg_temps = np.random.uniform(3500, 30000, 35)
sg_lums = 10 ** np.random.uniform(5.0, np.log10(800000), 35)
all_temps.extend(sg_temps)
all_lums.extend(sg_lums)
all_regions.extend(["Supergiants"] * 35)
all_types.extend(
    np.select(
        [sg_temps < 3700, sg_temps < 5200, sg_temps < 6000, sg_temps < 7500, sg_temps < 10000, sg_temps < 30000],
        ["M", "K", "G", "F", "A", "B"],
        default="O",
    ).tolist()
)

# White dwarfs (30): a narrow band from 0.02 L☉ at 20,000 K down to 0.0015 L☉ at 10,000 K
wd_temps = np.random.uniform(10000, 20000, 30)
wd_log_l = np.interp(np.log10(wd_temps), np.log10([10000, 20000]), np.log10([0.0015, 0.02]))
wd_lums = 10 ** (wd_log_l + np.random.normal(0, 0.08, 30))
all_temps.extend(wd_temps)
all_lums.extend(wd_lums)
all_types.extend(np.where(wd_temps < 10000, "A", "B").tolist())
all_regions.extend(["White Dwarfs"] * 30)

df = pd.DataFrame(
    {
        STAR_NAME: [f"Star {i + 1}" for i in range(len(all_temps))],
        TEMPERATURE: all_temps,
        LUMINOSITY: all_lums,
        SPECTRAL_TYPE: all_types,
        REGION: all_regions,
    }
)

# Plot — figsize=(8, 4.5) dpi=400 → exactly 3200×1800 px (no bbox_inches='tight')
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for sp in SPECTRAL_ORDER:
    rows = df[df[SPECTRAL_TYPE] == sp]
    if len(rows):
        ax.scatter(
            rows[TEMPERATURE],
            rows[LUMINOSITY],
            facecolors=to_rgba(spectral_colors[sp], 0.75),
            label=sp,
            s=80,
            edgecolors=INK,
            linewidth=0.5,
            zorder=3,
        )

# Sun reference point — star marker with shadow glow
ax.scatter(
    SUN_TEMPERATURE,
    SUN_LUMINOSITY,
    c="#ffcc00",
    s=350,
    edgecolors=INK,
    linewidth=1.5,
    zorder=5,
    marker="*",
    path_effects=[pe.withSimplePatchShadow(offset=(1, -1), shadow_rgbFace="#ccaa00", alpha=0.4)],
)
ax.annotate(
    "Sun",
    (SUN_TEMPERATURE, SUN_LUMINOSITY),
    textcoords="offset points",
    xytext=(-14, -16),
    ha="right",
    fontsize=8,
    fontweight="bold",
    color=INK,
    fontfamily="serif",
    path_effects=[pe.withStroke(linewidth=2, foreground=PAGE_BG)],
)

# Region labels with elevated background boxes
region_style = {"fontsize": 8, "fontstyle": "italic", "color": INK_SOFT, "fontfamily": "serif", "ha": "center"}
text_effect = [pe.withStroke(linewidth=3, foreground=PAGE_BG)]

# One label per region, placed in free space beside its own stars: x at a quantile of the region's temperatures
# (from the hot side), y at the median luminosity of the stars near that x, shifted by a number of decades
region_placement = {
    "Main Sequence": (0.9, -1.3),
    "Red Giants": (0.5, 1.6),
    "Supergiants": (0.3, -1.5),
    "White Dwarfs": (0.5, 1.5),
}
for name in df[REGION].dropna().unique():
    x_quantile, dy = region_placement.get(name, (0.5, 1.0))
    stars = np.log10(df.loc[df[REGION] == name, [TEMPERATURE, LUMINOSITY]].dropna().to_numpy())
    log_x = np.quantile(stars[:, 0], x_quantile)
    nearest = stars[np.argsort(np.abs(stars[:, 0] - log_x))[:5]]
    log_y = np.median(nearest[:, 1]) + dy
    ax.annotate(
        name,
        xy=(10**log_x, 10**log_y),
        bbox={"boxstyle": "round,pad=0.3", "fc": ELEVATED_BG, "ec": "none", "alpha": 0.85},
        path_effects=text_effect,
        **region_style,
    )

# Style
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(df[TEMPERATURE].max() * 1.1, df[TEMPERATURE].min() * 0.85)
ax.set_ylim(df[LUMINOSITY].min() / 3, df[LUMINOSITY].max() * 3)

# Label decade starts plus the 2, 3 and 5 ticks in plain numbers; the other minor ticks stay unlabeled
x_formatter = mticker.FuncFormatter(lambda x, _: f"{int(x):,}" if f"{x:.0e}"[0] in "1235" else "")
ax.xaxis.set_major_formatter(x_formatter)
ax.xaxis.set_minor_formatter(x_formatter)

title = "scatter-hr-diagram · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK, fontfamily="serif")
ax.set_ylabel(LUMINOSITY, fontsize=10, color=INK, fontfamily="serif")
ax.set_title(
    title,
    fontsize=title_fontsize,
    fontweight="medium",
    color=INK,
    fontfamily="serif",
    pad=12,
    path_effects=[pe.withStroke(linewidth=2, foreground=PAGE_BG)],
)
ax.tick_params(axis="both", which="both", labelsize=8, colors=INK_SOFT)

legend = ax.legend(
    title=SPECTRAL_TYPE,
    fontsize=8,
    title_fontsize=8,
    loc="lower left",
    framealpha=0.9,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    borderpad=0.8,
)
legend.get_title().set_fontfamily("serif")
legend.get_title().set_color(INK)
plt.setp(legend.get_texts(), color=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_linewidth(0.8)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_linewidth(0.8)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, which="both", color=INK)

# Secondary x-axis for spectral classes
ax2 = ax.twiny()
spectral_positions = [sum(temp_ranges[sp]) / 2 for sp in SPECTRAL_ORDER]
ax2.set_xscale("log")
ax2.set_xlim(ax.get_xlim())
ax2.set_xticks(spectral_positions)
ax2.xaxis.set_minor_formatter(mticker.NullFormatter())
ax2.set_xticklabels(SPECTRAL_ORDER, fontsize=8, fontfamily="serif", color=INK_SOFT)
ax2.set_xlabel("Spectral Class", fontsize=10, labelpad=8, fontfamily="serif", color=INK)
ax2.tick_params(axis="x", length=0, colors=INK_SOFT)
for spine in ax2.spines.values():
    spine.set_visible(False)

fig.subplots_adjust(left=0.10, right=0.97, top=0.79, bottom=0.13)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
