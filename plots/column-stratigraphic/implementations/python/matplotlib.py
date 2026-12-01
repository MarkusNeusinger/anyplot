"""anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-17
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
IMPRINT_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
UNCONFORMITY_RED = "#AE3030"

# Constants
# Lithology symbols: FGDC-like hatch and grain-size column width (wider = coarser),
# listed coarse → fine. Semantic colors: sand → ochre, carbonate → blue, mudrock → muted gray.
LITHOLOGY_STYLE = {
    "conglomerate": {"color": IMPRINT_PALETTE[0], "hatch": "o", "grain": 3.2},  # brand green — first series
    "sandstone": {"color": "#BD8233", "hatch": "..", "grain": 2.6},
    "siltstone": {"color": "#C475FD", "hatch": "//", "grain": 1.9},
    "shale": {"color": IMPRINT_MUTED, "hatch": "--", "grain": 1.3},
    "limestone": {"color": "#4467A3", "hatch": "+", "grain": 2.3},
}
DEFAULT_GRAIN = 2.0  # width for a lithology the table above does not know
DEPTH_TICK_STEP = 25

# Columns: set these to your table's column names
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age

# Data: replace this block with your own table, for example df = pd.read_csv("borehole.csv").
# Synthetic sedimentary section (depth increases downward, youngest at top) with real
# US Great Plains formations and ages.
df = pd.DataFrame(
    {
        TOP: [0, 12, 30, 50, 72, 95, 118, 140, 158, 175],
        BOTTOM: [12, 30, 50, 72, 95, 118, 140, 158, 175, 200],
        LITHOLOGY: ["conglomerate", "sandstone", "siltstone", "shale", "limestone"]
        + ["shale", "limestone", "sandstone", "siltstone", "sandstone"],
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
        AGE: ["Miocene"] * 2 + ["Oligocene", "Eocene"] + ["Cretaceous"] * 4 + ["Jurassic"] * 2,
    }
)

# Plot
lithologies = list(dict.fromkeys(df[LITHOLOGY]))
lithologies.sort(key=lambda name: -LITHOLOGY_STYLE.get(name, {"grain": DEFAULT_GRAIN})["grain"])


def style_of(name):
    fallback = {"color": IMPRINT_PALETTE[lithologies.index(name) % len(IMPRINT_PALETTE)], "hatch": "x"}
    return {**fallback, "grain": DEFAULT_GRAIN, **LITHOLOGY_STYLE.get(name, {})}


col_w = max(style_of(name)["grain"] for name in lithologies)
label_x = col_w + 0.4
max_depth = df[BOTTOM].max()
depth_span = max_depth - df[TOP].min()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Depth span of each geological period, in order of appearance
age_spans = df.groupby(AGE, sort=False).agg(top=(TOP, "min"), bottom=(BOTTOM, "max"))

# Subtle alternating period-band shading behind the column (theme-adaptive)
for idx, (_, span) in enumerate(age_spans.iterrows()):
    if idx % 2 == 0:
        band = mpatches.Rectangle(
            (-0.25 * col_w, span["top"]),
            1.35 * col_w,
            span["bottom"] - span["top"],
            facecolor=INK,
            edgecolor="none",
            alpha=0.045,
            zorder=0,
        )
        ax.add_patch(band)

# Lithology layers — width encodes grain size, hatch encodes rock type
for top, bottom, lithology, formation in zip(df[TOP], df[BOTTOM], df[LITHOLOGY], df[FORMATION], strict=True):
    style = style_of(lithology)
    rect = mpatches.Rectangle(
        (0, top),
        style["grain"],
        bottom - top,
        facecolor=style["color"],
        edgecolor=INK_SOFT,
        linewidth=1.0,
        hatch=style["hatch"],
        alpha=0.9,
        zorder=2,
    )
    ax.add_patch(rect)
    ax.text(label_x, (top + bottom) / 2, formation, fontsize=10, va="center", ha="left", color=INK, zorder=4)

# Unconformity — wavy erosional surface at the top of the period with the most layers
# (the boundary where the record jumps to a much older age)
busiest_age = df[AGE].value_counts().idxmax()
unconformity_depth = age_spans.loc[busiest_age, "top"]
if unconformity_depth > df[TOP].min():
    x_wave = np.linspace(0, 0.95 * col_w, 120)
    y_wave = unconformity_depth + 0.0055 * depth_span * np.sin(x_wave * 7)
    ax.plot(x_wave, y_wave, color=UNCONFORMITY_RED, linewidth=2.0, zorder=3)
    ax.text(
        label_x,
        unconformity_depth,
        "unconformity",
        fontsize=8,
        va="center",
        ha="left",
        fontstyle="italic",
        color=UNCONFORMITY_RED,
        zorder=4,
    )

# Period (age) labels on the left with bracket lines
bracket_x = -0.2 * col_w
inset = 0.003 * depth_span
for age, span in age_spans.iterrows():
    mid = (span["top"] + span["bottom"]) / 2
    ax.text(
        -0.33 * col_w, mid, age, fontsize=10, va="center", ha="right", fontstyle="italic", color=INK_SOFT, clip_on=False
    )
    y0, y1 = span["top"] + inset, span["bottom"] - inset
    ax.plot([bracket_x, bracket_x + 0.1 * col_w], [y0, y0], color=INK_SOFT, linewidth=1.0)
    ax.plot([bracket_x, bracket_x + 0.1 * col_w], [y1, y1], color=INK_SOFT, linewidth=1.0)
    ax.plot([bracket_x, bracket_x], [y0, y1], color=INK_SOFT, linewidth=1.0)

# Grain-size guide above the column (explains the varying block width)
guide_y = -0.045 * depth_span
ax.annotate(
    "",
    xy=(col_w, guide_y),
    xytext=(0.03 * col_w, guide_y),
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "linewidth": 1.2},
)
ax.text(col_w / 2, 2 * guide_y, "grain size: fine → coarse", ha="center", fontsize=8, color=INK_MUTED)

# Legend — lithology patterns, in grain-size order
legend_handles = [
    mpatches.Patch(
        facecolor=style_of(lith)["color"],
        edgecolor=INK_SOFT,
        hatch=style_of(lith)["hatch"],
        label=lith.capitalize(),
        alpha=0.9,
        linewidth=1.0,
    )
    for lith in lithologies
]
leg = ax.legend(
    handles=legend_handles,
    loc="center left",
    bbox_to_anchor=(0.7, 0.5),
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

ax.set_xlim(-1.55 * col_w, 3.9 * col_w)
ax.set_ylim(max_depth + 0.05 * depth_span, -0.11 * depth_span)
ax.set_ylabel("Depth (m)", fontsize=11, color=INK, labelpad=8)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)
ax.set_yticks(np.arange(0, max_depth + 1, DEPTH_TICK_STEP))
ax.tick_params(axis="y", labelsize=9, length=4, colors=INK_SOFT)
ax.set_xticks([])
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["bottom"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)

fig.subplots_adjust(left=0.085, right=0.985, top=0.9, bottom=0.06)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
