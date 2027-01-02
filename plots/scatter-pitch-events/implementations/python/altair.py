"""anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Remove script directory from sys.path to avoid importing local altair.py
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per event type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PITCH_LENGTH = 105  # FIFA standard pitch, metres (x axis)
PITCH_WIDTH = 68  # FIFA standard pitch, metres (y axis)
MARGIN = 1.5  # view margin around the touchlines, metres, room for the goals
MARKER_SHAPES = ["circle", "triangle-right", "triangle-up", "diamond", "square", "cross", "triangle-down", "stroke"]
PITCH_LINE = "rgba(255,255,255,0.82)"
GOAL_HALF = 3.66  # half the 7.32 m goal mouth, metres
ZONE_LABEL = "#1A1A17" if THEME == "light" else "rgba(255,255,255,0.7)"
HEAD_LEN, HEAD_SPREAD = 2.2, 0.42  # arrowhead barb length (m) and half-opening (rad)

# Columns: set these to your table's column names
X_POS = "Pitch x (m)"  # role: x
Y_POS = "Pitch y (m)"  # role: y
END_X = "End x (m)"  # role: end_x
END_Y = "End y (m)"  # role: end_y
EVENT_TYPE = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
np.random.seed(42)
n_events = 120
event_types = np.random.choice(["Pass", "Shot", "Tackle", "Interception"], size=n_events, p=[0.50, 0.15, 0.20, 0.15])

x = np.zeros(n_events)
y = np.zeros(n_events)
end_x = np.full(n_events, np.nan)
end_y = np.full(n_events, np.nan)
aim = np.zeros(n_events)

for i, etype in enumerate(event_types):
    if etype == "Pass":
        x[i] = np.random.uniform(10, 95)
        y[i] = np.random.uniform(5, 63)
        end_x[i] = np.clip(x[i] + np.random.uniform(-15, 25), 0, 105)
        end_y[i] = np.clip(y[i] + np.random.uniform(-12, 12), 0, 68)
    elif etype == "Shot":
        x[i] = np.random.uniform(60, 98)
        y[i] = np.random.uniform(15, 53)
        aim[i] = np.random.uniform(-4, 4)  # where the shot is aimed across the goal mouth
    elif etype == "Tackle":
        x[i] = np.random.uniform(15, 80)
        y[i] = np.random.uniform(5, 63)
    else:
        x[i] = np.random.uniform(20, 75)
        y[i] = np.random.uniform(5, 63)

outcome = np.where(np.random.random(n_events) < 0.65, "Successful", "Unsuccessful")

# Shot ends: successful shots finish between the posts on the goal line; unsuccessful ones
# finish on the line well wide of a post, or are blocked before reaching it
wide_count = 0
for i in np.flatnonzero(event_types == "Shot"):
    if outcome[i] == "Successful":
        end_x[i] = PITCH_LENGTH
        end_y[i] = PITCH_WIDTH / 2 + 0.8 * aim[i]
        continue
    wide_count += 1
    side = 1 if wide_count % 2 else -1
    if wide_count % 3 == 1:
        end_x[i] = x[i] + 0.7 * (PITCH_LENGTH - x[i])
        end_y[i] = y[i] + 0.7 * (PITCH_WIDTH / 2 + side * 6 - y[i])
    else:
        end_x[i] = PITCH_LENGTH
        end_y[i] = PITCH_WIDTH / 2 + side * (GOAL_HALF + 2 + 0.5 * (wide_count % 4) + 0.7)
df = pd.DataFrame({X_POS: x, Y_POS: y, END_X: end_x, END_Y: end_y, EVENT_TYPE: event_types, OUTCOME: outcome})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
fx, fy, fex, fey, fev, fout = (c.translate(ESCAPE) for c in (X_POS, Y_POS, END_X, END_Y, EVENT_TYPE, OUTCOME))

event_types_seen = list(dict.fromkeys(df[EVENT_TYPE].dropna()))
event_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(event_types_seen))]
event_shapes = [MARKER_SHAPES[i % len(MARKER_SHAPES)] for i in range(len(event_types_seen))]
outcome_levels = sorted(df[OUTCOME].dropna().unique())
outcome_opacity = list(np.linspace(0.92, 0.42, len(outcome_levels)))
arrow_opacity = list(np.linspace(0.82, 0.38, len(outcome_levels)))
line_opacity = list(np.linspace(0.52, 0.22, len(outcome_levels)))

x_scale = alt.Scale(domain=[-MARGIN, PITCH_LENGTH + MARGIN], nice=False, zero=False)
y_scale = alt.Scale(domain=[-MARGIN, PITCH_WIDTH + MARGIN], nice=False, zero=False)
x_axis = alt.X("x:Q", scale=x_scale, axis=None)
y_axis = alt.Y("y:Q", scale=y_scale, axis=None)

# Pitch geometry from the standard FIFA proportions
mid_y = PITCH_WIDTH / 2
box_half, box_depth = 20.16, 16.5  # penalty area
six_half, six_depth = 9.16, 5.5  # goal area
goal_half, goal_depth = GOAL_HALF, 1.2  # goal mouth, 7.32 m wide
spot_dist, circle_r = 11, 9.15
L, Wd = PITCH_LENGTH, PITCH_WIDTH

segments = [(0, 0, L, 0), (0, Wd, L, Wd), (0, 0, 0, Wd), (L, 0, L, Wd), (L / 2, 0, L / 2, Wd)]
for side, sign in ((0, 1), (L, -1)):
    box_x, six_x, post_x = side + sign * box_depth, side + sign * six_depth, side - sign * goal_depth
    segments += [
        (box_x, mid_y - box_half, box_x, mid_y + box_half),
        (side, mid_y - box_half, box_x, mid_y - box_half),
        (side, mid_y + box_half, box_x, mid_y + box_half),
        (six_x, mid_y - six_half, six_x, mid_y + six_half),
        (side, mid_y - six_half, six_x, mid_y - six_half),
        (side, mid_y + six_half, six_x, mid_y + six_half),
        (post_x, mid_y - goal_half, post_x, mid_y + goal_half),
        (side, mid_y - goal_half, post_x, mid_y - goal_half),
        (side, mid_y + goal_half, post_x, mid_y + goal_half),
    ]
segments_df = pd.DataFrame(segments, columns=["x", "y", "x2", "y2"])

# Arcs: centre circle, penalty arcs (the part outside the box), corner arcs
arc_parts = []


def arc(name, cx, cy, radius, start, end, points=60):
    t = np.linspace(start, end, points)
    arc_parts.append(
        pd.DataFrame({"arc": name, "order": range(points), "x": cx + radius * np.cos(t), "y": cy + radius * np.sin(t)})
    )


arc("centre", L / 2, mid_y, circle_r, 0, 2 * np.pi)
reach = np.arccos((box_depth - spot_dist) / circle_r)
arc("penalty-left", spot_dist, mid_y, circle_r, -reach, reach)
arc("penalty-right", L - spot_dist, mid_y, circle_r, np.pi - reach, np.pi + reach)
for i, (cx, cy, start) in enumerate([(0, 0, 0), (0, Wd, -np.pi / 2), (L, 0, np.pi / 2), (L, Wd, np.pi)]):
    arc(f"corner-{i}", cx, cy, 1, start, start + np.pi / 2, 15)
arcs_df = pd.concat(arc_parts, ignore_index=True)
spots_df = pd.DataFrame({"x": [L / 2, spot_dist, L - spot_dist], "y": [mid_y] * 3})

# Pitch thirds: shading deepens towards the attacking end
thirds_df = pd.DataFrame(
    {
        "x": [-MARGIN, L / 3, 2 * L / 3],
        "x2": [L / 3, 2 * L / 3, L + MARGIN],
        "fill": ["#1a472a", "#1f5432", "#2d6a3f"],
        "zone_opacity": [0.20, 0.34, 0.58],
        "label": ["Defensive Third", "Middle Third", "Attacking Third"],
        "label_x": [L / 6, L / 2, 5 * L / 6],
    }
)
thirds_df["y"] = -MARGIN
thirds_df["y2"] = Wd + MARGIN
thirds_df["label_y"] = Wd - 3.2

zones = (
    alt.Chart(thirds_df)
    .mark_rect()
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        x2="x2:Q",
        y=alt.Y("y:Q", scale=y_scale, axis=None),
        y2="y2:Q",
        color=alt.Color("fill:N", scale=None),
        opacity=alt.Opacity("zone_opacity:Q", scale=None),
    )
)
zone_labels = (
    alt.Chart(thirds_df)
    .mark_text(fontSize=12, fontStyle="italic", fontWeight="bold", color=ZONE_LABEL, align="center", baseline="top")
    .encode(
        x=alt.X("label_x:Q", scale=x_scale, axis=None), y=alt.Y("label_y:Q", scale=y_scale, axis=None), text="label:N"
    )
)
pitch_lines = (
    alt.Chart(segments_df).mark_rule(color=PITCH_LINE, strokeWidth=1.8).encode(x=x_axis, y=y_axis, x2="x2:Q", y2="y2:Q")
)
pitch_arcs = (
    alt.Chart(arcs_df)
    .mark_line(color=PITCH_LINE, strokeWidth=1.8)
    .encode(x=x_axis, y=y_axis, detail="arc:N", order="order:Q")
)
pitch_spots = alt.Chart(spots_df).mark_point(color=PITCH_LINE, size=45, filled=True).encode(x=x_axis, y=y_axis)

# Interactive selection: click the legend to filter event types (HTML export)
event_select = alt.selection_point(fields=[fev], bind="legend")

event_color = alt.Color(
    fev,
    type="nominal",
    title=EVENT_TYPE,
    sort=None,
    scale=alt.Scale(domain=event_types_seen, range=event_colors),
    legend=alt.Legend(
        titleFontSize=13, titleFontWeight="bold", labelFontSize=11, symbolSize=180, orient="right", offset=8
    ),
)
event_shape = alt.Shape(
    fev, type="nominal", title=EVENT_TYPE, sort=None, scale=alt.Scale(domain=event_types_seen, range=event_shapes)
)
outcome_encoding = alt.Opacity(
    fout,
    type="nominal",
    title=OUTCOME,
    sort=None,
    scale=alt.Scale(domain=outcome_levels, range=outcome_opacity),
    legend=alt.Legend(
        titleFontSize=13,
        titleFontWeight="bold",
        labelFontSize=11,
        symbolSize=180,
        symbolType="circle",
        symbolFillColor=INK_SOFT,
        orient="right",
        offset=8,
    ),
)

# Direction lines and arrowheads for every event that has an end position
has_end = f"isValid(datum[{END_X!r}]) && isValid(datum[{END_Y!r}])"
dx, dy = f"(datum[{END_X!r}] - datum[{X_POS!r}])", f"(datum[{END_Y!r}] - datum[{Y_POS!r}])"
arrow_lines = (
    alt.Chart(df)
    .mark_rule(strokeWidth=1.1)
    .transform_filter(has_end)
    .transform_filter(event_select)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(fy, type="quantitative", scale=y_scale, axis=None),
        x2=alt.X2(fex),
        y2=alt.Y2(fey),
        color=alt.Color(fev, type="nominal", scale=alt.Scale(domain=event_types_seen, range=event_colors), legend=None),
        opacity=alt.Opacity(
            fout, type="nominal", scale=alt.Scale(domain=outcome_levels, range=line_opacity), legend=None
        ),
    )
)
# Arrowhead: two barbs that meet exactly at the end position, so the tip sits on the end of the line
barbs = []
for sign in (1, -1):
    back = f"atan2({dy}, {dx}) + PI + {sign} * {HEAD_SPREAD}"
    barbs.append(
        alt.Chart(df)
        .mark_rule(strokeWidth=2.2, strokeCap="round")
        .transform_filter(has_end)
        .transform_filter(event_select)
        .transform_calculate(
            barb_x=f"datum[{END_X!r}] + {HEAD_LEN} * cos({back})", barb_y=f"datum[{END_Y!r}] + {HEAD_LEN} * sin({back})"
        )
        .encode(
            x=alt.X(fex, type="quantitative", scale=x_scale, axis=None),
            y=alt.Y(fey, type="quantitative", scale=y_scale, axis=None),
            x2="barb_x:Q",
            y2="barb_y:Q",
            color=alt.Color(
                fev, type="nominal", scale=alt.Scale(domain=event_types_seen, range=event_colors), legend=None
            ),
            opacity=alt.Opacity(
                fout, type="nominal", scale=alt.Scale(domain=outcome_levels, range=arrow_opacity), legend=None
            ),
        )
    )
arrowheads = alt.layer(*barbs)

# Event markers: colour + shape per type, opacity per outcome
event_points = (
    alt.Chart(df)
    .mark_point(filled=True, size=140, stroke="#ffffff", strokeWidth=1.0)
    .add_params(event_select)
    .transform_filter(event_select)
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(fy, type="quantitative", scale=y_scale, axis=None),
        color=event_color,
        shape=event_shape,
        opacity=outcome_encoding,
        tooltip=[
            alt.Tooltip(fev, type="nominal", title=EVENT_TYPE),
            alt.Tooltip(fout, type="nominal", title=OUTCOME),
            alt.Tooltip(fx, type="quantitative", title=X_POS, format=".1f"),
            alt.Tooltip(fy, type="quantitative", title=Y_POS, format=".1f"),
        ],
    )
)

# Callout: the event type that plays deepest in the opponent half, at its deepest event
deep_type = df.groupby(EVENT_TYPE)[X_POS].mean().idxmax()
key_event = df[df[EVENT_TYPE] == deep_type].nlargest(1, X_POS).assign(callout=f"Deepest {str(deep_type).lower()}")
callout = (
    alt.Chart(key_event)
    .mark_text(
        align="center", baseline="bottom", fontSize=10, fontStyle="italic", fontWeight="bold", color="#FFFFFF", dy=-9
    )
    .encode(
        x=alt.X(fx, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(fy, type="quantitative", scale=y_scale, axis=None),
        text="callout:N",
    )
)

chart = (
    alt.layer(zones, zone_labels, pitch_lines, pitch_arcs, pitch_spots, arrow_lines, arrowheads, event_points, callout)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 44, "right": 44, "top": 10, "bottom": 10},
        background=PAGE_BG,
        title=alt.Title(
            "scatter-pitch-events · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle=f"{len(df)} match events on a {PITCH_LENGTH} × {PITCH_WIDTH} m pitch, shading deepens towards goal",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        padding=10,
        cornerRadius=6,
        titlePadding=6,
    )
    .resolve_scale(color="independent", opacity="independent", shape="independent", angle="independent")
)

# Save PNG and HTML
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
