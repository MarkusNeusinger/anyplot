""" anyplot.ai
scatter-basic: Basic Scatter Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 is the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
STUDY_HOURS = "Study time (h per day)"  # role: x
EXAM_SCORE = "Exam score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("exam.csv")
np.random.seed(42)
n_students = 180
study_hours = np.random.uniform(1, 10, n_students)
exam_scores = 45 + study_hours * 5 + np.random.randn(n_students) * 8
df = pd.DataFrame({STUDY_HOURS: study_hours, EXAM_SCORE: np.clip(exam_scores, 0, 100)})

# Plot
fig = go.Figure(
    go.Scatter(
        x=df[STUDY_HOURS],
        y=df[EXAM_SCORE],
        mode="markers",
        marker={"size": 10, "color": IMPRINT_PALETTE[0], "opacity": 0.7, "line": {"width": 1.2, "color": ELEVATED_BG}},
        hovertemplate=f"<b>{STUDY_HOURS}</b>: %{{x:.1f}}<br><b>{EXAM_SCORE}</b>: %{{y:.1f}}<extra></extra>",
    )
)

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "scatter-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": STUDY_HOURS, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
    },
    yaxis={
        "title": {"text": EXAM_SCORE, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Inter, Helvetica Neue, Arial, sans-serif"},
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    showlegend=False,
    hovermode="closest",
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 13}, "align": "left"},
)

# Save: landscape 3200×1800 (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={"displaylogo": False, "toImageButtonOptions": {"format": "png", "filename": "scatter-basic-plotly"}},
)
