""" anyplot.ai
chord-basic: Basic Chord Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort. First series ALWAYS #009E73.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "From subject"  # role: source
TARGET = "To subject"  # role: target
VALUE = "Students (thousand)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
rows = [
    ("Engineering", "Economics", 45),
    ("Engineering", "History", 38),
    ("Engineering", "Biology", 12),
    ("Engineering", "Music", 16),
    ("Economics", "History", 28),
    ("Economics", "Engineering", 22),
    ("Economics", "Biology", 15),
    ("Economics", "Geology", 10),
    ("Biology", "Economics", 35),
    ("Biology", "Engineering", 18),
    ("Biology", "History", 8),
    ("History", "Economics", 20),
    ("History", "Engineering", 15),
    ("History", "Geology", 12),
    ("Geology", "History", 25),
    ("Geology", "Economics", 18),
    ("Music", "Engineering", 14),
    ("Music", "Economics", 8),
]
df = pd.DataFrame(rows, columns=[SOURCE, TARGET, VALUE])

# Plot: reads only df and the constants above
flows = list(zip(df[SOURCE], df[TARGET], df[VALUE], strict=True))

# Entities in order of first appearance; the first (Engineering) gets Imprint brand green #009E73
entities = list(dict.fromkeys(list(df[SOURCE]) + list(df[TARGET])))
colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(entities))]

# Calculate total flow for each entity (in + out)
entity_totals = dict.fromkeys(entities, 0)
for src, tgt, val in flows:
    entity_totals[src] += val
    entity_totals[tgt] += val

# Angular layout: proportional arc sizes with gaps
total_flow = sum(entity_totals.values())
gap_angle = 0.07
total_gap = gap_angle * len(entities)
available_angle = 2 * math.pi - total_gap

entity_arcs = {}
current_angle = math.pi / 2  # Start from top for better visual balance
for entity in entities:
    arc_size = (entity_totals[entity] / total_flow) * available_angle
    entity_arcs[entity] = {"start": current_angle, "end": current_angle + arc_size, "mid": current_angle + arc_size / 2}
    current_angle += arc_size + gap_angle

# Track offsets within each entity arc for chord placement
entity_offsets = {e: entity_arcs[e]["start"] for e in entities}

# Radius configuration
outer_radius = 1.0
inner_radius = 0.93
chord_radius = 0.91

# Build outer arc segments (the ring)
arc_data = []
n_arc_points = 80
for entity in entities:
    arc = entity_arcs[entity]
    angles = np.linspace(arc["start"], arc["end"], n_arc_points)
    for angle in angles:
        arc_data.append(
            {
                "x": outer_radius * np.cos(angle),
                "y": outer_radius * np.sin(angle),
                "entity": entity,
                "arc_id": f"{entity}_arc",
            }
        )
    for angle in reversed(angles):
        arc_data.append(
            {
                "x": inner_radius * np.cos(angle),
                "y": inner_radius * np.sin(angle),
                "entity": entity,
                "arc_id": f"{entity}_arc",
            }
        )

arc_df = pd.DataFrame(arc_data)

# Build chord polygons
chord_data = []
chord_id = 0
bezier_t = np.linspace(0, 1, 50)[1:-1]


def ring(angle):
    return chord_radius * np.cos(angle), chord_radius * np.sin(angle)


def curve(a_from, a_to):
    # Quadratic Bezier pulled toward the circle center
    x0, y0 = ring(a_from)
    x1, y1 = ring(a_to)
    return (1 - bezier_t) ** 2 * x0 + bezier_t**2 * x1, (1 - bezier_t) ** 2 * y0 + bezier_t**2 * y1


for src, tgt, val in flows:
    src_width = (val / total_flow) * available_angle
    tgt_width = (val / total_flow) * available_angle

    # Each end takes the next free slice of its entity's arc; the slices exactly fill the arc
    src_start = entity_offsets[src]
    src_end = src_start + src_width
    entity_offsets[src] = src_end

    tgt_start = entity_offsets[tgt]
    tgt_end = tgt_start + tgt_width
    entity_offsets[tgt] = tgt_end

    src_angles = np.linspace(src_start, src_end, 12)
    tgt_angles = np.linspace(tgt_start, tgt_end, 12)

    # One closed ribbon: source arc, curve to the target arc, target arc, curve back
    sx, sy = ring(src_angles)
    tx, ty = ring(tgt_angles)
    c1x, c1y = curve(src_end, tgt_start)
    c2x, c2y = curve(tgt_end, src_start)
    polygon_x = np.concatenate([sx, c1x, tx, c2x])
    polygon_y = np.concatenate([sy, c1y, ty, c2y])

    for x, y in zip(polygon_x, polygon_y, strict=True):
        chord_data.append({"x": x, "y": y, "chord_id": f"chord_{chord_id}", "source": src, "target": tgt, "value": val})
    chord_id += 1

chord_df = pd.DataFrame(chord_data)

# Entity labels with adaptive positioning to avoid crowding near small arcs
label_data = []
for entity in entities:
    arc = entity_arcs[entity]
    mid_angle = arc["mid"]
    arc_size = arc["end"] - arc["start"]
    label_radius = 1.12 + max(0, 0.12 * (1.0 - arc_size / 0.7))
    cos_a, sin_a = np.cos(mid_angle), np.sin(mid_angle)
    label_data.append(
        {
            "x": label_radius * cos_a,
            "y": label_radius * sin_a,
            "label": entity.replace(" ", "\n"),
            "hjust": 0.0 if cos_a > 0.3 else (1.0 if cos_a < -0.3 else 0.5),
            "vjust": 0.0 if sin_a > 0.3 else (1.0 if sin_a < -0.3 else 0.5),
        }
    )

label_df = pd.DataFrame(label_data)

# Tick marks connecting arcs to labels (visual refinement)
tick_data = []
for entity in entities:
    arc = entity_arcs[entity]
    mid_angle = arc["mid"]
    tick_data.append(
        {
            "x": outer_radius * np.cos(mid_angle),
            "y": outer_radius * np.sin(mid_angle),
            "xend": 1.09 * np.cos(mid_angle),
            "yend": 1.09 * np.sin(mid_angle),
        }
    )

tick_df = pd.DataFrame(tick_data)

# Build the plot
plot = (
    ggplot()
    # Chords: one shared opacity, so width alone shows the flow
    + geom_polygon(
        aes(x="x", y="y", group="chord_id", fill="source"),
        data=chord_df,
        alpha=0.65,
        color=PAGE_BG,
        size=0.2,
        tooltips=layer_tooltips().line("@source → @target").line(f"{VALUE}|@value"),
    )
    # Outer arc segments (the entity ring)
    + geom_polygon(aes(x="x", y="y", group="arc_id", fill="entity"), data=arc_df, alpha=0.95, color=PAGE_BG, size=0.5)
    # Tick marks from arcs to labels
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=tick_df, color=INK_SOFT, size=0.6)
    # Entity labels
    + geom_text(
        aes(x="x", y="y", label="label", hjust="hjust", vjust="vjust"),
        data=label_df,
        size=8,
        color=INK,
        fontface="bold",
    )
    # Scales and coordinates
    + scale_fill_manual(values=colors, name="Subject")
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-1.55, 1.55))
    + scale_y_continuous(limits=(-1.55, 1.55))
    + labs(title="chord-basic · python · letsplot · anyplot.ai", caption="Width proportional to the number of students")
    + ggsize(600, 600)
    + theme_void()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_caption=element_text(size=8, color=INK_MUTED, face="italic"),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=10, face="bold", color=INK, margin=[0, 12, 0, 0]),
        legend_position=[0.5, 0.03],
        legend_justification=[0.5, 0.0],
        legend_direction="horizontal",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG, size=0),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG, size=0),
        plot_margin=[24, 16, 12, 16],
    )
)

# Fixed aspect leaves transparent strips: a one-panel grid paints the whole canvas with the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG (square: ggsize 600 × scale 4 = 2400×2400 px)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Save interactive HTML export
ggsave(plot, f"plot-{THEME}.html", path=".")
