""" anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os
import sys


# Prevent script directory from shadowing stdlib (matplotlib.py sibling in same dir)
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import NullLocator, ScalarFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Spectral type colors: astrophysical convention mapped to the closest Imprint palette members.
# O-type (first categorical series) uses #4467A3 (Imprint blue) — O/B-type stars are blue-hot;
# using brand green #009E73 as first-series default would violate the strong spectral convention.
# Spectral types stay inside the Imprint categorical pool: lavender stands in for blue-white A, lime for F,
# ochre for yellow-orange G, plum for K, red for M.
SPECTRAL_COLORS = {
    "O": "#4467A3",  # Imprint blue — hottest stars; first-series #009E73 exception: spectral convention
    "B": "#2ABCCD",  # Imprint cyan — hot blue stars
    "A": "#C475FD",  # Imprint lavender — blue-white A-type
    "F": "#99B314",  # Imprint lime — warm-white F-type
    "G": "#DDCC77",  # amber — yellow G-type
    "K": "#BD8233",  # Imprint ochre — orange K-type
    "M": "#AE3030",  # Imprint matte red — cool red M-type, exact convention match
}

# Constants
SPECTRAL_ORDER = ["O", "B", "A", "F", "G", "K", "M"]  # hot to cool
SUN_TEMPERATURE = 5772  # K, the Sun's surface temperature
# Main sequence anchors (K, L☉), hot to cool; the band runs through them in log-log space
MAIN_SEQUENCE_ANCHORS = [(35000, 1e5), (10000, 40), (5772, 1), (3000, 0.003)]
MAIN_SEQUENCE_SCATTER = 0.2  # dex
# White dwarf band: (K, L☉) at its hot and cool ends
WHITE_DWARF_ANCHORS = [(20000, 0.02), (10000, 0.0015)]
WHITE_DWARF_SCATTER = 0.1  # dex
SUN_LUMINOSITY = 1  # L☉, by definition
# Lower temperature bound (K) of each spectral class, hot to cool; M takes everything below K
SPECTRAL_BOUNDS = [30000, 10000, 7500, 6000, 5200, 3700]
# Temperature (K) at which each class letter sits on the secondary axis
SPECTRAL_TICKS = {"O": 35000, "B": 17000, "A": 8500, "F": 6500, "G": 5500, "K": 4200, "M": 2800}
TEMPERATURE_TICKS = [40000, 20000, 10000, 5000, 3000, 2000]  # K, labelled on the bottom axis
MARKER_SHAPES = ["o", "D", "s", "v"]  # one per region, in the order the regions first appear

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

main_seq_temp = np.concatenate(
    [
        np.random.uniform(25000, 35000, 15),
        np.random.uniform(10000, 25000, 40),
        np.random.uniform(6000, 10000, 60),
        np.random.uniform(3500, 6000, 80),
        np.random.uniform(3000, 3500, 55),
    ]
)
# Luminosity follows the anchors in log-log space (np.interp needs ascending x), plus scatter in dex
anchor_log_t, anchor_log_l = np.log10(np.array(MAIN_SEQUENCE_ANCHORS)[::-1]).T
main_seq_lum = 10 ** (
    np.interp(np.log10(main_seq_temp), anchor_log_t, anchor_log_l)
    + np.random.normal(0, MAIN_SEQUENCE_SCATTER, len(main_seq_temp))
)

rg_temp = np.random.uniform(3000, 5500, 35)
rg_lum = 10 ** np.random.uniform(1.5, 3.5, 35)

sg_temp = np.random.uniform(3000, 30000, 20)
sg_lum = 10 ** np.random.uniform(5, np.log10(8e5), 20)

wd_log_t, wd_log_l = np.log10(np.array(WHITE_DWARF_ANCHORS)[::-1]).T
wd_temp = np.random.uniform(10000, 20000, 25)
wd_lum = 10 ** (
    np.interp(np.log10(wd_temp), wd_log_t, wd_log_l) + np.random.normal(0, WHITE_DWARF_SCATTER, len(wd_temp))
)

temperatures = np.concatenate([main_seq_temp, rg_temp, sg_temp, wd_temp])
luminosities = np.concatenate([main_seq_lum, rg_lum, sg_lum, wd_lum])
regions = (
    ["Main Sequence"] * len(main_seq_temp)
    + ["Red Giants"] * len(rg_temp)
    + ["Supergiants"] * len(sg_temp)
    + ["White Dwarfs"] * len(wd_temp)
)

spectral_types = np.select(
    [temperatures >= bound for bound in SPECTRAL_BOUNDS], SPECTRAL_ORDER[:-1], default=SPECTRAL_ORDER[-1]
)

df = pd.DataFrame(
    {
        STAR_NAME: [f"Star {i + 1}" for i in range(len(temperatures))],
        TEMPERATURE: temperatures,
        LUMINOSITY: luminosities,
        REGION: regions,
        SPECTRAL_TYPE: spectral_types,
    }
)

# Plot
# Theme-adaptive edge: dark outline on light bg for pale stars, page bg on dark
EDGE_COLOR = INK_SOFT if THEME == "light" else PAGE_BG
EDGE_WIDTH = 0.8 if THEME == "light" else 0.5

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
        "grid.linewidth": 0.5,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Plot — figsize=(8, 4.5) at dpi=400 → exactly 3200×1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(top=0.82, right=0.80)  # room for the secondary axis, the title and the legends at the right

hue_order = [s for s in SPECTRAL_ORDER if s in set(df[SPECTRAL_TYPE])]
palette = [SPECTRAL_COLORS.get(s, IMPRINT_PALETTE[i]) for i, s in enumerate(hue_order)]

region_names = list(df[REGION].unique())
region_markers = {name: MARKER_SHAPES[i % len(MARKER_SHAPES)] for i, name in enumerate(region_names)}

sns.scatterplot(
    data=df,
    x=TEMPERATURE,
    y=LUMINOSITY,
    hue=SPECTRAL_TYPE,
    hue_order=hue_order,
    palette=palette,
    style=REGION,
    markers=region_markers,
    s=80,
    alpha=0.65,
    edgecolor=EDGE_COLOR,
    linewidth=EDGE_WIDTH,
    ax=ax,
    legend="full",
)

# KDE density contours along the main sequence (the most populated region) — Imprint blue
main_sequence = df[REGION].value_counts().idxmax()
ms_df = df[df[REGION] == main_sequence]
sns.kdeplot(
    data=ms_df,
    x=TEMPERATURE,
    y=LUMINOSITY,
    levels=4,
    color=IMPRINT_PALETTE[2],
    alpha=0.45,
    linewidths=1.0,
    ax=ax,
    log_scale=True,
)

# Sun reference — hexagon marker differentiates this impl from other library implementations
ax.scatter(
    SUN_TEMPERATURE,
    SUN_LUMINOSITY,
    s=280,
    color=IMPRINT_PALETTE[0],
    edgecolors=INK_SOFT,
    linewidth=1.5,
    zorder=10,
    marker="h",
)
# The Sun's label sits in the empty strip below-left of the band, joined to the hexagon by a thin leader
ax.annotate(
    "Sun",
    (SUN_TEMPERATURE, SUN_LUMINOSITY),
    xytext=(SUN_TEMPERATURE * 1.5, SUN_LUMINOSITY * 0.05),
    ha="center",
    va="center",
    fontsize=8,
    color=INK,
    fontweight="bold",
    arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.6, "shrinkA": 2, "shrinkB": 6},
    path_effects=[pe.withStroke(linewidth=2.5, foreground=PAGE_BG)],
)

# Region labels — each placed from the stars of its own region, in the free space beside them
log_temp = np.log10(df[TEMPERATURE])
log_lum = np.log10(df[LUMINOSITY])
band_log_t, band_log_l = np.log10(np.array(MAIN_SEQUENCE_ANCHORS)[::-1]).T
label_positions = {}
for name in region_names:
    in_region = (df[REGION] == name).fillna(False).to_numpy(dtype=bool)
    mean_log_t = log_temp[in_region].mean()
    if name == main_sequence:
        # below the band, on its hot side, where the band is far above the white dwarfs
        x_log = np.percentile(log_temp[in_region], 85)
        label_positions[name] = (10**x_log, 10 ** (np.interp(x_log, band_log_t, band_log_l) - 1.6))
    elif log_lum[in_region].min() > log_lum[~in_region].quantile(0.5):
        # an elevated population: the label goes above its brightest star
        label_positions[name] = (10**mean_log_t, 10 ** (log_lum[in_region].max() + 0.45))
    elif log_lum[in_region].max() < log_lum[~in_region].quantile(0.5):
        # a faint population: the label goes below its faintest star
        label_positions[name] = (10**mean_log_t, 10 ** (log_lum[in_region].min() - 0.5))
    else:
        # the red giants: the label goes beyond the cool edge of the region, level with its middle
        label_positions[name] = (10 ** (log_temp[in_region].min() - 0.09), 10 ** log_lum[in_region].mean())

text_style = {
    "fontsize": 8,
    "color": INK_MUTED,
    "fontstyle": "italic",
    "ha": "center",
    "va": "center",
    "path_effects": [pe.withStroke(linewidth=2, foreground=PAGE_BG)],
}
for name, (label_x, label_y) in label_positions.items():
    # The main sequence label follows the diagonal band
    ax.text(label_x, label_y, name, rotation=-22 if name == main_sequence else 0, **text_style)

# Style — log scale, reversed x-axis per astrophysical convention
ax.set_xscale("log")
ax.set_yscale("log")
ax.invert_xaxis()
ax.set_xlim(45000, 1800)
# Plain-number temperature ticks; the default log minor labels (4×10⁴, 3×10⁴) collide
ax.set_xticks(TEMPERATURE_TICKS)
ax.xaxis.set_major_formatter(ScalarFormatter())
ax.xaxis.set_minor_locator(NullLocator())
ax.set_ylim(1e-5, 1e7)

title = "scatter-hr-diagram · python · seaborn · anyplot.ai"
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel(LUMINOSITY, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.12, linewidth=0.5, color=INK)
ax.xaxis.grid(True, alpha=0.12, linewidth=0.5, color=INK)

# Secondary spectral class axis
ax2 = ax.twiny()
ax2.set_xscale("log")
ax2.set_xlim(ax.get_xlim())
ax2.set_xticks(list(SPECTRAL_TICKS.values()))
ax2.set_xticklabels(list(SPECTRAL_TICKS.keys()))
ax2.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=0)
ax2.xaxis.set_minor_locator(NullLocator())  # keep log-scale minor labels off the class letters
ax2.spines["top"].set_color(INK_SOFT)
ax2.spines["right"].set_visible(False)
ax2.set_xlabel("Spectral Class", fontsize=8, color=INK_MUTED, labelpad=8)

# Separate spectral type and region legends
handles, labels = ax.get_legend_handles_labels()
spectral_handles = [(h, lab) for h, lab in zip(handles, labels, strict=False) if lab in hue_order]
region_handles = [(h, lab) for h, lab in zip(handles, labels, strict=False) if lab in region_markers]

leg1 = ax.legend(
    [h for h, _ in spectral_handles],
    [lab for _, lab in spectral_handles],
    title=SPECTRAL_TYPE,
    fontsize=8,
    title_fontsize=9,
    loc="upper left",
    bbox_to_anchor=(1.02, 1.0),
    framealpha=0.85,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
)
leg1.get_title().set_color(INK)

leg2 = ax.legend(
    [h for h, _ in region_handles],
    [lab for _, lab in region_handles],
    title=REGION,
    fontsize=8,
    title_fontsize=9,
    loc="upper left",
    bbox_to_anchor=(1.02, 0.45),
    framealpha=0.85,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
)
leg2.get_title().set_color(INK)
for handle in leg2.legend_handles:  # seaborn's style handles default to a dark grey that vanishes on the dark page
    handle.set_markerfacecolor(INK_SOFT)
    handle.set_markeredgecolor(INK_SOFT)
    handle.set_alpha(1)
ax.add_artist(leg1)

# Save — bbox_inches must stay default (None) to preserve exact 3200×1800 px
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
