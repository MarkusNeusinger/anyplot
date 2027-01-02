"""anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PITCH_LENGTH = 105  # FIFA pitch, metres
PITCH_WIDTH = 68
PITCH_GRASS = "#2B6E40"  # bright green playing surface (real-world field, not theme chrome)
PITCH_SURROUND = "#17391F"  # dark green out-of-bounds surround
PITCH_LINE = "rgba(255,255,255,0.90)"
LINE_W = 2.5
GOAL_HALF = 3.66  # half of the 7.32 m goal mouth
# Canvas geometry (px at scale 1): the plot area is as tall as the pitch plus a 1.5 m border
FIG_W, FIG_H = 800, 450
MARGIN = {"l": 30, "r": 30, "t": 40, "b": 44}
PX_PER_M = (FIG_H - MARGIN["t"] - MARGIN["b"]) / (PITCH_WIDTH + 3)
X_MAX = -1.5 + (FIG_W - MARGIN["l"] - MARGIN["r"]) / PX_PER_M  # right edge: pitch plus a strip for the note
ARROWHEAD = 9  # arrowhead marker size, px
# Event type -> (Imprint position, filled symbol, open symbol, marker size, outcome names (good, bad), arrow width)
EVENT_STYLE = {
    "Pass": (0, "circle", "circle-open", 11, ("successful", "unsuccessful"), 1.4),
    "Tackle": (1, "triangle-up", "triangle-up-open", 16, ("successful", "unsuccessful"), 0),
    "Interception": (2, "diamond", "diamond-open", 15, ("successful", "unsuccessful"), 0),
    "Shot": (3, "star", "star-open", 22, ("on target", "off target"), 2.2),
}
GOOD, BAD = "Successful", "Unsuccessful"
HIGHLIGHT_EVENT = "Shot"  # the event type the "Danger Zone" callout points at

# Columns: set these to your table's column names
X = "Pitch x (m)"  # role: x
Y = "Pitch y (m)"  # role: y
EVENT_TYPE = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
END_X = "End x (m)"  # role: end_x
END_Y = "End y (m)"  # role: end_y

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
np.random.seed(42)
n_passes, n_shots, n_tackles, n_interceptions = 70, 16, 28, 20

# Passes: distributed across pitch, biased toward the attacking half
pass_x = np.random.beta(2, 1.5, n_passes) * 105
pass_y = np.random.normal(34, 16, n_passes).clip(2, 66)
pass_end_x = (pass_x + np.random.normal(15, 8, n_passes)).clip(0, 105)
pass_end_y = (pass_y + np.random.normal(0, 10, n_passes)).clip(0, 68)
pass_success = np.random.choice([True, False], n_passes, p=[0.78, 0.22])

# Shots: concentrated in the final third, ending at the goal line
shot_x = np.random.uniform(72, 98, n_shots)
shot_y = np.random.normal(34, 12, n_shots).clip(14, 54)
shot_end_x = np.full(n_shots, 105.0)
shot_spread = (np.random.normal(34, 4, n_shots) - 34).clip(-7, 7)
shot_success = np.random.choice([True, False], n_shots, p=[0.33, 0.67])
# On-target shots end between the posts; off-target shots end at least 2 m outside a post
shot_side = np.where(shot_spread < 0, -1, 1)
shot_end_y = np.where(
    shot_success, 34 + shot_spread * 0.5, 34 + shot_side * (GOAL_HALF + 2.2 + np.abs(shot_spread) * 0.5)
)

# Tackles: midfield and defensive zones
tackle_x = np.random.beta(1.5, 2, n_tackles) * 80 + 10
tackle_y = np.random.uniform(5, 63, n_tackles)
tackle_success = np.random.choice([True, False], n_tackles, p=[0.65, 0.35])

# Interceptions: defensive and midfield zones
interception_x = np.random.beta(1.2, 2.5, n_interceptions) * 70 + 5
interception_y = np.random.uniform(8, 60, n_interceptions)
interception_success = np.random.choice([True, False], n_interceptions, p=[0.85, 0.15])

df = pd.concat(
    [
        pd.DataFrame({X: px, Y: py, EVENT_TYPE: name, OUTCOME: np.where(ok, GOOD, BAD), END_X: ex, END_Y: ey})
        for name, px, py, ok, ex, ey in [
            ("Pass", pass_x, pass_y, pass_success, pass_end_x, pass_end_y),
            ("Shot", shot_x, shot_y, shot_success, shot_end_x, shot_end_y),
            ("Tackle", tackle_x, tackle_y, tackle_success, np.nan, np.nan),
            ("Interception", interception_x, interception_y, interception_success, np.nan, np.nan),
        ]
    ],
    ignore_index=True,
)

# Plot
fig = go.Figure()

# --- Pitch markings (layer="below" so event traces render on top) ---
L, W = PITCH_LENGTH, PITCH_WIDTH
line = {"color": PITCH_LINE, "width": LINE_W}
fig.add_shape(type="rect", x0=0, y0=0, x1=L, y1=W, line=line, fillcolor=PITCH_GRASS, layer="below")
fig.add_shape(type="line", x0=L / 2, y0=0, x1=L / 2, y1=W, line=line, layer="below")

# Penalty areas (16.5 m deep, 40.32 m wide) and goal areas (5.5 m deep, 18.32 m wide), at both ends
for x_goal_line, sign in [(0, 1), (L, -1)]:
    for depth, half_width in [(16.5, 20.16), (5.5, 9.16)]:
        fig.add_shape(
            type="rect",
            x0=x_goal_line,
            x1=x_goal_line + sign * depth,
            y0=W / 2 - half_width,
            y1=W / 2 + half_width,
            line=line,
            layer="below",
        )
    # Goal posts: 7.32 m wide frame behind the goal line
    fig.add_shape(
        type="rect",
        x0=x_goal_line,
        x1=x_goal_line - sign * 2,
        y0=W / 2 - GOAL_HALF,
        y1=W / 2 + GOAL_HALF,
        line={"color": PITCH_LINE, "width": 2},
        fillcolor="rgba(255,255,255,0.25)",
        layer="below",
    )


# Center circle and spot, penalty spots (11 m from each goal line), penalty arcs outside the penalty areas
theta = np.linspace(0, 2 * np.pi, 100)
arc = np.linspace(-np.arccos(5.5 / 9.15), np.arccos(5.5 / 9.15), 50)
pitch_lines = [
    (L / 2 + 9.15 * np.cos(theta), W / 2 + 9.15 * np.sin(theta)),
    (11 + 9.15 * np.cos(arc), W / 2 + 9.15 * np.sin(arc)),
    (L - 11 - 9.15 * np.cos(arc), W / 2 + 9.15 * np.sin(arc)),
]
# Corner arcs (1.5 m radius), each curving into the pitch
for (cx, cy), start in zip([(0, 0), (0, W), (L, W), (L, 0)], [0, 1.5 * np.pi, np.pi, 0.5 * np.pi], strict=True):
    ct = np.linspace(start, start + np.pi / 2, 25)
    pitch_lines.append((cx + 1.5 * np.cos(ct), cy + 1.5 * np.sin(ct)))
for xs, ys in pitch_lines:
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=line, showlegend=False, hoverinfo="skip"))
fig.add_trace(
    go.Scatter(
        x=[L / 2, 11, L - 11],
        y=[W / 2] * 3,
        mode="markers",
        marker={"size": 5, "color": PITCH_LINE},
        showlegend=False,
        hoverinfo="skip",
    )
)

# --- Direction arrows: tail at the event, arrowhead at its end position ---
# The tail starts at the marker's rim so the marker stays readable beneath it.
# Each arrow is a line plus an arrow marker at its end, in the legend group of its markers,
# so a legend click hides markers and arrows together.
for event, (palette_pos, _, _, size, (good_name, bad_name), arrow_w) in EVENT_STYLE.items():
    if not arrow_w:
        continue
    for outcome, label in [(GOOD, good_name), (BAD, bad_name)]:
        rows = df[(df[EVENT_TYPE] == event) & (df[OUTCOME] == outcome)].dropna(subset=[END_X, END_Y])
        sx, sy, ex, ey = (rows[c].to_numpy() for c in (X, Y, END_X, END_Y))
        length = np.hypot(ex - sx, ey - sy)
        t = np.minimum((size / 2 + 1) / PX_PER_M / np.maximum(length, 1e-9), 0.5)
        gap = np.full(len(rows), np.nan)
        fig.add_trace(
            go.Scatter(
                x=np.column_stack([sx + (ex - sx) * t, ex, gap]).ravel(),
                y=np.column_stack([sy + (ey - sy) * t, ey, gap]).ravel(),
                mode="lines+markers",
                line={"color": IMPRINT_PALETTE[palette_pos], "width": arrow_w},
                marker={
                    "symbol": "arrow",
                    "angleref": "previous",
                    "size": np.tile([0, ARROWHEAD, 0], len(rows)),
                    "color": IMPRINT_PALETTE[palette_pos],
                    "opacity": 1,
                    "line": {"width": 0},
                    "standoff": ARROWHEAD / 2,
                },
                legendgroup=f"{event} ({label})",
                showlegend=False,
                hoverinfo="skip",
            )
        )

# --- Event markers: filled = successful, open = unsuccessful ---
for event, (palette_pos, filled, hollow, size, (good_name, bad_name), _) in EVENT_STYLE.items():
    color = IMPRINT_PALETTE[palette_pos]
    for outcome, label, symbol in [(GOOD, good_name, filled), (BAD, bad_name, hollow)]:
        rows = df[(df[EVENT_TYPE] == event) & (df[OUTCOME] == outcome)]
        is_filled = outcome == GOOD
        if not is_filled:
            # White halo under the open ring so it stands out from the grass
            fig.add_trace(
                go.Scatter(
                    x=rows[X],
                    y=rows[Y],
                    mode="markers",
                    marker={"size": size, "symbol": symbol, "color": "white", "line": {"width": 6.5, "color": "white"}},
                    legendgroup=f"{event} ({label})",
                    showlegend=False,
                    hoverinfo="skip",
                )
            )
        fig.add_trace(
            go.Scatter(
                x=rows[X],
                y=rows[Y],
                mode="markers",
                marker={
                    "size": size,
                    "color": color,
                    "opacity": 1.0,
                    "symbol": symbol,
                    "line": {"width": 1.5 if is_filled else 3, "color": "white" if is_filled else color},
                },
                name=f"{event} ({label})",
                legendgroup=f"{event} ({label})",
                hovertemplate=f"<b>{event} ({label})</b><br>x: %{{x:.0f}}m, y: %{{y:.0f}}m<extra></extra>",
            )
        )

# Tactical note in the dark strip right of the pitch, level with the shots' mean height
shots = df[df[EVENT_TYPE] == HIGHLIGHT_EVENT]
fig.add_annotation(
    x=L + 5,
    y=shots[Y].mean(),
    xanchor="left",
    yanchor="middle",
    text="<b>Danger Zone</b><br>Shots cluster in<br>the final third",
    showarrow=False,
    align="left",
    font={"size": 13, "color": "white", "family": "Arial, sans-serif"},
    bgcolor="rgba(27,27,23,0.82)",
    bordercolor="rgba(255,255,255,0.45)",
    borderwidth=1,
    borderpad=6,
)

# Style
fig.update_layout(
    autosize=False,
    width=FIG_W,
    height=FIG_H,
    title={
        "text": "scatter-pitch-events · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK, "family": "Arial Black, Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
    },
    xaxis={
        "range": [-1.5, X_MAX],
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "fixedrange": True,
    },
    yaxis={
        "range": [-1.5, W + 1.5],
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "fixedrange": True,
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    plot_bgcolor=PITCH_SURROUND,
    paper_bgcolor=PAGE_BG,
    margin=MARGIN,
    legend={
        "font": {"size": 11, "color": INK, "family": "Arial, sans-serif"},
        "bgcolor": "rgba(0,0,0,0)",
        "bordercolor": "rgba(0,0,0,0)",
        "borderwidth": 1,
        "orientation": "h",
        "x": 0.5,
        "y": 0.0,
        "xanchor": "center",
        "yanchor": "top",
        "itemsizing": "constant",
        "entrywidth": 135,
        "entrywidthmode": "pixels",
        "tracegroupgap": 3,
    },
    hoverlabel={"bgcolor": "white", "font_size": 14},
)

# Save: theme-suffixed filenames, 3200x1800 landscape
fig.write_image(f"plot-{THEME}.png", width=FIG_W, height=FIG_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
