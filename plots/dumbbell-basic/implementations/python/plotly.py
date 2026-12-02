""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome tokens (Imprint style guide)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette data colors (theme-independent)
BEFORE_COLOR = "#009E73"  # position 1 — first categorical series
AFTER_COLOR = "#C475FD"  # position 2 — second series

# Column names
DEPARTMENT = "Department"  # role: category
BEFORE = "Before"  # role: start_value
AFTER = "After"  # role: end_value

# Data: employee satisfaction scores before and after policy changes
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Engineering",
            "Sales",
            "Marketing",
            "Customer Support",
            "Finance",
            "Human Resources",
            "Operations",
            "Product",
            "Legal",
        ],
        BEFORE: [62, 71, 58, 45, 68, 52, 64, 73, 70],
        AFTER: [78, 82, 75, 69, 74, 71, 79, 85, 67],
    }
)
df = df.iloc[(df[AFTER] - df[BEFORE]).argsort(kind="stable")].reset_index(drop=True)

# Plot
fig = go.Figure()

# Thin connecting line per department, spanning exactly the gap between the two dots
for department, start, end in zip(df[DEPARTMENT], df[BEFORE], df[AFTER], strict=True):
    fig.add_trace(
        go.Scatter(
            x=[start, end],
            y=[department, department],
            mode="lines",
            line={"color": INK_SOFT, "width": 1.5},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Start and end dots
for column, color in ((BEFORE, BEFORE_COLOR), (AFTER, AFTER_COLOR)):
    fig.add_trace(
        go.Scatter(
            x=df[column],
            y=df[DEPARTMENT],
            mode="markers",
            marker={"size": 14, "color": color, "line": {"color": PAGE_BG, "width": 2}},
            name=column,
            hovertemplate=f"<b>%{{y}}</b><br>{column}: %{{x}}/100<extra></extra>",
        )
    )

# Difference labels to the right of each dumbbell
annotations = [
    {
        "x": max(start, end) + 1.5,
        "y": department,
        "text": f"{end - start:+.0f} pts",
        "showarrow": False,
        "font": {"size": 11, "color": INK_SOFT},
        "xanchor": "left",
        "yanchor": "middle",
    }
    for department, start, end in zip(df[DEPARTMENT], df[BEFORE], df[AFTER], strict=True)
]

fig.update_layout(
    autosize=False,
    title={
        "text": "Employee Satisfaction · dumbbell-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": "Satisfaction score (out of 100)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [df[[BEFORE, AFTER]].min().min() - 10, df[[BEFORE, AFTER]].max().max() + 15],
        "gridcolor": GRID,
        "gridwidth": 1,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "showgrid": True,
    },
    yaxis={
        "title": {"text": DEPARTMENT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "showgrid": False,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.02,
        "xanchor": "center",
        "x": 0.5,
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    annotations=annotations,
    margin={"l": 150, "r": 90, "t": 100, "b": 60},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
