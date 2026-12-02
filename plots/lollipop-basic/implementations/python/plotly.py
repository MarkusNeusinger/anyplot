"""anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1, the single series

# Columns: set these to your table's column names
GENRE = "Content Genre"  # role: category
HOURS = "Watch Hours (thousands/month)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("hours.csv")
df = pd.DataFrame(
    {
        GENRE: [
            "Drama",
            "Comedy",
            "Thriller",
            "Action",
            "Documentary",
            "Animation",
            "Romance",
            "Horror",
            "Reality TV",
            "Sci-Fi",
        ],
        HOURS: [3840, 2970, 2450, 2180, 1820, 1540, 1280, 990, 820, 650],
    }
)

# Plot
# One trace for all stems: each stem is (genre, 0) -> (genre, value), separated by None
stem_x, stem_y = [], []
for genre, hours in zip(df[GENRE], df[HOURS], strict=True):
    stem_x.extend([genre, genre, None])
    stem_y.extend([0, hours, None])

fig = go.Figure()
fig.add_trace(
    go.Scatter(x=stem_x, y=stem_y, mode="lines", line={"color": BRAND, "width": 3}, showlegend=False, hoverinfo="skip")
)
fig.add_trace(
    go.Scatter(
        x=df[GENRE],
        y=df[HOURS],
        mode="markers",
        marker={"color": BRAND, "size": 22, "line": {"color": PAGE_BG, "width": 2.5}, "symbol": "circle"},
        showlegend=False,
        hovertemplate="<b>%{x}</b><br>%{y:,.0f}k hours/month<extra></extra>",
        cliponaxis=False,
    )
)

# Title fontsize scaled for length (plotly default 16px, floor 11px)
title_text = "Streaming Hours by Genre · lollipop-basic · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title_text)))

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": title_text,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    xaxis={
        "title": {"text": GENRE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickangle": -35,
        "showgrid": False,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "ticklen": 6,
    },
    yaxis={
        "title": {"text": HOURS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": ",.0f",
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "zerolinewidth": 1.5,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "range": [0, df[HOURS].max() * 1.12],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Inter, system-ui, sans-serif"},
    margin={"l": 110, "r": 60, "t": 50, "b": 110},
    showlegend=False,
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 14}},
)

# Save — canonical 3200×1800 landscape canvas
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
