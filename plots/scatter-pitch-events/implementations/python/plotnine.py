""" anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    arrow,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_shape_manual,
    scale_size_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Pitch surface and markings (the pitch stays green in both themes)
PITCH_COLOR = "#1a6b30"
LINE_COLOR = "#ffffffcc"

# Constants
PITCH_LENGTH = 105  # FIFA pitch in meters
PITCH_WIDTH = 68
PENALTY_DEPTH = 16.5
PENALTY_WIDTH = 40.32
GOAL_AREA_DEPTH = 5.5
GOAL_AREA_WIDTH = 18.32
GOAL_WIDTH = 7.32
CIRCLE_RADIUS = 9.15
PENALTY_SPOT = 11
CORNER_RADIUS = 1.0
# Event styling by name, with a positional fallback for any other event type
EVENT_MARKERS = {"Pass": "o", "Shot": "*", "Tackle": "^", "Interception": "D"}
FALLBACK_MARKERS = ["o", "*", "^", "D", "s", "P", "X", "v"]
EVENT_SIZES = {"Pass": 4.5, "Shot": 8, "Tackle": 4.5, "Interception": 4.5}
ARROW_WIDTHS = {"Pass": 0.4, "Shot": 0.9}  # line width of the arrows, shots bolder
ARROW_HEADS = {"Pass": 0.10, "Shot": 0.18}  # arrowhead length in inches
OUTCOME_ALPHA = {"Successful": 0.92, "Unsuccessful": 0.40}

# Columns: set these to your table's column names
X = "Pitch x (m)"  # role: x
Y = "Pitch y (m)"  # role: y
EVENT_TYPE = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
X_END = "End x (m)"  # role: end_x
Y_END = "End y (m)"  # role: end_y

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
np.random.seed(42)

n_events = 120
event_types = np.random.choice(["Pass", "Shot", "Tackle", "Interception"], size=n_events, p=[0.50, 0.15, 0.20, 0.15])

x_ranges = {"Pass": (10, 95), "Shot": (65, 100), "Tackle": (15, 80), "Interception": (20, 75)}
y_ranges = {"Pass": (5, 63), "Shot": (15, 53), "Tackle": (5, 63), "Interception": (5, 63)}
success_p = {"Pass": 0.75, "Shot": 0.30, "Tackle": 0.65, "Interception": 0.70}

x_positions = np.array([np.random.uniform(*x_ranges[e]) for e in event_types])
y_positions = np.array([np.random.uniform(*y_ranges[e]) for e in event_types])
outcomes = [np.random.choice(["Successful", "Unsuccessful"], p=[success_p[e], 1 - success_p[e]]) for e in event_types]

# End positions exist for passes (forward-biased) and shots (spread across the goal mouth)
x_end = np.full(n_events, np.nan)
y_end = np.full(n_events, np.nan)
for i, evt in enumerate(event_types):
    if evt == "Pass":
        dx = np.random.uniform(5, 20) * np.random.choice([-1, 1], p=[0.15, 0.85])
        dy = np.random.uniform(-12, 12)
        x_end[i] = np.clip(x_positions[i] + dx, 0, PITCH_LENGTH)
        y_end[i] = np.clip(y_positions[i] + dy, 0, PITCH_WIDTH)
    elif evt == "Shot":
        x_end[i] = np.random.uniform(98, 105)
        y_end[i] = np.random.uniform(27, 41)

# Successful shots end on the goal line, spread evenly between the posts; unsuccessful ones stop in front of it
scored = np.array([(e == "Shot") and (o == "Successful") for e, o in zip(event_types, outcomes, strict=True)])
goal_lo, goal_hi = (PITCH_WIDTH - GOAL_WIDTH) / 2, (PITCH_WIDTH + GOAL_WIDTH) / 2
x_end[scored] = PITCH_LENGTH
y_end[scored] = np.linspace(goal_lo, goal_hi, scored.sum())

df = pd.DataFrame(
    {X: x_positions, Y: y_positions, EVENT_TYPE: event_types, OUTCOME: outcomes, X_END: x_end, Y_END: y_end}
)

# Plot: reads only df and the constants above
present = set(df[EVENT_TYPE].dropna())
types = [t for t in EVENT_MARKERS if t in present] + sorted(present - set(EVENT_MARKERS))
present_outcomes = set(df[OUTCOME].dropna())
outcome_levels = [o for o in OUTCOME_ALPHA if o in present_outcomes] + sorted(present_outcomes - set(OUTCOME_ALPHA))

color_map = {t: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, t in enumerate(types)}
shape_map = {t: EVENT_MARKERS.get(t, FALLBACK_MARKERS[i % len(FALLBACK_MARKERS)]) for i, t in enumerate(types)}
size_map = {t: EVENT_SIZES.get(t, 4.5) for t in types}
alpha_map = {o: OUTCOME_ALPHA.get(o, 0.65) for o in outcome_levels}

# Larger markers (shots) are drawn last so they stay on top
df_ordered = df.iloc[np.argsort(df[EVENT_TYPE].map(size_map).to_numpy(dtype=float), kind="stable")]

# Pitch geometry
half_length, half_width = PITCH_LENGTH / 2, PITCH_WIDTH / 2
spot_right = PITCH_LENGTH - PENALTY_SPOT

theta = np.linspace(0, 2 * np.pi, 100)
center_circle = pd.DataFrame(
    {"cx": half_length + CIRCLE_RADIUS * np.cos(theta), "cy": half_width + CIRCLE_RADIUS * np.sin(theta), "grp": 1}
)

# The arc is the part of the 9.15 m circle around the spot that lies outside the penalty area line
arc_half_angle = np.arccos((PENALTY_DEPTH - PENALTY_SPOT) / CIRCLE_RADIUS)
theta_left = np.linspace(-arc_half_angle, arc_half_angle, 50)
left_arc = pd.DataFrame(
    {
        "cx": PENALTY_SPOT + CIRCLE_RADIUS * np.cos(theta_left),
        "cy": half_width + CIRCLE_RADIUS * np.sin(theta_left),
        "grp": 2,
    }
)

theta_right = np.linspace(np.pi - arc_half_angle, np.pi + arc_half_angle, 50)
right_arc = pd.DataFrame(
    {
        "cx": spot_right + CIRCLE_RADIUS * np.cos(theta_right),
        "cy": half_width + CIRCLE_RADIUS * np.sin(theta_right),
        "grp": 3,
    }
)

# Corner arcs: (corner x, corner y, start angle) — each quarter circle curves into the pitch
corner_arcs = pd.concat(
    [
        pd.DataFrame(
            {
                "cx": cx + CORNER_RADIUS * np.cos(start + np.linspace(0, np.pi / 2, 20)),
                "cy": cy + CORNER_RADIUS * np.sin(start + np.linspace(0, np.pi / 2, 20)),
                "grp": 4 + k,
            }
        )
        for k, (cx, cy, start) in enumerate(
            [(0, 0, 0), (0, PITCH_WIDTH, -np.pi / 2), (PITCH_LENGTH, 0, np.pi / 2), (PITCH_LENGTH, PITCH_WIDTH, np.pi)]
        )
    ],
    ignore_index=True,
)
all_curves = pd.concat([center_circle, left_arc, right_arc, corner_arcs], ignore_index=True)

lw = 0.7
pen_lo, pen_hi = half_width - PENALTY_WIDTH / 2, half_width + PENALTY_WIDTH / 2
ga_lo, ga_hi = half_width - GOAL_AREA_WIDTH / 2, half_width + GOAL_AREA_WIDTH / 2
post_lo, post_hi = half_width - GOAL_WIDTH / 2, half_width + GOAL_WIDTH / 2
pad_x, pad_y = 2.5, 2  # empty canvas around the pitch

# Title — fontsize shrinks for long titles
title = "scatter-pitch-events · python · plotnine · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

plot = (
    ggplot(df_ordered, aes(x=X, y=Y, color=EVENT_TYPE, shape=EVENT_TYPE, alpha=OUTCOME, size=EVENT_TYPE))
    # Pitch background — extended to fill canvas edges
    + annotate(
        "rect",
        xmin=-pad_x,
        xmax=PITCH_LENGTH + pad_x,
        ymin=-pad_y,
        ymax=PITCH_WIDTH + pad_y,
        fill=PITCH_COLOR,
        color=PITCH_COLOR,
    )
    # Subtle grass stripe effect
    + annotate("rect", xmin=0, xmax=PITCH_LENGTH, ymin=0, ymax=PITCH_WIDTH, fill="#1e7535", alpha=0.3, color="none")
    # Pitch outline
    + annotate("rect", xmin=0, xmax=PITCH_LENGTH, ymin=0, ymax=PITCH_WIDTH, fill="none", color=LINE_COLOR, size=lw)
    # Halfway line
    + annotate("segment", x=half_length, xend=half_length, y=0, yend=PITCH_WIDTH, color=LINE_COLOR, size=lw)
    # Center spot
    + annotate("point", x=half_length, y=half_width, color=LINE_COLOR, size=1.8, shape="o", fill=LINE_COLOR)
    # Penalty areas
    + annotate("rect", xmin=0, xmax=PENALTY_DEPTH, ymin=pen_lo, ymax=pen_hi, fill="none", color=LINE_COLOR, size=lw)
    + annotate(
        "rect",
        xmin=PITCH_LENGTH - PENALTY_DEPTH,
        xmax=PITCH_LENGTH,
        ymin=pen_lo,
        ymax=pen_hi,
        fill="none",
        color=LINE_COLOR,
        size=lw,
    )
    # Goal areas
    + annotate("rect", xmin=0, xmax=GOAL_AREA_DEPTH, ymin=ga_lo, ymax=ga_hi, fill="none", color=LINE_COLOR, size=lw)
    + annotate(
        "rect",
        xmin=PITCH_LENGTH - GOAL_AREA_DEPTH,
        xmax=PITCH_LENGTH,
        ymin=ga_lo,
        ymax=ga_hi,
        fill="none",
        color=LINE_COLOR,
        size=lw,
    )
    # Penalty spots
    + annotate("point", x=PENALTY_SPOT, y=half_width, color=LINE_COLOR, size=1.2, shape="o", fill=LINE_COLOR)
    + annotate("point", x=spot_right, y=half_width, color=LINE_COLOR, size=1.2, shape="o", fill=LINE_COLOR)
    # Left goal posts
    + annotate("segment", x=-2, xend=-2, y=post_lo, yend=post_hi, color="#ffffff", size=1.5)
    + annotate("segment", x=-2, xend=0, y=post_lo, yend=post_lo, color="#ffffff", size=0.5)
    + annotate("segment", x=-2, xend=0, y=post_hi, yend=post_hi, color="#ffffff", size=0.5)
    # Right goal posts
    + annotate("segment", x=PITCH_LENGTH + 2, xend=PITCH_LENGTH + 2, y=post_lo, yend=post_hi, color="#ffffff", size=1.5)
    + annotate("segment", x=PITCH_LENGTH, xend=PITCH_LENGTH + 2, y=post_lo, yend=post_lo, color="#ffffff", size=0.5)
    + annotate("segment", x=PITCH_LENGTH, xend=PITCH_LENGTH + 2, y=post_hi, yend=post_hi, color="#ffffff", size=0.5)
    # Curves: center circle, penalty arcs, corner arcs
    + geom_path(data=all_curves, mapping=aes(x="cx", y="cy", group="grp"), color=LINE_COLOR, size=lw, inherit_aes=False)
)

# Arrows for every event that has an end position, one layer per event type
for t in types:
    arrows = df[(df[EVENT_TYPE] == t) & df[X_END].notna() & df[Y_END].notna()]
    if len(arrows):
        plot += geom_segment(
            data=arrows,
            mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END, alpha=OUTCOME),
            color=color_map[t],
            size=ARROW_WIDTHS.get(t, 0.5),
            arrow=arrow(length=ARROW_HEADS.get(t, 0.12), type="open"),
            inherit_aes=False,
            show_legend=False,
        )

plot = (
    plot
    # All event markers — size driven by scale_size_manual
    + geom_point(stroke=0.4)
    + scale_color_manual(values=color_map, limits=types)
    + scale_shape_manual(values=shape_map, limits=types)
    + scale_alpha_manual(values=alpha_map, limits=outcome_levels)
    + scale_size_manual(values=size_map, limits=types)
    + scale_x_continuous(limits=(-pad_x, PITCH_LENGTH + pad_x), breaks=[])
    + scale_y_continuous(limits=(-pad_y, PITCH_WIDTH + pad_y), breaks=[])
    + coord_fixed(ratio=1)
    + labs(title=title, subtitle=f"{len(df)} match events: passes, shots, tackles & interceptions")
    + guides(
        color=guide_legend(override_aes={"size": 5}),
        alpha=guide_legend(
            override_aes={"size": 5, "shape": "o", "color": INK_SOFT, "alpha": list(alpha_map.values())}
        ),
    )
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=title_fontsize, weight="bold", color=INK, margin={"b": 4}),
        plot_subtitle=element_text(size=9, color=INK_SOFT, style="italic", margin={"b": 2}),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        panel_border=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_box_margin=0,
        legend_box_spacing=0.05,
        legend_margin=6,
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        plot_margin=0.01,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
