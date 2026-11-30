""" anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-11-30
"""

import os

import matplotlib.patches as mpatches
import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgb
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Ordered opinion scale: discrete steps of the Imprint diverging marks ramp, red pole (Strongly Oppose)
# -> grey midpoint (Neutral) -> green pole (Strongly Support).
DIV_MARKS = [(0.0, "#AE3030"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#009E73")]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_MARKS)
STABLE_ALPHA = 0.55
CHANGED_ALPHA = 0.22

# Column constants
WAVE = "Survey wave"  # role: wave
NEXT_WAVE = "Next survey wave"  # role: extra
SOURCE = "Opinion in wave"  # role: source_category
TARGET = "Opinion in next wave"  # role: target_category
FLOW = "Respondents"  # role: flow_count

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Voter opinion on climate legislation, 1000 respondents tracked across 4 quarterly waves
waves_sample = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"]
opinions_sample = ["Strongly Support", "Support", "Neutral", "Oppose", "Strongly Oppose"]
# One matrix per wave transition: row = opinion in the wave, column = opinion in the next wave
transitions = [
    [[140, 15, 5, 0, 0], [30, 208, 17, 5, 0], [7, 20, 156, 37, 10], [3, 2, 22, 143, 25], [0, 0, 0, 20, 135]],
    [[155, 20, 5, 0, 0], [38, 180, 18, 9, 0], [9, 22, 120, 39, 10], [3, 3, 22, 147, 30], [0, 0, 0, 20, 150]],
    [[182, 18, 5, 0, 0], [37, 162, 18, 8, 0], [8, 17, 105, 25, 10], [3, 3, 7, 172, 30], [0, 0, 0, 20, 170]],
]
df = pd.DataFrame(
    [
        {WAVE: waves_sample[t], NEXT_WAVE: waves_sample[t + 1], SOURCE: src, TARGET: dst, FLOW: count}
        for t, matrix in enumerate(transitions)
        for src, row in zip(opinions_sample, matrix, strict=True)
        for dst, count in zip(opinions_sample, row, strict=True)
        if count > 0
    ]
)

# Plot
waves = list(dict.fromkeys(df[WAVE])) + [df[NEXT_WAVE].iloc[-1]]
categories = list(dict.fromkeys(df[SOURCE]))
# Categories run best -> worst in the data, so the first sits at the green pole of the ramp
colors = {cat: to_hex(imprint_div(1 - i / max(len(categories) - 1, 1))) for i, cat in enumerate(categories)}

# Respondents per opinion block: outgoing flows for every wave but the last, incoming flows for the last
outgoing = df.groupby([WAVE, SOURCE])[FLOW].sum()
incoming = df.groupby([NEXT_WAVE, TARGET])[FLOW].sum()
node_values = {
    (wave, cat): (outgoing if t < len(waves) - 1 else incoming).get((wave, cat), 0)
    for t, wave in enumerate(waves)
    for cat in categories
}
flow_values = df.groupby([WAVE, SOURCE, TARGET])[FLOW].sum()
wave_total = {wave: sum(node_values[(wave, cat)] for cat in categories) for wave in waves}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

x_positions = [2.0 + 2.8 * t for t in range(len(waves))]
node_width = 1.1
total_height = 7.5
node_gap = 0.22
usable_height = total_height - (len(categories) - 1) * node_gap

# Node positions: stacked from the bottom in category order, heights proportional to respondents
node_bounds = {}
for t_idx, wave in enumerate(waves):
    y = 0.5
    for cat in categories:
        h = node_values[(wave, cat)] / wave_total[wave] * usable_height
        node_bounds[(wave, cat)] = {"x": x_positions[t_idx], "y_start": y, "height": h}
        y += h + node_gap

# Bezier flows between consecutive waves
for t_idx in range(len(waves) - 1):
    wave_from = waves[t_idx]
    wave_to = waves[t_idx + 1]

    from_offsets = dict.fromkeys(categories, 0.0)
    to_offsets = dict.fromkeys(categories, 0.0)

    for from_cat in categories:
        for to_cat in categories:
            flow_val = flow_values.get((wave_from, from_cat, to_cat), 0)
            if flow_val <= 0:
                continue

            from_node = node_bounds[(wave_from, from_cat)]
            to_node = node_bounds[(wave_to, to_cat)]

            from_height = flow_val / wave_total[wave_from] * usable_height
            to_height = flow_val / wave_total[wave_to] * usable_height

            x0 = from_node["x"] + node_width / 2
            x1 = to_node["x"] - node_width / 2
            mid_x = (x0 + x1) / 2

            y0_start = from_node["y_start"] + from_offsets[from_cat]
            y0_end = y0_start + from_height
            y1_start = to_node["y_start"] + to_offsets[to_cat]
            y1_end = y1_start + to_height

            alpha = STABLE_ALPHA if from_cat == to_cat else CHANGED_ALPHA

            verts = [
                (x0, y0_start),
                (mid_x, y0_start),
                (mid_x, y1_start),
                (x1, y1_start),
                (x1, y1_end),
                (mid_x, y1_end),
                (mid_x, y0_end),
                (x0, y0_end),
                (x0, y0_start),
            ]
            codes = [
                Path.MOVETO,
                Path.CURVE4,
                Path.CURVE4,
                Path.CURVE4,
                Path.LINETO,
                Path.CURVE4,
                Path.CURVE4,
                Path.CURVE4,
                Path.CLOSEPOLY,
            ]
            patch = mpatches.PathPatch(Path(verts, codes), facecolor=colors[from_cat], edgecolor="none", alpha=alpha)
            ax.add_patch(patch)

            from_offsets[from_cat] += from_height
            to_offsets[to_cat] += to_height


def label_color(fill):
    """Dark ink on light fills, white on dark fills (WCAG relative luminance)."""
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(fill))
    return "#1A1A17" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.2 else "white"


# Nodes with rounded corners and respondent counts
shadow_effect = [patheffects.withSimplePatchShadow(offset=(1.0, -1.0), shadow_rgbFace="#00000012")]
for wave in waves:
    for cat in categories:
        node = node_bounds[(wave, cat)]
        rect = mpatches.FancyBboxPatch(
            (node["x"] - node_width / 2, node["y_start"]),
            node_width,
            node["height"],
            boxstyle="round,pad=0.02",
            facecolor=colors[cat],
            edgecolor=PAGE_BG,
            linewidth=1.5,
            path_effects=shadow_effect,
        )
        ax.add_patch(rect)

        short_name = cat.replace("Strongly ", "Str.")[:7]
        ax.text(
            node["x"],
            node["y_start"] + node["height"] / 2,
            f"{short_name}\nn={node_values[(wave, cat)]}",
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=label_color(colors[cat]),
        )

# Wave column headers
for t_idx, wave in enumerate(waves):
    ax.text(
        x_positions[t_idx],
        total_height + 0.75,
        wave,
        ha="center",
        va="bottom",
        fontsize=9,
        fontweight="bold",
        color=INK,
    )

# Trend annotations to the right of the last wave: the middle category and the two extremes
middle, first, last = categories[len(categories) // 2], categories[0], categories[-1]
neutral_start, neutral_end = node_values[(waves[0], middle)], node_values[(waves[-1], middle)]
strong_start = node_values[(waves[0], first)] + node_values[(waves[0], last)]
strong_end = node_values[(waves[-1], first)] + node_values[(waves[-1], last)]
annotation_x = x_positions[-1] + node_width / 2 + 0.15


def node_mid(wave, cat):
    node = node_bounds[(wave, cat)]
    return node["y_start"] + node["height"] / 2


ax.annotate(
    f"{middle}: {neutral_start} → {neutral_end}  ({neutral_end - neutral_start:+,.0f})".replace("-", "−"),
    xy=(annotation_x, node_mid(waves[-1], middle)),
    fontsize=8,
    color=INK_MUTED,
    va="center",
)
ax.annotate(
    f"Strong views: {strong_start} → {strong_end}  ({strong_end - strong_start:+,.0f})".replace("-", "−"),
    xy=(annotation_x, node_mid(waves[-1], first)),
    fontsize=8,
    color=colors[first],
    va="center",
)

# Legend
legend_elements = [
    mpatches.Patch(facecolor=INK_SOFT, alpha=STABLE_ALPHA, edgecolor="none", label="Stable (same view)"),
    mpatches.Patch(facecolor=INK_SOFT, alpha=CHANGED_ALPHA, edgecolor="none", label="Changed view"),
]
for cat in categories:
    legend_elements.append(mpatches.Patch(facecolor=colors[cat], label=cat))

leg = ax.legend(
    handles=legend_elements, loc="lower left", bbox_to_anchor=(0.0, -0.02), fontsize=8, framealpha=0.92, ncol=4
)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

# Title and subtitle
title = "alluvial-opinion-flow · python · matplotlib · anyplot.ai"
title_n = len(title)
title_fontsize = max(8, round(12 * 67 / title_n)) if title_n > 67 else 12

ax.set_xlim(0.5, x_positions[-1] + 4.5)
ax.set_ylim(-1.2, total_height + 2.4)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=24, color=INK)
ax.text(
    0.5,
    1.012,
    f"{middle} stance shrinks as voter opinion on climate policy polarizes toward stronger positions",
    transform=ax.transAxes,
    ha="center",
    va="bottom",
    fontsize=8,
    fontstyle="italic",
    color=INK_MUTED,
)
ax.axis("off")

fig.subplots_adjust(left=0.02, right=0.98, bottom=0.08, top=0.88)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
