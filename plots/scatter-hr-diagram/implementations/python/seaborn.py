"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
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
from matplotlib.ticker import NullFormatter, NullLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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

# Constants
# Spectral classes, hot to cool: lower temperature bound (K), tick position on the class axis (K),
# and the Imprint color closest to the astrophysical convention (semantic exception to the
# #009E73-first rule: O/B stars are blue-hot, M stars red-cool).
SPECTRAL_CLASSES = {
    "O": (30000, 35000, "#4467A3"),  # Imprint blue — hottest stars
    "B": (10000, 17000, "#2ABCCD"),  # Imprint cyan — hot blue stars
    "A": (7500, 8500, "#F0EFE8"),  # Imprint near-white anchor — blue-white; edges give contrast
    "F": (6000, 6500, "#99B314"),  # Imprint lime — warm-white, closest warm Imprint member
    "G": (5200, 5500, "#DDCC77"),  # Imprint amber — solar yellow
    "K": (3700, 4200, "#BD8233"),  # Imprint ochre — orange-brown
    "M": (0, 2800, "#AE3030"),  # Imprint matte red — cool red
}
MARKERS = ["o", "D", "s", "v", "^", "P", "X", "*"]  # one marker shape per region, in order of appearance

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star name"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

main_seq_temp = np.concatenate(
    [
        np.random.uniform(25000, 40000, 15),
        np.random.uniform(10000, 25000, 40),
        np.random.uniform(6000, 10000, 60),
        np.random.uniform(3500, 6000, 80),
        np.random.uniform(2000, 3500, 55),
    ]
)
main_seq_lum = 10 ** (np.log10(main_seq_temp / 5778) * 3.5 + np.random.normal(0, 0.3, len(main_seq_temp)))

rg_temp = np.random.uniform(3000, 5500, 35)
rg_lum = 10 ** np.random.uniform(1.5, 3.5, 35)

sg_temp = np.random.uniform(3000, 30000, 20)
sg_lum = 10 ** np.random.uniform(3.5, 5.5, 20)

wd_temp = np.random.uniform(5000, 30000, 25)
wd_lum = 10 ** np.random.uniform(-4, -1.5, 25)

# The Sun is the one named star: a main-sequence G star at its own temperature and luminosity
temperatures = np.concatenate([main_seq_temp, rg_temp, sg_temp, wd_temp, [5778]])
luminosities = np.concatenate([main_seq_lum, rg_lum, sg_lum, wd_lum, [1.0]])
regions = (
    ["Main Sequence"] * len(main_seq_temp)
    + ["Red Giants"] * len(rg_temp)
    + ["Supergiants"] * len(sg_temp)
    + ["White Dwarfs"] * len(wd_temp)
    + ["Main Sequence"]
)
star_names = [None] * (len(temperatures) - 1) + ["Sun"]

spectral_types = np.select(
    [temperatures >= lower for lower in (30000, 10000, 7500, 6000, 5200, 3700)],
    ["O", "B", "A", "F", "G", "K"],
    default="M",
)

df = pd.DataFrame(
    {
        TEMPERATURE: temperatures,
        LUMINOSITY: luminosities,
        REGION: regions,
        SPECTRAL_TYPE: spectral_types,
        STAR_NAME: star_names,
    }
)

# Plot: reads only df and the constants above
# Plot — figsize=(8, 4.5) at dpi=400 → exactly 3200×1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(top=0.86)  # breathing room for secondary spectral-class axis + title

spectral_order = [letter for letter in SPECTRAL_CLASSES if letter in set(df[SPECTRAL_TYPE])]
palette = [SPECTRAL_CLASSES[letter][2] for letter in spectral_order]

region_order = list(df[REGION].unique())
region_markers = {region: MARKERS[i % len(MARKERS)] for i, region in enumerate(region_order)}

