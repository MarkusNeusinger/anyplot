""" anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import math
import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette position 1 — one color for every row
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ICON_COLOR = IMPRINT_PALETTE[0]

# Constants
UNIT = 5  # value carried by one icon
ICON_W = 0.6  # icon width in x units (the row pitch is 1)
ICON_H = 0.77  # icon height in y units (the row pitch is 1); chosen so the icon reads as a square

FRUIT = "Fruit"  # role: category
PRODUCTION = "Production (thousand tonnes)"  # role: value

# Data — fruit production
df = pd.DataFrame({FRUIT: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], PRODUCTION: [35, 22, 18, 12, 10]})

# Plot
title = "Fruit Production · pictogram-basic · python · plotly · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title)))
max_icons = math.ceil(df[PRODUCTION].max() / UNIT)

fig = go.Figure()
for row, (fruit, value) in enumerate(zip(df[FRUIT], df[PRODUCTION], strict=True)):
    # One filled polygon per icon; the last icon is cut to the fraction of its width
    xs, ys = [], []
    for k in range(math.ceil(value / UNIT)):
        fill = min(1.0, (value - k * UNIT) / UNIT)
        x0, x1 = k, k + ICON_W * fill
        y0, y1 = row - ICON_H / 2, row + ICON_H / 2
        xs += [x0, x1, x1, x0, x0, None]
        ys += [y0, y0, y1, y1, y0, None]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            fill="toself",
            fillcolor=ICON_COLOR,
            line={"color": ICON_COLOR, "width": 0},
            hoveron="fills",
            text=f"<b>{fruit}</b><br>{value}k tonnes",
            hoverinfo="text",
            name=f"1 icon = {UNIT}k tonnes",
            showlegend=False,
        )
    )

# Legend entry: a square marker, the same shape as the icons
fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="markers",
        marker={"symbol": "square", "size": 20, "color": ICON_COLOR},
        name=f"1 icon = {UNIT}k tonnes",
        hoverinfo="skip",
    )
)

# Value labels at the end of each row
fig.add_trace(
    go.Scatter(
        x=[
            math.ceil(v / UNIT) - 1 + ICON_W * min(1.0, (v - (math.ceil(v / UNIT) - 1) * UNIT) / UNIT) + 0.2
            for v in df[PRODUCTION]
        ],
        y=list(range(len(df))),
        mode="text",
        text=[f"{v}k" for v in df[PRODUCTION]],
        textposition="middle right",
        textfont={"size": 20, "color": INK_SOFT, "family": "Arial"},
        hoverinfo="skip",
        showlegend=False,
    )
)

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial"},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "range": [-0.3, max_icons + 0.9],
    },
    yaxis={
        "tickvals": list(range(len(df))),
        "ticktext": list(df[FRUIT]),
        "tickfont": {"size": 20, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "range": [len(df) - 0.5, -0.5],
    },
    legend={
        "orientation": "h",
        "x": 0.0,
        "xanchor": "left",
        "y": -0.04,
        "yanchor": "top",
        "font": {"size": 18, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"t": 60, "b": 90, "l": 130, "r": 40},
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 14, "font_family": "Arial", "font_color": INK},
)

# Save — landscape 3200×1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
