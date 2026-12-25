""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the year classes are ordered, so they take steps of the sequential marks ramp
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
MARKER_SYMBOLS = ["circle", "diamond", "square", "triangle-up", "pentagon", "hexagon", "star", "cross"]
PHASE_NAMES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.13, 0.30, 0.50, 0.75]  # limits between the five phases on the time axis (0 to 1)


def expectation(t):
    """Hype curve: a narrow bell for the peak on top of a slow logistic rise to the plateau."""
    return 0.05 + 0.95 * np.exp(-(((t - 0.2) / 0.075) ** 2)) + 0.55 / (1 + np.exp(-(t - 0.62) / 0.08))


def ramp_color(stops, t):
    """Colour at position t of a ramp given as [position, hex] stops, blended linearly in sRGB."""
    for (p0, c0), (p1, c1) in zip(stops[:-1], stops[1:], strict=True):
        if t <= p1:
            f = (t - p0) / (p1 - p0)
            rgb = [round(int(c0[k : k + 2], 16) * (1 - f) + int(c1[k : k + 2], 16) * f) for k in (1, 3, 5)]
            return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
    return stops[-1][1]


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position along the curve"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("construction_tech.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Self-healing concrete",
            "Construction exoskeletons",
            "3D-printed concrete homes",
            "Robotic bricklaying",
            "Building digital twins",
            "Autonomous earthmovers",
            "Hempcrete walls",
            "Smart home energy hubs",
            "Modular volumetric housing",
            "Mass timber mid-rise",
            "Drone site surveys",
            "Carbon-cured concrete",
            "BIM clash detection",
            "Prefab bathroom pods",
        ],
        POSITION: [0.05, 0.10, 0.165, 0.205, 0.24, 0.272, 0.34, 0.40, 0.46, 0.56, 0.635, 0.70, 0.82, 0.91],
        YEARS: [
            "Over 10 years",
            "5 to 10 years",
            "5 to 10 years",
            "Over 10 years",
            "2 to 5 years",
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "Under 2 years",
            "2 to 5 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
classes = YEAR_CLASSES + [c for c in df[YEARS].dropna().unique() if c not in YEAR_CLASSES]
steps = max(len(YEAR_CLASSES), len(classes)) - 1
class_color = {c: ramp_color(SEQ_MARKS, i / steps) for i, c in enumerate(classes)}
class_symbol = dict(zip(classes, MARKER_SYMBOLS, strict=False))

x_lo = min(0.0, df[POSITION].min())
x_hi = max(1.0, df[POSITION].max())
t_curve = np.linspace(x_lo, x_hi, 1500)
y_curve = expectation(t_curve)
y_lo = -0.14 * y_curve.max()
y_hi = 1.16 * y_curve.max()
points = df.assign(height=expectation(df[POSITION].astype(float)))
bounds = [x_lo, *PHASE_LIMITS, x_hi]
phase_of = pd.cut(points[POSITION], bounds, labels=PHASE_NAMES, include_lowest=True)

# Layout in figure px (the PNG is written at scale 4)
WIDTH, HEIGHT = 800, 450
MARGIN = {"l": 58, "r": 24, "t": 56, "b": 68}
PLOT_W = WIDTH - MARGIN["l"] - MARGIN["r"]
PLOT_H = HEIGHT - MARGIN["t"] - MARGIN["b"]
MARKER_SIZE = 15
LABEL_SIZE = 11
CHAR_W = 0.52 * LABEL_SIZE
LINE_H = 1.25 * LABEL_SIZE
R = MARKER_SIZE / 2 + 2


def to_px(x, y):
    """Data coordinates to plot-area pixels, origin bottom-left, y pointing up."""
    return (np.asarray(x) - x_lo) / (x_hi - x_lo) * PLOT_W, (np.asarray(y) - y_lo) / (y_hi - y_lo) * PLOT_H


curve_x, curve_y = to_px(np.linspace(x_lo, x_hi, 1500), expectation(np.linspace(x_lo, x_hi, 1500)))
mark_x, mark_y = to_px(points[POSITION], points["height"])
# Fixed boxes the labels keep clear of: the note (top right) and the legend (bottom right)
obstacles = [(PLOT_W - 205, PLOT_H - 22, PLOT_W, PLOT_H), (PLOT_W - 128, 0, PLOT_W, 112)]

# Greedy label placement: crowded markers choose first, each takes the cheapest free spot
valid = np.flatnonzero(np.isfinite(mark_x) & np.isfinite(mark_y))
crowd = [np.sum(np.hypot(mark_x[valid] - mark_x[i], mark_y[valid] - mark_y[i]) < 70) for i in valid]
order = valid[np.argsort(crowd, kind="stable")[::-1]]
angles = np.deg2rad(np.arange(0, 360, 15))
placed, leaders, label_at = [], [], {}
for i in order:
    name = str(points[TECHNOLOGY].iloc[i]) if pd.notna(points[TECHNOLOGY].iloc[i]) else ""
    words = name.split(" ")
    variants = [[name]]
    if len(words) > 1:
        cut = int(np.argmin([abs(len(" ".join(words[:k])) - len(name) / 2) for k in range(1, len(words))])) + 1
        variants.append([" ".join(words[:cut]), " ".join(words[cut:])])
    best = None
    for v, lines in enumerate(variants):
        w = max(len(s) for s in lines) * CHAR_W + 6
        h = len(lines) * LINE_H + 4
        for gap in (6, 14, 24, 40, 60, 85, 115):
            for a in angles:
                dx, dy = np.cos(a), np.sin(a)
                reach = R + gap + min(abs(dx) * w / 2 + abs(dy) * h / 2, np.hypot(w, h) / 2)
                cx, cy = mark_x[i] + dx * reach, mark_y[i] + dy * reach
                box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if box[0] < 0 or box[1] < 0 or box[2] > PLOT_W or box[3] > PLOT_H:
                    continue
                hits = np.sum(
                    (curve_x > box[0] - 3) & (curve_x < box[2] + 3) & (curve_y > box[1] - 3) & (curve_y < box[3] + 3)
                )
                hits += np.sum(
                    (mark_x[valid] > box[0] - R)
                    & (mark_x[valid] < box[2] + R)
                    & (mark_y[valid] > box[1] - R)
                    & (mark_y[valid] < box[3] + R)
                )
                for o in placed + obstacles:
                    hits += box[0] < o[2] + 3 and o[0] < box[2] + 3 and box[1] < o[3] + 3 and o[1] < box[3] + 3
                # Leader from the marker edge to the label edge: clear of other markers and other leaders
                sx, sy = mark_x[i] + dx * R, mark_y[i] + dy * R
                tt = np.linspace(0, 1, 25)
                seg_x, seg_y = sx + (cx - sx) * tt, sy + (cy - sy) * tt
                others = valid[valid != i]
                dist = np.hypot(seg_x[:, None] - mark_x[others], seg_y[:, None] - mark_y[others])
                hits += np.sum(dist.min(axis=0) < R)
                for px1, py1, px2, py2 in leaders:
                    d1 = (cx - sx) * (py1 - sy) - (cy - sy) * (px1 - sx)
                    d2 = (cx - sx) * (py2 - sy) - (cy - sy) * (px2 - sx)
                    d3 = (px2 - px1) * (sy - py1) - (py2 - py1) * (sx - px1)
                    d4 = (px2 - px1) * (cy - py1) - (py2 - py1) * (cx - px1)
                    hits += d1 * d2 < 0 and d3 * d4 < 0
                cost = 1000 * hits + gap + 8 * abs(dy) + 14 * v
                if best is None or cost < best[0]:
                    best = (cost, lines, box, (cx, cy), (sx, sy, cx, cy))
    if best is not None:
        placed.append(best[2])
        leaders.append(best[4])
        label_at[i] = best

fig = go.Figure()

# Phase limits behind everything
for limit in PHASE_LIMITS:
    fig.add_shape(
        type="line",
        x0=limit,
        x1=limit,
        y0=0,
        y1=1,
        yref="paper",
        line={"color": INK_MUTED, "width": 1, "dash": "dot"},
        layer="below",
    )

fig.add_trace(
    go.Scatter(
        x=t_curve,
        y=y_curve,
        mode="lines",
        line={"color": INK, "width": 2.6, "shape": "spline", "smoothing": 1, "simplify": False},
        hoverinfo="skip",
        showlegend=False,
    )
)

for cls in classes:
    rows = points[points[YEARS] == cls]
    fig.add_trace(
        go.Scatter(
            x=rows[POSITION],
            y=rows["height"],
            mode="markers",
            name=str(cls),
            marker={
                "size": MARKER_SIZE,
                "color": class_color[cls],
                "symbol": class_symbol.get(cls, "circle"),
                "line": {"color": PAGE_BG, "width": 1.6},
            },
            customdata=np.column_stack([rows[TECHNOLOGY].astype(str), phase_of[rows.index].astype(str)]),
            hovertemplate="<b>%{customdata[0]}</b><br>Phase: %{customdata[1]}<br>" + f"{YEARS}: {cls}<extra></extra>",
        )
    )

# Technology labels in text ink, tied to their markers by thin muted leaders
for i, (_, lines, _, (cx, cy), _) in label_at.items():
    fig.add_annotation(
        x=points[POSITION].iloc[i],
        y=points["height"].iloc[i],
        text="<br>".join(lines),
        showarrow=True,
        arrowhead=0,
        arrowwidth=1,
        arrowcolor=INK_MUTED,
        standoff=R - 1,
        ax=cx - mark_x[i],
        ay=-(cy - mark_y[i]),
        font={"size": LABEL_SIZE, "color": INK},
        align="center",
    )

# Phase names in one row between the time axis and its title
centres = [(lo + hi) / 2 for lo, hi in zip(bounds[:-1], bounds[1:], strict=True)]
for name, centre in zip(PHASE_NAMES, centres, strict=True):
    fig.add_annotation(
        x=centre,
        y=0,
        yref="paper",
        yanchor="top",
        yshift=-6,
        text=name,
        showarrow=False,
        font={"size": 12, "color": INK_SOFT},
    )

fig.add_annotation(
    x=1,
    y=1,
    xref="paper",
    yref="paper",
    xanchor="right",
    yanchor="top",
    text="<i>Positions are illustrative assessments</i>",
    showarrow=False,
    font={"size": 10, "color": INK_MUTED},
)

title = "Hype Curve of Construction Technology · curve-hype-maturity · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "range": [x_lo, x_hi],
        "title": {"text": "Time", "font": {"size": 12, "color": INK}, "standoff": 26},
        "showticklabels": False,
        "ticks": "",
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1.2,
    },
    yaxis={
        "range": [y_lo, y_hi],
        "title": {"text": "Expectations", "font": {"size": 12, "color": INK}, "standoff": 8},
        "showticklabels": False,
        "ticks": "",
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1.2,
    },
    legend={
        "title": {"text": YEARS, "font": {"size": 11, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.995,
        "y": 0.015,
        "xanchor": "right",
        "yanchor": "bottom",
        "traceorder": "normal",
        "itemclick": False,
        "itemdoubleclick": False,
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
