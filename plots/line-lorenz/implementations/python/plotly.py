""" anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per curve in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
EQUALITY_LABEL = "Line of equality"
EQUALITY_LABEL_AT = 0.5  # the label sits halfway along the diagonal of the 0-to-1 square
FILL_ALPHA = 0.11


def rgba(hex_color, alpha):
    """Hex colour to an rgba() string with the given opacity."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


# Columns: set these to your table's column names
STAGE = "Household income"  # role: group
HOUSEHOLD_SHARE = "Cumulative share of households, poorest first"  # role: population_share
INCOME_SHARE = "Cumulative share of income"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("lorenz.csv")
# Invented city of Ravensmoor: 60 sampled households, their market income, the income left
# after the city's progressive income tax, and after the tax plus housing and transit support
np.random.seed(42)
market = np.sort(np.random.lognormal(mean=10.4, sigma=0.85, size=60))
after_tax = market - 0.32 * np.clip(market - 30000, 0, None)
after_support = after_tax + 4200
stages = {
    "Market income": market,
    "After city income tax": after_tax,
    "After tax, housing and transit support": after_support,
}
rows = []
for stage, incomes in stages.items():
    incomes = np.sort(incomes)
    households = np.arange(len(incomes) + 1) / len(incomes)
    income = np.concatenate([[0.0], np.cumsum(incomes) / incomes.sum()])
    rows.append(pd.DataFrame({STAGE: stage, HOUSEHOLD_SHARE: households, INCOME_SHARE: income}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
fig = go.Figure()

for i, (stage, curve) in enumerate(df.groupby(STAGE, sort=False)):
    curve = curve.dropna(subset=[HOUSEHOLD_SHARE, INCOME_SHARE]).sort_values(HOUSEHOLD_SHARE)
    gini = 1 - 2 * np.trapezoid(curve[INCOME_SHARE], curve[HOUSEHOLD_SHARE])
    color = IMPRINT_PALETTE[i]
    fig.add_trace(
        go.Scatter(
            x=curve[HOUSEHOLD_SHARE],
            y=curve[INCOME_SHARE],
            mode="lines+markers",
            name=f"{stage} · Gini {gini:.2f}",
            line={"color": color, "width": 3.5},
            marker={"color": color, "size": 5},
            fill="toself",
            fillcolor=rgba(color, FILL_ALPHA),
            cliponaxis=False,
            hovertemplate=(
                f"<b>{stage}</b><br>Poorest %{{x:.0%}} of households<br>receive %{{y:.1%}} of income"
                f"<br>Gini {gini:.2f}<extra></extra>"
            ),
        )
    )

fig.add_trace(
    go.Scatter(
        x=[0, 1],
        y=[0, 1],
        mode="lines",
        name=EQUALITY_LABEL,
        line={"color": INK, "width": 2.5, "dash": "dash"},
        hoverinfo="skip",
    )
)
fig.add_annotation(
    x=EQUALITY_LABEL_AT,
    y=EQUALITY_LABEL_AT,
    text=EQUALITY_LABEL,
    showarrow=False,
    textangle=-45,
    yshift=14,
    xshift=-14,
    font={"size": 12, "color": INK_SOFT},
)

# Style
title = "Ravensmoor Household Income · line-lorenz · python · plotly · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16
axis_style = {
    "range": [0, 1],
    "dtick": 0.2,
    "tickformat": ".0%",
    "tickfont": {"size": 10, "color": INK_SOFT},
    "gridcolor": GRID,
    "linecolor": INK_SOFT,
    "zeroline": False,
    "showline": True,
    "ticks": "",
    "constrain": "domain",
}
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin={"l": 70, "r": 30, "t": 60, "b": 60},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis=dict(title={"text": HOUSEHOLD_SHARE, "font": {"size": 12, "color": INK}}, **axis_style),
    yaxis=dict(
        title={"text": INCOME_SHARE, "font": {"size": 12, "color": INK}}, scaleanchor="x", scaleratio=1, **axis_style
    ),
    legend={
        "title": {"text": STAGE, "font": {"size": 10, "color": INK}},
        "x": 0.03,
        "y": 0.97,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
