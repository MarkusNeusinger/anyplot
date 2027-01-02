""" anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_alpha_identity,
    scale_color_identity,
    scale_fill_identity,
    scale_shape_identity,
    scale_size_identity,
    theme,
    theme_void,
    xlim,
    ylim,
)


LetsPlot.setup_html()

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Pitch color is data context: it stays constant across themes
PITCH_GREEN = "#1A5C2A"  # darker forest green keeps #009E73 markers visually distinct
PITCH_LINE = "#FFFFFF"

# Imprint palette (canonical order): one position per event type
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the FIFA pitch and the event vocabulary hold for any match data
PITCH_LENGTH, PITCH_WIDTH = 105.0, 68.0  # meters
EVENT_ORDER = ["Pass", "Shot", "Tackle", "Interception"]  # palette position follows this order
MARKER_SHAPES = [21, 23, 24, 22, 25, 21, 23, 24]  # circle, diamond, triangle, square, ...
SUCCESS = "Successful"  # outcome value drawn as a filled, opaque marker
ARROW_EVENTS = ["Pass", "Shot"]  # events drawn with a direction arrow
EMPHASIS_EVENT = "Shot"  # drawn larger for tactical emphasis
GOAL_HALF = 3.66  # half the distance between the posts, meters

# Columns: set these to your table's column names
X = "x"  # role: x
Y = "y"  # role: y
EVENT_TYPE = "event_type"  # role: event_type
OUTCOME = "outcome"  # role: outcome
END_X = "end_x"  # role: end_x
END_Y = "end_y"  # role: end_y

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
np.random.seed(42)
n_events = 100
event_types = np.random.choice(["Pass", "Shot", "Tackle", "Interception"], size=n_events, p=[0.45, 0.15, 0.22, 0.18])
success_rates = {"Pass": 0.78, "Shot": 0.30, "Tackle": 0.60, "Interception": 0.70}
outcomes = [
    np.random.choice(["Successful", "Unsuccessful"], p=[success_rates[et], 1 - success_rates[et]]) for et in event_types
]

x_pos, y_pos, x_end, y_end = [], [], [], []
for et in event_types:
    if et == "Pass":
        x = np.random.uniform(10, 95)
        y = np.random.uniform(5, 63)
        dx = np.random.uniform(5, 25) * np.random.choice([-1, 1], p=[0.2, 0.8])
        dy = np.random.uniform(-15, 15)
        xe, ye = np.clip(x + dx, 0, 105), np.clip(y + dy, 0, 68)
    elif et == "Shot":
        x = np.random.uniform(55, 100)
        y = np.random.uniform(10, 58)
        xe, ye = 105.0, np.random.uniform(28, 40)
    else:
        x = np.random.uniform(15, 85)
        y = np.random.uniform(5, 63)
        xe, ye = np.nan, np.nan  # tackles and interceptions have no end position
    x_pos.append(x)
    y_pos.append(y)
    x_end.append(xe)
    y_end.append(ye)

df = pd.DataFrame({X: x_pos, Y: y_pos, END_X: x_end, END_Y: y_end, EVENT_TYPE: event_types, OUTCOME: outcomes})

# Shot ends follow their outcome. A successful shot ends on the goal line between the posts. An unsuccessful one ends
# on the goal line wide of the posts, or (every second one) stops 2 m in front of the line, on the same y as drawn.
shot = (df[EVENT_TYPE] == EMPHASIS_EVENT).to_numpy() & df[END_X].notna().to_numpy()
shot_ok = shot & (df[OUTCOME] == SUCCESS).to_numpy()
shot_bad = shot & ~shot_ok
offset = df[END_Y].to_numpy() - PITCH_WIDTH / 2  # signed distance of the drawn end from the goal centre
wide_side = np.where(offset >= 0, 1.0, -1.0)
blocked = shot_bad & (np.cumsum(shot_bad) % 2 == 0)
end_y = df[END_Y].to_numpy()
end_y = np.where(shot_ok, PITCH_WIDTH / 2 + offset * (GOAL_HALF - 0.4) / np.nanmax(np.abs(offset[shot])), end_y)
end_y = np.where(shot_bad & ~blocked, PITCH_WIDTH / 2 + wide_side * (GOAL_HALF + 1.0 + 0.6 * np.abs(offset)), end_y)
df[END_Y] = end_y
df[END_X] = np.where(blocked, PITCH_LENGTH - 2.0, df[END_X].to_numpy())

# Plot: reads only df and the constants above
# Names of the pitch-drawing columns, which are not data columns
PX, PY, PXE, PYE = "px", "py", "pxend", "pyend"

# Event styling: palette position, shape and size per event type, in the order of EVENT_ORDER
types = list(dict.fromkeys(EVENT_ORDER + df[EVENT_TYPE].dropna().unique().tolist()))
color_map = {t: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, t in enumerate(types)}
shape_map = {t: MARKER_SHAPES[i % len(MARKER_SHAPES)] for i, t in enumerate(types)}
present = [t for t in types if (df[EVENT_TYPE] == t).any()]

events = df.copy()
events["color"] = events[EVENT_TYPE].map(color_map)
events["shape"] = events[EVENT_TYPE].map(shape_map)
successful = (events[OUTCOME] == SUCCESS).fillna(False).to_numpy(dtype=bool)
# Outcome encoding: successful = opaque colored fill, unsuccessful = white fill at 0.42 alpha
events["alpha"] = np.where(successful, 1.0, 0.42)
events["fill"] = np.where(successful, events["color"], "#FFFFFF")
events["x_m"] = events[X].round(1)  # hover text shows positions to 0.1 m
events["y_m"] = events[Y].round(1)
events["marker_size"] = np.where(events[EVENT_TYPE] == EMPHASIS_EVENT, 4.5, 3.0)
arrows = events[events[EVENT_TYPE].isin(ARROW_EVENTS) & events[END_X].notna() & events[END_Y].notna()]

# Pitch geometry from the FIFA dimensions
L, W = PITCH_LENGTH, PITCH_WIDTH
MID_Y = W / 2
CIRCLE_R = 9.15
SPOT = 11.0
PENALTY_DEPTH, PENALTY_HALF = 16.5, 20.16
GOAL_AREA_DEPTH, GOAL_AREA_HALF = 5.5, 9.16

theta = np.linspace(0, 2 * np.pi, 80)
df_center_circle = pd.DataFrame({PX: L / 2 + CIRCLE_R * np.cos(theta), PY: MID_Y + CIRCLE_R * np.sin(theta)})

# Penalty arcs: the part of the 9.15 m circle around each spot outside the penalty area, ending exactly on its line
arc_half = np.arccos((PENALTY_DEPTH - SPOT) / CIRCLE_R)
theta_l = np.linspace(-arc_half, arc_half, 40)
df_left_arc = pd.DataFrame({PX: SPOT + CIRCLE_R * np.cos(theta_l), PY: MID_Y + CIRCLE_R * np.sin(theta_l)})
theta_r = np.linspace(np.pi - arc_half, np.pi + arc_half, 40)
df_right_arc = pd.DataFrame({PX: (L - SPOT) + CIRCLE_R * np.cos(theta_r), PY: MID_Y + CIRCLE_R * np.sin(theta_r)})

corner_parts = []
for i, (cx, cy, t0, t1) in enumerate(
    [(0, 0, 0, np.pi / 2), (0, W, -np.pi / 2, 0), (L, 0, np.pi / 2, np.pi), (L, W, np.pi, 3 * np.pi / 2)]
):
    t = np.linspace(t0, t1, 20)
    corner_parts.append(pd.DataFrame({PX: cx + np.cos(t), PY: cy + np.sin(t), "corner": i}))
df_corner_arcs = pd.concat(corner_parts, ignore_index=True)

df_rects = pd.DataFrame(
    {
        "xmin": [0, 0, 0, L - PENALTY_DEPTH, L - GOAL_AREA_DEPTH],
        "ymin": [0, MID_Y - PENALTY_HALF, MID_Y - GOAL_AREA_HALF, MID_Y - PENALTY_HALF, MID_Y - GOAL_AREA_HALF],
        "xmax": [L, PENALTY_DEPTH, GOAL_AREA_DEPTH, L, L],
        "ymax": [W, MID_Y + PENALTY_HALF, MID_Y + GOAL_AREA_HALF, MID_Y + PENALTY_HALF, MID_Y + GOAL_AREA_HALF],
    }
)
df_halfway = pd.DataFrame({PX: [L / 2], PY: [0], PXE: [L / 2], PYE: [W]})
df_goals = pd.DataFrame({PX: [0, L], PY: [MID_Y - GOAL_HALF] * 2, PXE: [0, L], PYE: [MID_Y + GOAL_HALF] * 2})
df_spots = pd.DataFrame({PX: [L / 2, SPOT, L - SPOT], PY: [MID_Y] * 3})
df_surface = pd.DataFrame({"xmin": [-4], "ymin": [-4], "xmax": [L + 4], "ymax": [W + 4]})

# Thirds of the pitch, lightly shaded: attacking lighter, defensive darker
df_attack_zone = pd.DataFrame({"xmin": [L * 2 / 3], "ymin": [0], "xmax": [L], "ymax": [W]})
df_defend_zone = pd.DataFrame({"xmin": [0], "ymin": [0], "xmax": [L / 3], "ymax": [W]})
df_zone_labels = pd.DataFrame(
    {PX: [L * 5 / 6, L / 6], PY: [W - 2.5] * 2, "label": ["Attacking Third", "Defensive Third"], "alpha": [0.7, 0.65]}
)

# Custom legend right of the pitch, one entry per event type present, so the panel can use the canvas width
LEGEND_X = L + 7.0
legend_y = MID_Y + 12 - 6.0 * np.arange(len(present))
df_legend_markers = pd.DataFrame(
    {
        PX: LEGEND_X,
        PY: legend_y,
        "color": [color_map[t] for t in present],
        "shape": [shape_map[t] for t in present],
        "fill": [color_map[t] for t in present],
    }
)
df_legend_labels = pd.DataFrame({PX: LEGEND_X + 3.0, PY: legend_y, "label": present})
outcome_y = [MID_Y - 16.0, MID_Y - 21.0]
df_outcome_markers = pd.DataFrame(
    {
        PX: LEGEND_X,
        PY: outcome_y,
        "color": [IMPRINT_PALETTE[0]] * 2,
        "fill": [IMPRINT_PALETTE[0], "#FFFFFF"],
        "shape": [MARKER_SHAPES[0]] * 2,
        "alpha": [1.0, 0.42],
    }
)
df_outcome_text = pd.DataFrame(
    {PX: LEGEND_X + 3.0, PY: outcome_y, "label": ["Successful: colored fill", "Unsuccessful: white fill"]}
)

plot = (
    ggplot()
    # Pitch surface
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax"),
        data=df_surface,
        fill=PITCH_GREEN,
        color=PITCH_GREEN,
        tooltips="none",
    )
    # Zone highlights
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax"),
        data=df_attack_zone,
        fill="#FFFFFF",
        color="rgba(0,0,0,0)",
        alpha=0.15,
        tooltips="none",
    )
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax"),
        data=df_defend_zone,
        fill="#000000",
        color="rgba(0,0,0,0)",
        alpha=0.12,
        tooltips="none",
    )
    # Pitch markings
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax"),
        data=df_rects,
        fill="rgba(0,0,0,0)",
        color=PITCH_LINE,
        size=0.8,
        tooltips="none",
    )
    + geom_segment(aes(x=PX, y=PY, xend=PXE, yend=PYE), data=df_halfway, color=PITCH_LINE, size=0.8, tooltips="none")
    + geom_segment(aes(x=PX, y=PY, xend=PXE, yend=PYE), data=df_goals, color="#DDDDDD", size=2.0, tooltips="none")
    + geom_path(data=df_center_circle, mapping=aes(x=PX, y=PY), color=PITCH_LINE, size=0.8, tooltips="none")
    + geom_path(data=df_left_arc, mapping=aes(x=PX, y=PY), color=PITCH_LINE, size=0.8, tooltips="none")
    + geom_path(data=df_right_arc, mapping=aes(x=PX, y=PY), color=PITCH_LINE, size=0.8, tooltips="none")
    + geom_path(
        data=df_corner_arcs, mapping=aes(x=PX, y=PY, group="corner"), color=PITCH_LINE, size=0.8, tooltips="none"
    )
    + geom_point(aes(x=PX, y=PY), data=df_spots, color=PITCH_LINE, size=1.5, tooltips="none")
    # Directional arrows for passes and shots
    + geom_segment(
        data=arrows,
        mapping=aes(x=X, y=Y, xend=END_X, yend=END_Y, color="color", alpha="alpha"),
        size=0.6,
        arrow=arrow(length=6, type="open"),
        tooltips="none",
    )
    # Event markers (shots enlarged for tactical emphasis); the only layer whose hover box describes an event
    + geom_point(
        data=events,
        mapping=aes(x=X, y=Y, color="color", fill="fill", shape="shape", alpha="alpha", size="marker_size"),
        stroke=1.2,
        tooltips=layer_tooltips().line(f"@{{{EVENT_TYPE}}}").line(f"@{{{OUTCOME}}}").line("x @x_m m, y @y_m m"),
    )
    # Zone annotation labels
    + geom_text(
        data=df_zone_labels,
        mapping=aes(x=PX, y=PY, label="label", alpha="alpha"),
        size=5,
        color="#FFFFFF",
        fontface="italic",
        tooltips="none",
    )
    # Custom legend markers and labels
    + geom_point(
        data=df_legend_markers,
        mapping=aes(x=PX, y=PY, color="color", fill="fill", shape="shape"),
        size=3.5,
        stroke=1.0,
        tooltips="none",
    )
    + geom_text(
        data=df_legend_labels,
        mapping=aes(x=PX, y=PY, label="label"),
        size=5,
        color=INK_SOFT,
        fontface="bold",
        hjust=0,
        tooltips="none",
    )
    # Outcome key: a real marker per outcome, drawn as the events are (colored fill / white fill at reduced opacity)
    + geom_point(
        data=df_outcome_markers,
        mapping=aes(x=PX, y=PY, color="color", fill="fill", shape="shape", alpha="alpha"),
        size=3.0,
        stroke=1.2,
        tooltips="none",
    )
    + geom_text(
        data=df_outcome_text, mapping=aes(x=PX, y=PY, label="label"), size=5, color=INK_MUTED, hjust=0, tooltips="none"
    )
    + scale_color_identity()
    + scale_fill_identity()
    + scale_shape_identity()
    + scale_alpha_identity()
    + scale_size_identity()
    + coord_fixed(ratio=1)
    + xlim(-4, L + 38)
    + ylim(-4, W + 6)
    + labs(
        title="scatter-pitch-events · python · letsplot · anyplot.ai",
        subtitle=f"{len(df)} match events — passes, shots, tackles & interceptions with outcome encoding",
    )
    + theme_void()
    + theme(
        plot_title=element_text(size=16, hjust=0.5, color=INK, face="bold"),
        plot_subtitle=element_text(size=10, hjust=0.5, color=INK_SOFT),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[25, 15, 10, 15],
    )
)

# The fixed aspect narrows the plot box; a one-panel grid paints the whole canvas with the page color
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG and HTML for this theme
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
