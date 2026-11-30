"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — position 1 colors every row (basic variant: one icon, one color)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_ICONS = 8  # longest row, in icons; the unit value follows from the data
CANVAS_W, CANVAS_H = 800, 450
MARGIN = {"l": 110, "r": 40, "t": 70, "b": 40}
ICON_SIZE = 0.8  # icon edge as a share of its grid cell
TITLE = "Fruit Production · pictogram-basic · python · plotly · anyplot.ai"

# Column names
CATEGORY = "Fruit"  # role: category
VALUE = "Production (thousand tonnes)"  # role: value

# Data — fruit production (thousands of tonnes)
df = pd.DataFrame({CATEGORY: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], VALUE: [35, 22, 18, 12, 10]})

# Plot
df = df.dropna()
n_rows = len(df)
# One icon carries the smallest 1-2-5 step that keeps the longest row within MAX_ICONS
magnitude = 10 ** math.floor(math.log10(df[VALUE].max() / MAX_ICONS))
UNIT = next(m * magnitude for m in (1, 2, 5, 10) if df[VALUE].max() / (m * magnitude) <= MAX_ICONS)
plot_w = CANVAS_W - MARGIN["l"] - MARGIN["r"]
plot_h = CANVAS_H - MARGIN["t"] - MARGIN["b"]
x_span = plot_w / plot_h * n_rows  # one grid cell is square on screen
pad = (1 - ICON_SIZE) / 2
title_fontsize = round(16 * min(1.0, 67 / len(TITLE)))

fig = go.Figure()
hover_x, hover_y, hover_text = [], [], []

for row, (cat, val) in enumerate(zip(df[CATEGORY], df[VALUE], strict=True)):
    n_full = int(val // UNIT)
    fraction = (val % UNIT) / UNIT
    n_cells = n_full + (1 if fraction > 0 else 0)

    for i in range(n_cells):
        share = 1.0 if i < n_full else fraction
        if share < 1.0:  # outline of the whole icon, so the cut one reads as part of it
            fig.add_shape(
                type="rect",
                x0=i + pad,
                x1=i + pad + ICON_SIZE,
                y0=row - ICON_SIZE / 2,
                y1=row + ICON_SIZE / 2,
                line={"color": INK_MUTED, "width": 1, "dash": "dot"},
                fillcolor="rgba(0,0,0,0)",
            )
        fig.add_shape(
            type="rect",
            x0=i + pad,
            x1=i + pad + ICON_SIZE * share,
            y0=row - ICON_SIZE / 2,
            y1=row + ICON_SIZE / 2,
            line={"width": 0},
            fillcolor=IMPRINT_PALETTE[0],
        )

    fig.add_annotation(
        x=n_cells + 0.1,
        y=row,
        text=f"{val}k",
        showarrow=False,
        font={"size": 18, "color": INK_SOFT, "family": "Arial"},
        xanchor="left",
    )
    hover_x.append(n_cells / 2)
    hover_y.append(row)
    hover_text.append(f"<b>{cat}</b><br>{val}k tonnes<br>{val / UNIT:.1f} icons")

# Invisible points carry the hover text for each row
fig.add_trace(
    go.Scatter(
        x=hover_x,
        y=hover_y,
        mode="markers",
        marker={"size": 40, "opacity": 0},
        text=hover_text,
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    )
)

# Unit legend: the same square icon the rows use, in the free space beside the shortest row
legend_row = n_rows - 1
legend_x = x_span - 3.6
fig.add_shape(
    type="rect",
    x0=legend_x,
    x1=legend_x + ICON_SIZE,
    y0=legend_row - ICON_SIZE / 2,
    y1=legend_row + ICON_SIZE / 2,
    line={"width": 0},
    fillcolor=IMPRINT_PALETTE[0],
)
fig.add_annotation(
    x=legend_x + ICON_SIZE + 0.15,
    y=legend_row,
    text=f"= {UNIT}k tonnes",
    showarrow=False,
    font={"size": 18, "color": INK, "family": "Arial"},
    xanchor="left",
)

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": TITLE,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "showline": False, "range": [0, x_span]},
    yaxis={
        "tickvals": list(range(n_rows)),
        "ticktext": df[CATEGORY].tolist(),
        "tickfont": {"size": 20, "color": INK_SOFT, "family": "Arial"},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "range": [n_rows - 0.5, -0.5],
    },
    margin=MARGIN,
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 14, "font_family": "Arial", "font_color": INK},
)

# Save — landscape 3200×1800 (width=800 height=450 scale=4)
fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
