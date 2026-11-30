"""anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-05-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_rect,
    geom_ribbon,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens — Imprint palette chrome, theme-adaptive
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic colors for sentiment categories: positive → green, leaning positive → blue,
# neutral → theme-adaptive muted, negative → ochre and red; other categories fall back to the palette
SEMANTIC = {
    "Strongly Agree": IMPRINT_PALETTE[0],
    "Agree": IMPRINT_PALETTE[2],
    "Neutral": INK_MUTED,
    "Disagree": IMPRINT_PALETTE[3],
    "Strongly Disagree": IMPRINT_PALETTE[4],
}
STACK_HEIGHT = 0.82  # share of the panel height that the respondents of one wave fill
NODE_WIDTH = 0.025
NODE_GAP = 0.015
MIN_LABEL_HEIGHT = 0.03  # blocks shorter than this carry no count inside

# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
NEXT_WAVE = "Next wave"  # role: extra
SOURCE = "Opinion in wave"  # role: source_category
TARGET = "Opinion in next wave"  # role: target_category
RESPONDENTS = "Respondents"  # role: flow_count

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# One row per transition between neighbouring waves: 1000 respondents tracked across 4 quarterly waves
# (climate policy survey). Each wave's outflows equal its category totals, so the stacks balance.
flows_q1_q2 = [
    ("Strongly Agree", "Strongly Agree", 110),
    ("Strongly Agree", "Agree", 8),
    ("Strongly Agree", "Neutral", 2),
    ("Agree", "Strongly Agree", 25),
    ("Agree", "Agree", 195),
    ("Agree", "Neutral", 20),
    ("Agree", "Disagree", 10),
    ("Neutral", "Strongly Agree", 10),
    ("Neutral", "Agree", 45),
    ("Neutral", "Neutral", 170),
    ("Neutral", "Disagree", 40),
    ("Neutral", "Strongly Disagree", 15),
    ("Disagree", "Agree", 8),
    ("Disagree", "Neutral", 18),
    ("Disagree", "Disagree", 170),
    ("Disagree", "Strongly Disagree", 24),
    ("Strongly Disagree", "Neutral", 5),
    ("Strongly Disagree", "Disagree", 10),
    ("Strongly Disagree", "Strongly Disagree", 115),
]
flows_q2_q3 = [
    ("Strongly Agree", "Strongly Agree", 135),
    ("Strongly Agree", "Agree", 10),
    ("Agree", "Strongly Agree", 30),
    ("Agree", "Agree", 205),
    ("Agree", "Neutral", 15),
    ("Agree", "Disagree", 6),
    ("Neutral", "Strongly Agree", 8),
    ("Neutral", "Agree", 35),
    ("Neutral", "Neutral", 130),
    ("Neutral", "Disagree", 32),
    ("Neutral", "Strongly Disagree", 10),
    ("Disagree", "Agree", 5),
    ("Disagree", "Neutral", 12),
    ("Disagree", "Disagree", 185),
    ("Disagree", "Strongly Disagree", 28),
    ("Strongly Disagree", "Neutral", 3),
    ("Strongly Disagree", "Disagree", 8),
    ("Strongly Disagree", "Strongly Disagree", 143),
]
flows_q3_q4 = [
    ("Strongly Agree", "Strongly Agree", 165),
    ("Strongly Agree", "Agree", 8),
    ("Agree", "Strongly Agree", 35),
    ("Agree", "Agree", 203),
    ("Agree", "Neutral", 12),
    ("Agree", "Disagree", 5),
    ("Neutral", "Strongly Agree", 5),
    ("Neutral", "Agree", 23),
    ("Neutral", "Neutral", 100),
    ("Neutral", "Disagree", 25),
    ("Neutral", "Strongly Disagree", 7),
    ("Disagree", "Agree", 4),
    ("Disagree", "Neutral", 8),
    ("Disagree", "Disagree", 185),
    ("Disagree", "Strongly Disagree", 34),
    ("Strongly Disagree", "Neutral", 2),
    ("Strongly Disagree", "Disagree", 5),
    ("Strongly Disagree", "Strongly Disagree", 174),
]
wave_names = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"]
rows = []
for k, transitions in enumerate([flows_q1_q2, flows_q2_q3, flows_q3_q4]):
    for source, target, count in transitions:
        rows.append((wave_names[k], wave_names[k + 1], source, target, count))
df = pd.DataFrame(rows, columns=[WAVE, NEXT_WAVE, SOURCE, TARGET, RESPONDENTS])

# Plot: reads only df and the constants above
waves = list(pd.unique(pd.concat([df[WAVE], df[NEXT_WAVE]])))
categories = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]])))
category_colors = {
    cat: SEMANTIC.get(cat, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, cat in enumerate(categories)
}
# Count labels sit on the blocks: white on dark colors, page color on light ones (the muted block of the dark theme)
label_colors = {
    cat: PAGE_BG if np.mean([int(color[i : i + 2], 16) for i in (1, 3, 5)]) > 150 else "white"
    for cat, color in category_colors.items()
}

# Respondents per category and wave: the first wave from its outflows, later waves from their inflows
wave_totals = [df[df[WAVE] == waves[0]].groupby(SOURCE)[RESPONDENTS].sum().reindex(categories, fill_value=0)]
for wave in waves[1:]:
    wave_totals.append(df[df[NEXT_WAVE] == wave].groupby(TARGET)[RESPONDENTS].sum().reindex(categories, fill_value=0))
total_respondents = wave_totals[0].sum()

# Layout: wave columns across the panel, category blocks stacked in the data's order
x_positions = np.linspace(0.10, 0.90, len(waves))
node_positions = []
for wave_idx, totals in enumerate(wave_totals):
    positions = {}
    y_offset = 0.06
    for cat in categories:
        height = totals[cat] / total_respondents * STACK_HEIGHT
        positions[cat] = {"y0": y_offset, "y1": y_offset + height, "x": x_positions[wave_idx]}
        y_offset += height + NODE_GAP
    node_positions.append(positions)

# Flow ribbons via smooth hermite interpolation
ribbon_data = []
n_points = 40

for wave_idx, wave in enumerate(waves[:-1]):
    src_positions = node_positions[wave_idx]
    tgt_positions = node_positions[wave_idx + 1]
    x_left = x_positions[wave_idx] + NODE_WIDTH / 2
    x_right = x_positions[wave_idx + 1] - NODE_WIDTH / 2
    src_offsets = dict.fromkeys(categories, 0.0)
    tgt_offsets = dict.fromkeys(categories, 0.0)

    for from_cat, to_cat, val in df.loc[df[WAVE] == wave, [SOURCE, TARGET, RESPONDENTS]].itertuples(index=False):
        flow_height = val / total_respondents * STACK_HEIGHT
        is_stable = from_cat == to_cat

        src_y0 = src_positions[from_cat]["y0"] + src_offsets[from_cat]
        src_y1 = src_y0 + flow_height
        src_offsets[from_cat] += flow_height

        tgt_y0 = tgt_positions[to_cat]["y0"] + tgt_offsets[to_cat]
        tgt_y1 = tgt_y0 + flow_height
        tgt_offsets[to_cat] += flow_height

        flow_id = f"w{wave_idx}_{from_cat}_{to_cat}"
        stability = "stable" if is_stable else "changed"

        for i in range(n_points + 1):
            t = i / n_points
            x = x_left + t * (x_right - x_left)
            ease = t * t * (3 - 2 * t)
            ymin_val = src_y0 + ease * (tgt_y0 - src_y0)
            ymax_val = src_y1 + ease * (tgt_y1 - src_y1)
            ribbon_data.append(
                {
                    "x": x,
                    "ymin": ymin_val,
                    "ymax": ymax_val,
                    "flow_id": flow_id,
                    "category": from_cat,
                    "stability": stability,
                    "from_cat": from_cat,
                    "to_cat": to_cat,
                    "count": str(val),
                }
            )

df_ribbons = pd.DataFrame(ribbon_data)
df_stable = df_ribbons[df_ribbons["stability"] == "stable"]
df_changed = df_ribbons[df_ribbons["stability"] == "changed"]

# Node rectangles
node_rects = []
for wave_idx, positions in enumerate(node_positions):
    for cat in categories:
        pos = positions[cat]
        node_rects.append(
            {
                "xmin": pos["x"] - NODE_WIDTH / 2,
                "xmax": pos["x"] + NODE_WIDTH / 2,
                "ymin": pos["y0"],
                "ymax": pos["y1"],
                "category": cat,
                "wave": waves[wave_idx],
                "count": str(wave_totals[wave_idx][cat]),
            }
        )

df_nodes = pd.DataFrame(node_rects)

# Labels
label_rows = []

for i, wave in enumerate(waves):
    label_rows.append({"x": x_positions[i], "y": 0.97, "label": wave, "type": "header", "tone": INK})

for cat in categories:
    pos = node_positions[0][cat]
    label_rows.append(
        {
            "x": x_positions[0] - NODE_WIDTH - 0.015,
            "y": (pos["y0"] + pos["y1"]) / 2,
            "label": f"{cat}\n({int(wave_totals[0][cat])})",
            "type": "left_label",
            "tone": INK_SOFT,
        }
    )

for cat in categories:
    pos = node_positions[-1][cat]
    count = wave_totals[-1][cat]
    change = count - wave_totals[0][cat]
    change_str = f", {int(change):+d}" if change else ""
    label_rows.append(
        {
            "x": x_positions[-1] + NODE_WIDTH + 0.015,
            "y": (pos["y0"] + pos["y1"]) / 2,
            "label": f"{cat}\n({count}{change_str})",
            "type": "right_label",
            "tone": INK_SOFT,
        }
    )

for wave_idx in range(1, len(waves) - 1):
    for cat in categories:
        pos = node_positions[wave_idx][cat]
        if pos["y1"] - pos["y0"] > MIN_LABEL_HEIGHT:
            label_rows.append(
                {
                    "x": x_positions[wave_idx],
                    "y": (pos["y0"] + pos["y1"]) / 2,
                    "label": str(wave_totals[wave_idx][cat]),
                    "type": "node_count",
                    "tone": label_colors[cat],
                }
            )

df_labels = pd.DataFrame(label_rows)

# Subtitle: the category that lost the most respondents between the first and the last wave
net_change = wave_totals[-1] - wave_totals[0]
biggest_loss = net_change.idxmin()
subtitle = (
    f"Survey trend: {biggest_loss.lower()} stance declines "
    f"{wave_totals[0][biggest_loss]}→{wave_totals[-1][biggest_loss]} as opinions polarize"
)

# Title with length-scaled fontsize (default 16px for scale-based libs)
title = "alluvial-opinion-flow · python · letsplot · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_size = max(11, round(16 * ratio))

plot = (
    ggplot()
    + geom_ribbon(
        aes(x="x", ymin="ymin", ymax="ymax", group="flow_id", fill="category"),
        data=df_changed,
        alpha=0.45,
        color=PAGE_BG,
        size=0.05,
        tooltips=layer_tooltips().line("@from_cat -> @to_cat").line("@count respondents (changed)"),
    )
    + geom_ribbon(
        aes(x="x", ymin="ymin", ymax="ymax", group="flow_id", fill="category"),
        data=df_stable,
        alpha=0.6,
        color=PAGE_BG,
        size=0.05,
        tooltips=layer_tooltips().line("@from_cat (stable)").line("@count respondents"),
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="category"),
        data=df_nodes,
        color=INK,
        size=0.8,
        tooltips=layer_tooltips().line("@category").line("Wave: @wave").line("Count: @count"),
    )
    + geom_text(
        aes(x="x", y="y", label="label", color="tone"),
        data=df_labels[df_labels["type"] == "header"],
        size=5.5,
        fontface="bold",
    )
    + geom_text(
        aes(x="x", y="y", label="label", color="tone"),
        data=df_labels[df_labels["type"] == "left_label"],
        size=4.2,
        hjust=1,
    )
    + geom_text(
        aes(x="x", y="y", label="label", color="tone"),
        data=df_labels[df_labels["type"] == "right_label"],
        size=4.2,
        hjust=0,
    )
    + geom_text(
        aes(x="x", y="y", label="label", color="tone"),
        data=df_labels[df_labels["type"] == "node_count"],
        size=4.0,
        fontface="bold",
    )
    + scale_fill_manual(values=category_colors)
    + scale_color_identity()
    + labs(title=title, subtitle=subtitle)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=title_size, face="bold", color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        legend_position="none",
    )
    + scale_x_continuous(limits=[-0.13, 1.13])
    + scale_y_continuous(limits=[-0.02, 1.04])
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