sns.scatterplot(
    data=df,
    x=TEMPERATURE,
    y=LUMINOSITY,
    hue=SPECTRAL_TYPE,
    hue_order=spectral_order,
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

# KDE density contours along the most populous region (the main sequence) — seaborn distinctive feature
densest = df[REGION].value_counts().idxmax()
sns.kdeplot(
    data=df[df[REGION] == densest],
    x=TEMPERATURE,
    y=LUMINOSITY,
    levels=4,
    color="#4467A3",
    alpha=0.45,
    linewidths=1.0,
    ax=ax,
    log_scale=True,
)

# Named stars (the Sun) — hexagon marker with a bold label
for _, star in df.dropna(subset=[STAR_NAME]).iterrows():
    ax.scatter(
        star[TEMPERATURE],
        star[LUMINOSITY],
        s=280,
        color="#DDCC77",
        edgecolors=INK_SOFT,
        linewidth=1.5,
        zorder=10,
        marker="h",
    )
    ax.annotate(
        star[STAR_NAME],
        (star[TEMPERATURE], star[LUMINOSITY]),
        textcoords="offset points",
        xytext=(10, -6),
        fontsize=8,
        color=INK,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=2.5, foreground=PAGE_BG)],
    )

# Region labels — positioned in sparsely occupied zones to avoid KDE overlap
text_style = {
    "fontsize": 8,
    "color": INK_MUTED,
    "fontstyle": "italic",
    "path_effects": [pe.withStroke(linewidth=2, foreground=PAGE_BG)],
}
band = df[df[REGION] == densest].dropna(subset=[TEMPERATURE, LUMINOSITY])
slope, intercept = np.polyfit(np.log10(band[TEMPERATURE]), np.log10(band[LUMINOSITY]), 1)
for region, group in df.groupby(REGION, sort=False):
    geo_temp = 10 ** np.log10(group[TEMPERATURE]).mean()
    if region == densest:
        # Along the diagonal, just above the band in the sparse hot (upper-left) part
        label_temp = band[TEMPERATURE].quantile(0.85)
        ax.text(
            label_temp,
            10 ** (intercept + slope * np.log10(label_temp)) * 2.5,
            region,
            ha="center",
            rotation=-42,
            **text_style,
        )
    elif np.log10(group[LUMINOSITY]).median() > intercept + slope * np.log10(geo_temp):
        ax.text(geo_temp, group[LUMINOSITY].max() * 1.5, region, ha="center", **text_style)  # above the band
    else:
        ax.text(geo_temp, group[LUMINOSITY].min() / 2.5, region, ha="center", **text_style)  # below the band

# Style — log scale, reversed x-axis per astrophysical convention
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(df[TEMPERATURE].max() * 1.12, df[TEMPERATURE].min() * 0.9)
ax.set_ylim(10 ** (np.floor(np.log10(df[LUMINOSITY].min())) - 1), 10 ** np.ceil(np.log10(df[LUMINOSITY].max())))

title = "scatter-hr-diagram · python · seaborn · anyplot.ai"
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel(LUMINOSITY, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
x_low, x_high = sorted(ax.get_xlim())
temp_ticks = [m * 10**k for k in range(3, 5) for m in (1, 2, 3, 5) if x_low <= m * 10**k <= x_high]
ax.set_xticks(temp_ticks, [f"{t:,.0f}" for t in temp_ticks])
ax.xaxis.set_minor_formatter(NullFormatter())
ax.tick_params(axis="both", which="both", labelsize=8, colors=INK_SOFT)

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
ax2.xaxis.set_minor_formatter(NullFormatter())
ax2.xaxis.set_minor_locator(NullLocator())
ax2.set_xticks([tick for _, tick, _ in SPECTRAL_CLASSES.values()])
ax2.set_xticklabels(list(SPECTRAL_CLASSES))
ax2.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=0)
ax2.spines["top"].set_color(INK_SOFT)
ax2.spines["right"].set_visible(False)
ax2.set_xlabel("Spectral Class", fontsize=8, color=INK_MUTED, labelpad=8)

# Separate spectral type and region legends
handles, labels = ax.get_legend_handles_labels()
spectral_handles = [(h, lab) for h, lab in zip(handles, labels, strict=False) if lab in spectral_order]
region_handles = [(h, lab) for h, lab in zip(handles, labels, strict=False) if lab in region_markers]

leg1 = ax.legend(
    [h for h, _ in spectral_handles],
    [lab for _, lab in spectral_handles],
    title=SPECTRAL_TYPE,
    fontsize=8,
    title_fontsize=9,
    loc="lower left",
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
    loc="upper right",
    framealpha=0.85,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
)
leg2.get_title().set_color(INK)
ax.add_artist(leg1)

# Save — bbox_inches must stay default (None) to preserve exact 3200×1800 px
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
