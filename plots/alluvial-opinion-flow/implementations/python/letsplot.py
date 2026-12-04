""" anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os
from itertools import pairwise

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
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens — Imprint palette chrome, theme-adaptive
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the Likert levels below take steps of the diverging marks ramp instead
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Ordered levels: Imprint diverging marks ramp, matte red pole -> grey midpoint -> brand green pole
DIV_MID_MARKS = "#6B6A63" if THEME == "light" else "#686762"
LIKERT_STOPS = [(0.0, "#AE3030"), (0.5, DIV_MID_MARKS), (1.0, "#009E73")]
ALPHA_BY_KIND = {"counter flow": 0.3, "stable": 0.6, "net flow": 0.9}  # drawn in this order, strongest on top
NODE_WIDTH = 0.04  # block width in layout units
NODE_GAP = 0.015  # vertical gap between blocks
STACK_HEIGHT = 0.82  # share of the panel height a full wave stack occupies


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
NEXT_WAVE = "Next wave"  # role: extra
SOURCE = "Source opinion"  # role: source_category
TARGET = "Target opinion"  # role: target_category
RESPONDENTS = "Respondents"  # role: flow_count

# Data: replace this block with your own flow table, for example df = pd.read_csv("flows.csv")
# 1000 respondents tracked across 4 quarterly waves (climate policy survey), one row per transition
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
for k, wave_flows in enumerate([flows_q1_q2, flows_q2_q3, flows_q3_q4]):
    for source, target, count in wave_flows:
        rows.append((wave_names[k], wave_names[k + 1], source, target, count))
df = pd.DataFrame(rows, columns=[WAVE, NEXT_WAVE, SOURCE, TARGET, RESPONDENTS])

# Plot: reads only df and the constants above
waves = list(dict.fromkeys(df[WAVE])) + [df[NEXT_WAVE].iloc[-1]]
categories = list(dict.fromkeys(pd.concat([df[SOURCE], df[TARGET]])))  # data order, bottom to top
n_cat = len(categories)
category_colors = {cat: ramp_color(LIKERT_STOPS, i / max(n_cat - 1, 1)) for i, cat in enumerate(categories[::-1])}
x_positions = [0.10 + 0.80 * k / (len(waves) - 1) for k in range(len(waves))]

# Respondents per category and wave: outflow of the first wave, inflow of every later wave
wave_totals = [df[df[WAVE] == waves[0]].groupby(SOURCE)[RESPONDENTS].sum().to_dict()]
for wave in waves[:-1]:
    wave_totals.append(df[df[WAVE] == wave].groupby(TARGET)[RESPONDENTS].sum().to_dict())
total_respondents = sum(wave_totals[0].values())

# Block positions, stacked bottom to top in data order
node_positions = []
for k, totals in enumerate(wave_totals):
    positions = {}
    y_offset = 0.06
    for cat in categories:
        height = totals.get(cat, 0) / total_respondents * STACK_HEIGHT
        positions[cat] = {"y0": y_offset, "y1": y_offset + height, "x": x_positions[k]}
        y_offset += height + NODE_GAP
    node_positions.append(positions)

# Flow ribbons: smoothstep curves; a changing flow is a net flow when it beats its counterflow
ribbon_data = []
n_points = 40
for k, wave in enumerate(waves[:-1]):
    wave_df = df[df[WAVE] == wave]
    volume = {(s, t): v for s, t, v in zip(wave_df[SOURCE], wave_df[TARGET], wave_df[RESPONDENTS], strict=True)}
    x_left = x_positions[k] + NODE_WIDTH / 2
    x_right = x_positions[k + 1] - NODE_WIDTH / 2
    src_offsets = dict.fromkeys(categories, 0.0)
    tgt_offsets = dict.fromkeys(categories, 0.0)

    for from_cat, to_cat, val in zip(wave_df[SOURCE], wave_df[TARGET], wave_df[RESPONDENTS], strict=True):
        flow_height = val / total_respondents * STACK_HEIGHT
        src_y0 = node_positions[k][from_cat]["y0"] + src_offsets[from_cat]
        src_offsets[from_cat] += flow_height
        tgt_y0 = node_positions[k + 1][to_cat]["y0"] + tgt_offsets[to_cat]
        tgt_offsets[to_cat] += flow_height

        if from_cat == to_cat:
            kind = "stable"
        elif val >= volume.get((to_cat, from_cat), 0):
            kind = "net flow"
        else:
            kind = "counter flow"

        for i in range(n_points + 1):
            t = i / n_points
            ease = t * t * (3 - 2 * t)
            ribbon_data.append(
                {
                    "x": x_left + t * (x_right - x_left),
                    "ymin": src_y0 + ease * (tgt_y0 - src_y0),
                    "ymax": src_y0 + flow_height + ease * (tgt_y0 - src_y0),
                    "flow_id": f"w{k}_{from_cat}_{to_cat}",
                    "category": from_cat,
                    "kind": kind,
                    "from_cat": from_cat,
                    "to_cat": to_cat,
                    "count": str(val),
                }
            )
df_ribbons = pd.DataFrame(ribbon_data)

# Block rectangles
node_rects = []
for k, positions in enumerate(node_positions):
    for cat in categories:
        pos = positions[cat]
        node_rects.append(
            {
                "xmin": pos["x"] - NODE_WIDTH / 2,
                "xmax": pos["x"] + NODE_WIDTH / 2,
                "ymin": pos["y0"],
                "ymax": pos["y1"],
                "category": cat,
                "wave": waves[k],
                "count": str(wave_totals[k].get(cat, 0)),
            }
        )
df_nodes = pd.DataFrame(node_rects)

# Labels: wave headers, outer-column names with counts and net change, counts inside the middle blocks
label_rows = [{"x": x, "y": 0.97, "label": wave, "type": "header"} for x, wave in zip(x_positions, waves, strict=True)]
for cat in categories:
    pos = node_positions[0][cat]
    label_rows.append(
        {
            "x": x_positions[0] - NODE_WIDTH / 2 - 0.02,
            "y": (pos["y0"] + pos["y1"]) / 2,
            "label": f"{cat}\n({wave_totals[0].get(cat, 0)})",
            "type": "left_label",
        }
    )
    pos = node_positions[-1][cat]
    count = wave_totals[-1].get(cat, 0)
    change = count - wave_totals[0].get(cat, 0)
    change_str = f", {change:+g}" if change else ""
    label_rows.append(
        {
            "x": x_positions[-1] + NODE_WIDTH / 2 + 0.02,
            "y": (pos["y0"] + pos["y1"]) / 2,
            "label": f"{cat}\n({count}{change_str})",
            "type": "right_label",
        }
    )
for k in range(1, len(waves) - 1):
    for cat in categories:
        pos = node_positions[k][cat]
        if pos["y1"] - pos["y0"] > 0.03:
            label_rows.append(
                {
                    "x": pos["x"],
                    "y": (pos["y0"] + pos["y1"]) / 2,
                    "label": str(wave_totals[k].get(cat, 0)),
                    "type": "node_count",
                }
            )
label_kinds = ("header", "left_label", "right_label", "node_count")
labels = {
    kind: pd.DataFrame([r for r in label_rows if r["type"] == kind], columns=list(label_rows[0]))
    for kind in label_kinds
}

# Subtitle from the data: the category with the largest net loss between the first and last wave
net_change = {cat: wave_totals[-1].get(cat, 0) - wave_totals[0].get(cat, 0) for cat in categories}
loser = min(net_change, key=net_change.get)
subtitle = (
    f"Net shift: {loser} falls {wave_totals[0].get(loser, 0)}→{wave_totals[-1].get(loser, 0)}; "
    "the strongest net flow in each wave is drawn boldest"
)

# Title with length-scaled fontsize (default 16px for scale-based libs)
title = "alluvial-opinion-flow · python · letsplot · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_size = max(11, round(16 * ratio))

plot = ggplot()
for kind, alpha in ALPHA_BY_KIND.items():
    plot += geom_ribbon(
        aes(x="x", ymin="ymin", ymax="ymax", group="flow_id", fill="category"),
        data=df_ribbons[df_ribbons["kind"] == kind],
        alpha=alpha,
        color=PAGE_BG,
        size=0.05,
        tooltips=layer_tooltips().line("@from_cat -> @to_cat").line(f"@count respondents ({kind})"),
    )
plot = (
    plot
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="category"),
        data=df_nodes,
        color=INK,
        size=0.8,
        tooltips=layer_tooltips().line("@category").line("Wave: @wave").line("Count: @count"),
    )
    + geom_text(aes(x="x", y="y", label="label"), data=labels["header"], size=5.5, fontface="bold", color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=labels["left_label"], size=3.6, hjust=1, color=INK_SOFT)
    + geom_text(aes(x="x", y="y", label="label"), data=labels["right_label"], size=3.6, hjust=0, color=INK_SOFT)
    + geom_text(aes(x="x", y="y", label="label"), data=labels["node_count"], size=3.2, color="white", fontface="bold")
    + scale_fill_manual(values=category_colors)
    + labs(title=title, subtitle=subtitle)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=title_size, face="bold", color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        legend_position="none",
    )
    + scale_x_continuous(limits=[x_positions[0] - 0.18, x_positions[-1] + 0.18])
    + scale_y_continuous(limits=[0.0, 1.02])
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
