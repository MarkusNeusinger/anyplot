""" anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first categorical series is ALWAYS brand green (#009E73).
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UNCONFORMITY_COLOR = IMPRINT_PALETTE[4]

# Constants
# Semantic exception: sand → ochre, carbonate → blue, mudrock → muted gray; other rock types
# fall back to the palette by position.
LITHOLOGY_COLORS = {
    "conglomerate": IMPRINT_PALETTE[0],
    "sandstone": IMPRINT_PALETTE[3],
    "siltstone": IMPRINT_PALETTE[1],
    "shale": INK_MUTED,
    "limestone": IMPRINT_PALETTE[2],
}
# FGDC-like fill patterns; other rock types fall back to the spare hatches by position.
LITHOLOGY_HATCHES = {"conglomerate": "o", "sandstone": "..", "siltstone": "//", "shale": "--", "limestone": "+"}
SPARE_HATCHES = ["x", "\\\\", "|", "O"]

# Columns: set these to your table's column names
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Period"  # role: age
GRAIN = "Grain size (relative)"  # role: extra
UNCONFORMABLE = "Unconformable top"  # role: extra

# Data: synthetic sedimentary borehole section (depth increases downward, youngest at top),
# using real US Great Plains formations and ages. Replace with your own table, for example
# df = pd.read_csv("borehole.csv")
df = pd.DataFrame(
    {
        TOP: [0, 12, 30, 50, 72, 95, 118, 140, 158, 175],
        BOTTOM: [12, 30, 50, 72, 95, 118, 140, 158, 175, 200],
        LITHOLOGY: [
            "conglomerate",
            "sandstone",
            "siltstone",
            "shale",
            "limestone",
            "shale",
            "limestone",
            "sandstone",
            "siltstone",
            "sandstone",
        ],
        FORMATION: [
            "Ogallala Fm",
            "Arikaree Fm",
            "White River Fm",
            "Chadron Fm",
            "Niobrara Fm",
            "Carlile Shale",
            "Greenhorn Fm",
            "Dakota Fm",
            "Morrison Fm",
            "Entrada Fm",
        ],
        AGE: [
            "Miocene",
            "Miocene",
            "Oligocene",
            "Eocene",
            "Cretaceous",
            "Cretaceous",
            "Cretaceous",
            "Cretaceous",
            "Jurassic",
            "Jurassic",
        ],
        GRAIN: [3.2, 2.6, 1.9, 1.3, 2.3, 1.3, 2.3, 2.6, 1.9, 2.6],
        UNCONFORMABLE: [False, False, False, False, True, False, False, False, False, False],
    }
)

# Plot: reads only df and the constants above
max_depth = df[BOTTOM].max()
col_w = df[GRAIN].max()  # widest block sets the horizontal unit
label_x = col_w * 1.12

# Lithologies in grain-size order (coarse → fine), the order of the legend
grain_by_lith = df.groupby(LITHOLOGY, sort=False)[GRAIN].max().sort_values(ascending=False, kind="stable")
lith_style = {
    lith: {
        "color": LITHOLOGY_COLORS.get(lith, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
        "hatch": LITHOLOGY_HATCHES.get(lith, SPARE_HATCHES[i % len(SPARE_HATCHES)]),
    }
    for i, lith in enumerate(grain_by_lith.index)
}

# Depth span of each geological period, in the order of the column
age_spans = df.groupby(AGE, sort=False).agg(top=(TOP, "min"), bottom=(BOTTOM, "max"))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Subtle alternating period-band shading behind the column (theme-adaptive)
for idx, span in enumerate(age_spans.itertuples()):
    if idx % 2 == 0:
        band = mpatches.Rectangle(
            (-0.25 * col_w, span.top),
            1.34 * col_w,
            span.bottom - span.top,
            facecolor=INK,
            edgecolor="none",
            alpha=0.045,
            zorder=0,
        )
        ax.add_patch(band)

# Lithology layers — width encodes grain size, hatch encodes rock type
for _, row in df.iterrows():
    top, bottom = row[TOP], row[BOTTOM]
    style = lith_style[row[LITHOLOGY]]
    ax.add_patch(
        mpatches.Rectangle(
            (0, top),
            row[GRAIN],
            bottom - top,
            facecolor=style["color"],
            edgecolor=INK_SOFT,
            linewidth=1.0,
            hatch=style["hatch"],
            alpha=0.9,
            zorder=2,
        )
    )
    ax.text(label_x, (top + bottom) / 2, row[FORMATION], fontsize=10, va="center", ha="left", color=INK, zorder=4)

# Unconformity — wavy erosional surface at the top of each flagged layer
for depth in df.loc[df[UNCONFORMABLE], TOP]:
    x_wave = np.linspace(0, col_w * 1.03, 120)
    y_wave = depth + 0.0055 * max_depth * np.sin(x_wave * 7)
    ax.plot(x_wave, y_wave, color=UNCONFORMITY_COLOR, linewidth=2.0, zorder=3)
    ax.text(
        label_x,
        depth,
        "unconformity",
        fontsize=8,
        va="center",
        ha="left",
        fontstyle="italic",
        color=UNCONFORMITY_COLOR,
        zorder=4,
    )

# Period (age) labels on the left with bracket lines
bracket_x = -0.2 * col_w
tick_w = 0.11 * col_w
inset = 0.003 * max_depth
for age, span in age_spans.iterrows():
    mid = (span["top"] + span["bottom"]) / 2
    ax.text(
        -0.32 * col_w, mid, age, fontsize=10, va="center", ha="right", fontstyle="italic", color=INK_SOFT, clip_on=False
    )
    y0, y1 = span["top"] + 3 * inset, span["bottom"] - 3 * inset
    ax.plot([bracket_x, bracket_x + tick_w], [y0, y0], color=INK_SOFT, linewidth=1.0)
    ax.plot([bracket_x, bracket_x + tick_w], [y1, y1], color=INK_SOFT, linewidth=1.0)
    ax.plot([bracket_x, bracket_x], [y0, y1], color=INK_SOFT, linewidth=1.0)

# Grain-size guide above the column (explains the varying block width)
guide_y = -0.045 * max_depth
ax.annotate(
    "",
    xy=(col_w * 1.03, guide_y),
    xytext=(0.03 * col_w, guide_y),
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "linewidth": 1.2},
)
ax.text(col_w / 2, guide_y * 1.8, "grain size: fine → coarse", ha="center", fontsize=8, color=INK_MUTED)

# Legend — lithology patterns, in grain-size order (coarse → fine)
legend_handles = [
    mpatches.Patch(
        facecolor=style["color"],
        edgecolor=INK_SOFT,
        hatch=style["hatch"],
        label=lith.capitalize(),
        alpha=0.9,
        linewidth=1.0,
    )
    for lith, style in lith_style.items()
]
leg = ax.legend(
    handles=legend_handles,
    loc="center left",
    bbox_to_anchor=(0.73, 0.5),
    fontsize=9,
    title=LITHOLOGY,
    title_fontsize=10,
    framealpha=0.95,
    borderpad=1.0,
    labelspacing=0.8,
    handleheight=1.6,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_title().set_color(INK)
for txt in leg.get_texts():
    txt.set_color(INK_SOFT)

# Style
title = "column-stratigraphic · python · matplotlib · anyplot.ai"
title_fontsize = round(12 * 67 / len(title)) if len(title) > 67 else 12

ax.set_xlim(-1.0 * col_w, 3.0 * col_w)
ax.set_ylim(max_depth * 1.05, -0.11 * max_depth)
ax.set_ylabel("Depth (m)", fontsize=11, color=INK, labelpad=8)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)
ax.set_yticks(np.arange(0, max_depth + 1, 25))
ax.tick_params(axis="y", labelsize=9, length=4, colors=INK_SOFT)
ax.set_xticks([])
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["bottom"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)

fig.subplots_adjust(left=0.085, right=0.985, top=0.9, bottom=0.06)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
