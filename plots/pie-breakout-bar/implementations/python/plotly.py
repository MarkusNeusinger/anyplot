""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: all eight positions, largest slice first, the merged slice takes the next one
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BAR = 4  # how many of the smallest categories move into the bar
OTHER_LABEL = "Other"
# Shade range of the bar segments, the same in both themes: top lightest; negative mixes toward black, positive toward white
SHADE_RANGE = (0.32, -0.32)


def mix(hex_color, t):
    """Shade a hex color toward white (t > 0) or black (t < 0)."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)
    target = 255.0 if t > 0 else 0.0
    out = rgb + (target - rgb) * abs(t)
    return "#" + "".join(f"{int(round(c)):02X}" for c in out)


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    c = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)], dtype=float) / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def label_ink(fill):
    """The ink of the two that contrasts more with the fill."""
    lum = luminance(fill)
    dark_ratio = (lum + 0.05) / (luminance(DARK_INK) + 0.05)
    light_ratio = (luminance(LIGHT_INK) + 0.05) / (lum + 0.05)
    return DARK_INK if dark_ratio >= light_ratio else LIGHT_INK


# Columns: set these to your table's column names
MATERIAL = "Material"  # role: category
FINDS = "Finds recorded"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("finds.csv")
df = pd.DataFrame(
    {
        MATERIAL: ["Pottery", "Animal bone", "Flint", "Metal", "Glass", "Worked bone", "Shell"],
        FINDS: [3120, 1840, 830, 290, 205, 140, 95],
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[FINDS]).sort_values(FINDS, ascending=False, kind="stable").reset_index(drop=True)
data[MATERIAL] = data[MATERIAL].astype(str)
total = data[FINDS].sum()
data["share"] = data[FINDS] / total * 100

# The bar takes the N_BAR smallest; a tie with the last one moved moves too
# The pie keeps at most seven slices, so the merged slice still has a palette color of its own
n_bar = max(min(N_BAR, len(data) - 1), len(data) - (len(IMPRINT_PALETTE) - 1))
cutoff = data[FINDS].iloc[len(data) - n_bar]
in_bar = data[FINDS] <= cutoff
pie_rows = data[~in_bar]
bar_rows = data[in_bar]
other_share = bar_rows["share"].sum()

# Geometry in data units: pie of radius 1 at the origin, merged slice centered on 0 degrees
radius = 1.0
explode = 0.07
half = np.radians(other_share * 3.6) / 2
corner_x = explode + radius * np.cos(half)
corner_y = radius * np.sin(half)
bar_height = min(2 * radius, max(1.8 * radius, 2 * corner_y * 1.1))
bar_x0 = 1.5 * radius
bar_width = 0.62 * radius
other_color = IMPRINT_PALETTE[len(pie_rows)]
line_sep = PAGE_BG

fig = go.Figure()
annotations = []

# Pie slices: clockwise from the lower edge of the merged slice, largest first
start = -np.degrees(half)
for i, (name, value, share) in enumerate(zip(pie_rows[MATERIAL], pie_rows[FINDS], pie_rows["share"], strict=True)):
    span = share * 3.6
    theta = np.radians(np.linspace(start, start - span, int(span * 8) + 2))
    xs = np.concatenate([[0], radius * np.cos(theta), [0]])
    ys = np.concatenate([[0], radius * np.sin(theta), [0]])
    color = IMPRINT_PALETTE[i]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            fill="toself",
            mode="lines",
            fillcolor=color,
            line={"color": line_sep, "width": 2, "simplify": False},
            hoveron="fills",
            text=f"{name}: {value:,.0f} ({share:.1f}%)",
            hoverinfo="text",
            showlegend=False,
        )
    )
    mid = np.radians(start - span / 2)
    inside = span >= 28
    r_label = 0.6 * radius if inside else 1.16 * radius
    annotations.append(
        {
            "x": r_label * np.cos(mid),
            "y": r_label * np.sin(mid),
            "text": f"<b>{name}</b><br>{share:.1f}%",
            "showarrow": False,
            "font": {"size": 13, "color": label_ink(color) if inside else INK},
        }
    )
    start -= span

# Merged slice, pulled out toward the bar
theta = np.linspace(-half, half, int(np.degrees(2 * half) * 8) + 2)
xs = np.concatenate([[explode], explode + radius * np.cos(theta), [explode]])
ys = np.concatenate([[0], radius * np.sin(theta), [0]])
fig.add_trace(
    go.Scatter(
        x=xs,
        y=ys,
        fill="toself",
        mode="lines",
        fillcolor=other_color,
        line={"width": 0, "simplify": False},
        hoveron="fills",
        text=f"{OTHER_LABEL}: {bar_rows[FINDS].sum():,.0f} ({other_share:.1f}%)",
        hoverinfo="text",
        showlegend=False,
    )
)
annotations.append(
    {
        "x": explode + 0.66 * radius,
        "y": 0,
        "text": f"<b>{OTHER_LABEL}</b><br>{other_share:.1f}%",
        "showarrow": False,
        "font": {"size": 13, "color": label_ink(other_color)},
    }
)

# Stacked bar: largest on top, shades of the merged slice's color
shades = [mix(other_color, t) for t in np.linspace(SHADE_RANGE[0], SHADE_RANGE[1], len(bar_rows))]
top = bar_height / 2
outside = []
for j, (name, value, share) in enumerate(zip(bar_rows[MATERIAL], bar_rows[FINDS], bar_rows["share"], strict=True)):
    seg = bar_height * share / other_share
    y0, y1 = top - seg, top
    seg_top = top
    fig.add_trace(
        go.Scatter(
            x=[bar_x0, bar_x0 + bar_width, bar_x0 + bar_width, bar_x0, bar_x0],
            y=[y0, y0, y1, y1, y0],
            fill="toself",
            mode="lines",
            fillcolor=shades[j],
            line={"width": 0},
            hoveron="fills",
            text=f"{name}: {value:,.0f} ({share:.1f}% of all)",
            hoverinfo="text",
            showlegend=False,
        )
    )
    label = f"<b>{name}</b><br>{share:.1f}%"
    if seg >= 0.26 * radius:
        annotations.append(
            {
                "x": bar_x0 + bar_width / 2,
                "y": (y0 + y1) / 2,
                "text": label,
                "showarrow": False,
                "font": {"size": 13, "color": label_ink(shades[j])},
            }
        )
    else:
        outside.append(((y0 + y1) / 2, label))
    if j > 0:
        fig.add_shape(
            type="line",
            x0=bar_x0,
            x1=bar_x0 + bar_width,
            y0=seg_top,
            y1=seg_top,
            line={"color": line_sep, "width": 1.5},
        )
    top = y0

# Labels of segments too small for their text: right of the bar, spread apart, with a leader line
min_gap = 0.2 * radius
placed = []
for k, (y_mid, _) in enumerate(outside):
    y_text = y_mid if k == 0 else min(y_mid, placed[-1] - min_gap)
    placed.append(y_text)
for (y_mid, label), y_text in zip(outside, placed, strict=True):
    x_text = bar_x0 + bar_width + 0.22 * radius
    fig.add_shape(
        type="line",
        x0=bar_x0 + bar_width,
        y0=y_mid,
        x1=x_text - 0.03 * radius,
        y1=y_text,
        line={"color": INK_MUTED, "width": 1.2},
    )
    annotations.append(
        {
            "x": x_text,
            "y": y_text,
            "text": label,
            "showarrow": False,
            "xanchor": "left",
            "font": {"size": 13, "color": INK},
        }
    )

# Connector lines from the merged slice's rim corners to the bar's near corners
# Connector lines end exactly on the colored corners (the shapes have no outline to cut them off)
for sign in (1, -1):
    fig.add_shape(
        type="line",
        x0=corner_x,
        y0=sign * corner_y,
        x1=bar_x0,
        y1=sign * bar_height / 2,
        line={"color": INK_MUTED, "width": 1.5},
    )

# Style
title = "Excavation Finds by Material · pie-breakout-bar · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16
x_left = -1.15 * radius
x_right = bar_x0 + bar_width + 1.0 * radius
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 30, "r": 30, "t": 60, "b": 30},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial"},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={"range": [x_left, x_right], "visible": False, "showgrid": False, "zeroline": False},
    yaxis={
        "range": [-1.12 * radius, 1.12 * radius],
        "visible": False,
        "showgrid": False,
        "zeroline": False,
        "scaleanchor": "x",
    },
    annotations=annotations,
    showlegend=False,
    hoverlabel={"bgcolor": PAGE_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
