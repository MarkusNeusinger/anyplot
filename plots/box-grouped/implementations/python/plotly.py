"""anyplot.ai
box-grouped: Grouped Box Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TARGET_SCORE = 75  # company-wide performance target

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
LEVEL = "Experience Level"  # role: subcategory
SCORE = "Performance Score (points)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
spread = {
    "Sales": {"Junior": (65, 12), "Mid-Level": (75, 10), "Senior": (85, 8)},
    "Engineering": {"Junior": (60, 15), "Mid-Level": (78, 9), "Senior": (88, 6)},
    "Marketing": {"Junior": (62, 14), "Mid-Level": (72, 11), "Senior": (82, 9)},
    "Support": {"Junior": (58, 13), "Mid-Level": (70, 10), "Senior": (80, 7)},
}
# A few hand-placed extreme scores so every department shows outliers
extra = {("Sales", "Junior"): [35, 95], ("Engineering", "Senior"): [55, 95], ("Marketing", "Mid-Level"): [40, 98]}
rows = []
for dept, levels in spread.items():
    for level, (mean, sd) in levels.items():
        # Scores live on a 0-100 scale, so the draws are capped at 100
        scores = np.append(np.minimum(np.random.normal(mean, sd, 50), 100), extra.get((dept, level), []))
        rows += [(dept, level, score) for score in scores]
df = pd.DataFrame(rows, columns=[DEPARTMENT, LEVEL, SCORE])

# Plot: reads only df and the constants above
fig = go.Figure()
for i, (level, group) in enumerate(df.groupby(LEVEL, sort=False)):
    fig.add_trace(
        go.Box(
            x=group[DEPARTMENT],
            y=group[SCORE],
            name=str(level),
            marker_color=IMPRINT_PALETTE[i],
            boxmean="sd",
            notched=True,
            line={"width": 1.5},
            marker={"size": 8, "opacity": 0.85, "line": {"width": 1, "color": PAGE_BG}},
            boxpoints="outliers",
            jitter=0.4,
            pointpos=0,
        )
    )

# Second storytelling layer — call out the department with the strongest overall performance
best_dept = df.groupby(DEPARTMENT, sort=False)[SCORE].median().idxmax()
fig.add_annotation(
    x=best_dept,
    xref="x",
    y=1.0,
    yref="paper",
    yanchor="bottom",
    text=f"★ {best_dept}: strongest overall performance",
    showarrow=False,
    font={"size": 10, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=4,
)

# Benchmark line for visual hierarchy — flags a company-wide performance target
fig.add_hline(y=TARGET_SCORE, line={"color": INK_SOFT, "width": 1.5, "dash": "dash"})
# Label sits in the gap between the first two department clusters, clear of the boxes
fig.add_annotation(
    x=0.5,
    xref="x",
    y=TARGET_SCORE,
    yref="y",
    text=f"Target: {TARGET_SCORE}",
    showarrow=False,
    yanchor="bottom",
    font={"size": 10, "color": INK_SOFT},
)

# Update layout — canonical 3200x1800 landscape canvas
title_text = "box-grouped · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    title={"text": title_text, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": DEPARTMENT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": False,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": SCORE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": False,
        "zeroline": False,
    },
    legend={
        "title": {"text": LEVEL, "font": {"size": 10, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "borderwidth": 0,
        "x": 1.02,
        "y": 1,
        "xanchor": "left",
        "yanchor": "top",
    },
    boxmode="group",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 140, "t": 90, "b": 70},
)

# Save as PNG and HTML — hard target: 3200x1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
