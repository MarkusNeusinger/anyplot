"""anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UNCONF_RED = "#AE3030"  # Imprint matte-red, reserved as the semantic unconformity marker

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
        "axes.linewidth": 1.0,
        "patch.linewidth": 1.0,
        "hatch.linewidth": 0.8,
    },
)

# Constants
# FGDC/USGS-style hatch approximations per lithology; unknown lithologies fall back to the spare list
LITH_HATCH = {
    "sandstone": "...",  # stipple dots
    "shale": "---",  # horizontal dashes
    "limestone": "+++",  # brick / grid
    "siltstone": "//",  # diagonal dashes
    "conglomerate": "ooo",  # clasts / pebbles
    "dolomite": "xxx",  # rhombic
}
SPARE_HATCH = ["\\\\", "||", "**", "OO", "xx", ".."]

# Columns: set these to your table's column names
TOP = "Top depth (m)"  # role: top
BOTTOM = "Bottom depth (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age

# Data: replace this block with your own table, for example df = pd.read_csv("section.csv")
# Synthetic sedimentary section with fictional member names, one row per layer
df = pd.DataFrame(
    {
        TOP: [0, 15, 30, 52, 65, 78, 100, 118, 140, 162],
        BOTTOM: [15, 30, 52, 65, 78, 100, 118, 140, 162, 180],
        LITHOLOGY: [
            "sandstone",
            "shale",
            "limestone",
            "shale",
            "siltstone",
            "limestone",
            "conglomerate",
            "sandstone",
            "shale",
            "dolomite",
        ],
        FORMATION: [
            "Ridgeline Ss",
            "Calder Sh",
            "Harlan Ls",
            "Pike Creek Sh",
            "Dunmore Slt",
            "Orrin Ls",
            "Talus Cgl",
            "Vermil Ss",
            "Brightwater Sh",
            "Corbin Dol",
        ],
        AGE: ["Late Cretaceous"] * 6 + ["Late Jurassic", "Middle Jurassic", "Late Triassic", "Early Permian"],
    }
)

# Plot: reads only df and the constants above
THICKNESS = "Thickness (m)"
thickness = df[BOTTOM] - df[TOP]
mid_depth = (df[TOP] + df[BOTTOM]) / 2
total_depth = df[BOTTOM].max()
col_width = 0.5

# Lithology styling: the first n Imprint colors (matte red stays reserved for unconformities)
lith_order = list(df[LITHOLOGY].unique())
lith_palette = [c for c in IMPRINT_PALETTE if c != UNCONF_RED]
lith_color = {name: lith_palette[i % len(lith_palette)] for i, name in enumerate(lith_order)}
lith_label = {name: str(name).title() for name in lith_order}
lith_hatch = {name: LITH_HATCH.get(name) or SPARE_HATCH[i % len(SPARE_HATCH)] for i, name in enumerate(lith_order)}

# Geological-age extents (min top to max bottom across that age's layers)
age_order = list(df[AGE].unique())
age_spans = df.groupby(AGE, sort=False).agg(top=(TOP, "min"), bottom=(BOTTOM, "max"))
age_tint = {age: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, age in enumerate(age_order)}

# Unconformities: boundaries where the period (last word of the age) changes between layers
period = df[AGE].astype(str).str.split().str[-1]
unconformities = [
    (df[TOP].iloc[i], f"{period.iloc[i - 1]}–{period.iloc[i]}")
    for i in range(1, len(df))
    if period.iloc[i] != period.iloc[i - 1]
]

# Three panels: geological age | stratigraphic column | layer thickness
fig, (ax_age, ax, ax_thick) = plt.subplots(
    1, 3, figsize=(8, 4.5), dpi=400, width_ratios=[0.16, 0.50, 0.34], facecolor=PAGE_BG
)
for a in (ax_age, ax, ax_thick):
    a.set_facecolor(PAGE_BG)

# Stratigraphic column: one seaborn histogram bin per layer, so every block spans its true top to bottom depth
edges = [*np.sort(df[TOP].unique()), df[BOTTOM].max()]
COL_WIDTH = "Column width"
col_df = df.copy()
col_df[COL_WIDTH] = col_width
col_df["mid"] = mid_depth
sns.histplot(
    data=col_df,
    y="mid",
    weights=COL_WIDTH,
    bins=edges,
    hue=LITHOLOGY,
    hue_order=lith_order,
    palette=lith_color,
    multiple="stack",
    alpha=1,
    edgecolor=INK,
    linewidth=1.1,
    legend=False,
    ax=ax,
)
color_to_lith = {mcolors.to_hex(c): name for name, c in lith_color.items()}
for patch in ax.patches:
    patch.set_hatch(lith_hatch[color_to_lith[mcolors.to_hex(patch.get_facecolor())]])
    patch.set_zorder(3)

ax.set_ylim(total_depth, df[TOP].min())  # depth increases downward (borehole convention)
ax.set_xlim(0, col_width * 3.2)

# Formation names to the right of each layer
for i in range(len(df)):
    ax.text(
        col_width + 0.07,
        mid_depth.iloc[i],
        df[FORMATION].iloc[i],
        fontsize=8,
        fontweight="medium",
        va="center",
        ha="left",
        color=INK,
    )

# Unconformities: wavy red boundary lines with labels
wave_amp = total_depth * 0.006
for depth, label in unconformities:
    x_wave = np.linspace(0, col_width, 120)
    y_wave = depth + wave_amp * np.sin(x_wave * 45)
    ax.plot(x_wave, y_wave, color=UNCONF_RED, linewidth=1.6, zorder=5, solid_capstyle="round")
    ax.text(
        col_width / 2,
        depth - total_depth * 0.009,
        label,
        fontsize=8,
        fontweight="bold",
        fontstyle="italic",
        va="bottom",
        ha="center",
        color=INK,
        zorder=6,
        bbox={"facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9, "pad": 1.5},
    )

ax.set_xticks([])
ax.set_yticks([])
ax.set_xlabel("")
ax.set_ylabel("")
sns.despine(ax=ax, left=True, bottom=True, top=True, right=True)

# Age panel: depth scale, period brackets, age labels
ax_age.set_xlim(0, 1)
ax_age.set_ylim(total_depth, df[TOP].min())
for age in age_order:
    top_d, bot_d = age_spans.loc[age, "top"], age_spans.loc[age, "bottom"]
    mid_y = (top_d + bot_d) / 2
    # Faint Imprint tint groups each period across both panels
    ax_age.axhspan(top_d, bot_d, color=age_tint[age], alpha=0.06, zorder=0)
    ax.axhspan(top_d, bot_d, color=age_tint[age], alpha=0.05, zorder=0)
    # Period bracket
    inset = total_depth * 0.006
    ax_age.plot([0.82, 0.82], [top_d + inset, bot_d - inset], color=INK_SOFT, linewidth=1.4)
    ax_age.plot([0.76, 0.88], [top_d + inset] * 2, color=INK_SOFT, linewidth=1.2)
    ax_age.plot([0.76, 0.88], [bot_d - inset] * 2, color=INK_SOFT, linewidth=1.2)
    ax_age.text(
        0.36,
        mid_y,
        age.replace(" ", "\n"),
        fontsize=8,
        fontweight="medium",
        fontstyle="italic",
        va="center",
        ha="center",
        color=INK,
    )

ax_age.set_ylabel("Depth (m)", fontsize=10, color=INK, labelpad=4)
ax_age.set_yticks(np.arange(0, total_depth + 1, 20))
ax_age.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax_age.set_xticks([])
sns.despine(ax=ax_age, top=True, right=True, bottom=True)
ax_age.spines["left"].set_color(INK_SOFT)

# Thickness panel: seaborn strip plot of layer thickness by lithology
strip_df = pd.DataFrame({LITHOLOGY: df[LITHOLOGY], THICKNESS: thickness})
sns.stripplot(
    data=strip_df,
    x=THICKNESS,
    y=LITHOLOGY,
    ax=ax_thick,
    hue=LITHOLOGY,
    palette=lith_color,
    order=lith_order,
    hue_order=lith_order,
    size=10,
    marker="D",
    edgecolor=INK,
    linewidth=0.8,
    jitter=False,
    legend=False,
)
ax_thick.set_xlim(right=thickness.max() * 1.06)
ax_thick.set_xlabel(THICKNESS, fontsize=9, color=INK, labelpad=2)
ax_thick.set_ylabel("")
ax_thick.set_yticks(range(len(lith_order)))
ax_thick.set_yticklabels([lith_label[name] for name in lith_order])
ax_thick.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax_thick.set_title("Layer Thickness", fontsize=9, fontweight="medium", color=INK, pad=6)
ax_thick.set_axisbelow(True)
ax_thick.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
sns.despine(ax=ax_thick, top=True, right=True)
ax_thick.spines["left"].set_color(INK_SOFT)
ax_thick.spines["bottom"].set_color(INK_SOFT)

# Lithology legend (decodes column hatching): figure-level strip at the bottom
legend_handles = [
    mpatches.Patch(facecolor=lith_color[name], edgecolor=INK, hatch=lith_hatch[name], label=lith_label[name])
    for name in lith_order
]
legend = fig.legend(
    handles=legend_handles,
    loc="lower center",
    bbox_to_anchor=(0.53, 0.0),
    ncol=len(lith_order),
    fontsize=8,
    title=LITHOLOGY,
    title_fontsize=9,
    frameon=True,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    framealpha=0.95,
    columnspacing=1.1,
    handlelength=1.4,
)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK)

# Title
fig.suptitle(
    "column-stratigraphic · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", color=INK, y=0.955
)

fig.subplots_adjust(left=0.07, right=0.99, top=0.86, bottom=0.22, wspace=0.07)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
