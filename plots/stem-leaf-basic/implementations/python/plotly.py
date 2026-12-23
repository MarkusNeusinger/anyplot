""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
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

# Imprint palette: all eight positions, one per side in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MONO = "DejaVu Sans Mono, Courier New, monospace"  # equal-width digits so row length reads as frequency
SIDES = 2  # the back-to-back form has one side per group; any other count draws one side

# Columns: set these to your table's column names
AGE = "Traveler age (years)"  # role: value
TOUR = "Tour"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("tour_bookings.csv")
np.random.seed(42)
cruise_ages = np.clip(np.random.normal(63, 8, 26), 42, 84)
trek_ages = np.clip(np.random.gamma(6, 4.2, 24) + 14, 18, 70)
df = pd.DataFrame(
    {
        AGE: np.round(np.concatenate([cruise_ages, trek_ages])),
        TOUR: ["River cruise"] * len(cruise_ages) + ["Backpacking trek"] * len(trek_ages),
    }
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[AGE])
values = rows[AGE].astype(float).to_numpy()
span = float(values.max() - values.min())
exponent = int(np.floor(np.log10(span))) - 1 if span > 0 else 0
leaf_unit = 10.0**exponent
scaled = np.round(values / leaf_unit).astype(int)  # values finer than the leaf unit are rounded to it
rows = rows.assign(stem=scaled // 10, leaf=scaled % 10)
stems = np.arange(rows["stem"].min(), rows["stem"].max() + 1)  # empty stems stay as rows

groups = list(dict.fromkeys(rows[TOUR].dropna())) if TOUR in rows else []
back_to_back = len(groups) == SIDES
sides = list(zip(groups, (-1, 1), strict=False)) if back_to_back else [(None, 1)]

side_rows = {}
for name, direction in sides:
    part = rows if name is None else rows[rows[TOUR] == name]
    side_rows[direction] = part.sort_values(["stem", "leaf"])
longest = max(int(part.groupby("stem").size().max()) for part in side_rows.values())

stem_half = 0.5 + 0.3 * len(str(int(np.abs(stems).max())))
x_right = stem_half + 1 + longest
x_left = -x_right if back_to_back else -stem_half - 0.5

plot_w, plot_h = 800 - 60 - 60, 450 - 70 - 70
digit_size = int(np.clip(0.62 * min(plot_w / (x_right - x_left), plot_h / (len(stems) + 0.6)), 7, 24))

fig = go.Figure()
for name, direction in sides:
    part = side_rows[direction]
    position = part.groupby("stem").cumcount().to_numpy()
    color = IMPRINT_PALETTE[0] if direction == -1 or not back_to_back else IMPRINT_PALETTE[1]
    fig.add_trace(
        go.Scatter(
            x=direction * (stem_half + 0.6 + position),
            y=part["stem"],
            mode="text",
            text=part["leaf"].astype(str),
            textfont={"family": MONO, "size": digit_size, "color": color},
            customdata=part[AGE],
            name=str(name) if name is not None else AGE,
            hovertemplate=f"{AGE}: %{{customdata}}<extra>{name if name is not None else ''}</extra>",
        )
    )

fig.add_trace(
    go.Scatter(
        x=np.zeros(len(stems)),
        y=stems,
        mode="text",
        text=[str(s) for s in stems],
        textfont={"family": MONO, "size": digit_size, "color": INK},
        hoverinfo="skip",
        showlegend=False,
    )
)

for _, direction in sides:
    fig.add_shape(
        type="line",
        x0=direction * stem_half,
        x1=direction * stem_half,
        y0=stems[0] - 0.5,
        y1=stems[-1] + 0.5,
        line={"color": INK_SOFT, "width": 2.5},
    )

# Group names above each side, colored like their leaves
for name, direction in sides:
    if name is None:
        continue
    color = IMPRINT_PALETTE[0] if direction == -1 else IMPRINT_PALETTE[1]
    fig.add_annotation(
        x=direction * (stem_half + 0.4),
        y=stems[0] - 0.55,
        yanchor="bottom",
        xanchor="right" if direction == -1 else "left",
        text=f"<b>{name}</b>  (n = {len(side_rows[direction])})",
        showarrow=False,
        font={"size": 14, "color": color},
    )

# Reading key built from the median value of the data
example = int(np.round(np.median(scaled)))
decimals = max(0, -exponent)
key_value = f"{example * leaf_unit:,.{decimals}f}"
key = f"Key: {example // 10} | {example % 10} = {key_value}"
if back_to_back:
    key += f"   ·   left side reads {example % 10} | {example // 10} = {key_value}"
key += f"   ·   {AGE}"
fig.add_annotation(
    x=0.5,
    y=-0.04,
    xref="paper",
    yref="paper",
    yanchor="top",
    text=key,
    showarrow=False,
    font={"family": MONO, "size": 12, "color": INK_SOFT},
)

# Style
title = "stem-leaf-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 60, "r": 60, "t": 70, "b": 70},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    xaxis={"visible": False, "range": [x_left, x_right], "fixedrange": True},
    yaxis={"visible": False, "range": [stems[-1] + 0.6, stems[0] - 0.9], "fixedrange": True},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
