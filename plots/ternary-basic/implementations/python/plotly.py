""" anyplot.ai
ternary-basic: Basic Ternary Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LEADER = "Market Leader (%)"  # role: component_a
CHALLENGER = "Challenger (%)"  # role: component_b
NICHE = "Niche Player (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("shares.csv")
# Market share of three player types across 60 markets; each row sums to 100.
rng = np.random.default_rng(42)
shares = rng.dirichlet([9.0, 5.0, 3.0], size=60) * 100
df = pd.DataFrame({LEADER: shares[:, 0], CHALLENGER: shares[:, 1], NICHE: shares[:, 2]})

# Plot: reads only df and the constants above
title_text = "Market Share by Player Type · ternary-basic · python · plotly · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title_text)))


def axis_style(label, ticks=range(0, 101, 20)):
    return {
        "title": {"text": label, "font": {"size": 12, "color": INK}},
        "tickmode": "array",
        "tickvals": list(ticks),
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linewidth": 2,
        "linecolor": INK_SOFT,
        "gridwidth": 1,
        "gridcolor": GRID,
    }


fig = go.Figure(
    go.Scatterternary(
        a=df[LEADER],
        b=df[CHALLENGER],
        c=df[NICHE],
        mode="markers",
        marker={
            "symbol": "circle",
            "size": 14,
            "color": IMPRINT_PALETTE[0],
            "opacity": 0.8,
            "line": {"width": 1.5, "color": PAGE_BG},
        },
        hovertemplate=f"{LEADER[:-4]}: %{{a:.1f}}%<br>{CHALLENGER[:-4]}: %{{b:.1f}}%<br>{NICHE[:-4]}: %{{c:.1f}}%<extra></extra>",
    )
)

fig.update_layout(
    autosize=False,
    title={"text": title_text, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    ternary={
        "sum": 100,
        "aaxis": axis_style(LEADER),
        "baxis": axis_style(CHALLENGER, range(20, 101, 20)),
        "caxis": axis_style(NICHE, range(20, 101, 20)),
        "bgcolor": PAGE_BG,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=False,
    margin={"l": 90, "r": 90, "t": 80, "b": 60},
)

# Save outputs — hard target 3200x1800, see prompts/library/plotly.md "Canvas"
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
