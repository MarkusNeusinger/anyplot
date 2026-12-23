""" anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale, unlabel_rgb


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks: the three stages are ordered steps, so they take steps of it
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)
RAMP_END = 0.85  # the last step stops short of the ramp's near-black / near-white pole

# Constants
EQUALITY_LABEL = "Line of equality"
EQUALITY_LABEL_AT = 0.5  # the label sits halfway along the diagonal of the 0-to-1 square
TINT_SHARE = 0.16  # share of the curve's color in the tint above it; the rest is the page


def tint(rgb_color, page_hex, share):
    """Opaque mix of a curve color over the page: a faint tint that never blends with another fill."""
    page = tuple(int(page_hex[i : i + 2], 16) for i in (1, 3, 5))
    r, g, b = (round(share * c + (1 - share) * p) for c, p in zip(unlabel_rgb(rgb_color), page, strict=True))
    return f"rgb({r},{g},{b})"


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

curves = []
for stage, curve in df.groupby(STAGE, sort=False):
    curve = curve.dropna(subset=[HOUSEHOLD_SHARE, INCOME_SHARE]).sort_values(HOUSEHOLD_SHARE)
    gini = 1 - 2 * np.trapezoid(curve[INCOME_SHARE], curve[HOUSEHOLD_SHARE])
    curves.append((stage, curve, gini))

# One ramp step per stage, in the stages' natural order
steps = [RAMP_END * i / max(len(curves) - 1, 1) for i in range(len(curves))]
colors = sample_colorscale(SEQ_MARKS, steps)

# Gaps first, most unequal curve first: each opaque polygon against the diagonal is painted over by
# the next, so the area directly above a curve keeps only that curve's own tint
for (_, curve, _), color in sorted(zip(curves, colors, strict=True), key=lambda item: -item[0][2]):
    fig.add_trace(
        go.Scatter(
            x=curve[HOUSEHOLD_SHARE],
            y=curve[INCOME_SHARE],
            mode="none",
            fill="toself",
            fillcolor=tint(color, PAGE_BG, TINT_SHARE),
            showlegend=False,
            hoverinfo="skip",
        )
    )

for (stage, curve, gini), color in zip(curves, colors, strict=True):
    fig.add_trace(
        go.Scatter(
            x=curve[HOUSEHOLD_SHARE],
            y=curve[INCOME_SHARE],
            mode="lines+markers",
            name=f"{stage} · Gini {gini:.2f}",
            line={"color": color, "width": 3.5},
            marker={"color": color, "size": 5},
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
