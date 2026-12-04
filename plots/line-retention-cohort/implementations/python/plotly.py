""" anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: plotly 7.1.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
THRESHOLD = 20  # long-term retention benchmark (percent) drawn as a dashed reference line

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retained Users (%)"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
COHORT_SIZE = "Cohort size (users)"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
# Plateau-based decay: retention(t) = plateau + (100 - plateau) * exp(-steep * t); later cohorts plateau higher.
np.random.seed(42)
cohort_params = [
    ("Jan 2025", 1245, 8, 0.35),
    ("Feb 2025", 1102, 11, 0.33),
    ("Mar 2025", 1380, 14, 0.30),
    ("Apr 2025", 1510, 17, 0.27),
    ("May 2025", 1425, 21, 0.24),
]
weeks = np.arange(0, 13)
frames = []
for name, size, plateau, steep in cohort_params:
    noise = np.random.normal(0, 1.2, len(weeks))
    noise[0] = 0
    retention = np.clip(plateau + (100 - plateau) * np.exp(-steep * weeks) + noise, 0, 100)
    retention[0] = 100.0
    frames.append(pd.DataFrame({WEEK: weeks, RETENTION: retention, COHORT: name, COHORT_SIZE: size}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
groups = list(df.groupby(COHORT, sort=False))
# Older cohorts thinner / less opaque to emphasize recent improvement
line_widths = np.linspace(1.8, 3.0, len(groups))
opacities = np.linspace(0.55, 1.0, len(groups))

fig = go.Figure()

for i, (cohort, rows) in enumerate(groups):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    rgb = tuple(int(color[j : j + 2], 16) for j in (1, 3, 5))
    fill_alpha = 0.04 + i * 0.02

    fig.add_trace(
        go.Scatter(
            x=rows[WEEK],
            y=rows[RETENTION],
            mode="none",
            fill="tozeroy",
            fillcolor=f"rgba({rgb[0]},{rgb[1]},{rgb[2]},{fill_alpha})",
            showlegend=False,
            hoverinfo="skip",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=rows[WEEK],
            y=rows[RETENTION],
            mode="lines+markers",
            name=f"{cohort} (n={rows[COHORT_SIZE].iloc[0]:,})",
            line={"color": color, "width": line_widths[i]},
            marker={"size": 7 + i, "color": color},
            opacity=opacities[i],
        )
    )

# Retention threshold, drawn behind the curves
fig.add_hline(
    y=THRESHOLD,
    line_dash="dash",
    line_color=INK_SOFT,
    line_width=1.5,
    layer="below",
    annotation_text=f"{THRESHOLD}% threshold",
    annotation_position="top left",
    annotation_font={"size": 10, "color": INK_SOFT},
)

# Title — compute fontsize from length (baseline 16px for ~67 chars)
title = "line-retention-cohort · python · plotly · anyplot.ai"
n = len(title)
title_fontsize = max(round(16 * 67 / n) if n > 67 else 16, 11)

# Style
fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": WEEK, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "dtick": 1,
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": RETENTION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, 105],
        "ticksuffix": "%",
        "dtick": 20,
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "yanchor": "top",
        "y": 0.95,
        "xanchor": "right",
        "x": 0.98,
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

# Save
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
