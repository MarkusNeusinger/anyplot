"""anyplot.ai
forest-basic: Meta-Analysis Forest Plot
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import statsmodels.api as sm
from scipy.stats import norm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1: the studies are the one data series
ANYPLOT_NEUTRAL = INK  # semantic anchor for totals: the pooled diamond

# Constants
NULL_EFFECT = 0
CI_LEVEL = 0.95  # confidence level of every interval in the table

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Hedges' g of the delayed test score (95% CI)"  # role: effect_size
CI_LOWER = "95% CI lower bound (g)"  # role: ci_lower
CI_UPPER = "95% CI upper bound (g)"  # role: ci_upper
WEIGHT = "Random-effects weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
effects = np.array([1.25, 1.12, 0.98, 0.86, 0.74, 0.62, 0.55, 0.45, 0.40, 0.33, 0.24, 0.15, 0.08, 0.02])
half_widths = np.array([0.15, 0.40, 0.10, 0.30, 0.20, 0.45, 0.12, 0.50, 0.16, 0.25, 0.14, 0.35, 0.18, 0.22])
df = pd.DataFrame(
    {
        STUDY: [
            "Jokinen 2021",
            "Kaya 2008",
            "Moreau 2015",
            "Okafor 2019",
            "Lindqvist 2012",
            "Tanaka 2017",
            "Brandt 2022",
            "Silva 2010",
            "Weber 2016",
            "Novak 2014",
            "Haddad 2020",
            "Varga 2006",
            "Ito 2023",
            "Reyes 2009",
        ],
        EFFECT: effects,
        CI_LOWER: effects - half_widths,
        CI_UPPER: effects + half_widths,
    }
)

# Plot: reads only df and the constants above; a study with a missing value has no row to draw
studies = df.dropna(subset=[EFFECT, CI_LOWER, CI_UPPER]).sort_values(EFFECT, ascending=False)

# Pooled estimate: DerSimonian-Laird random effects, each study's variance read off its interval width
z = norm.ppf(0.5 + CI_LEVEL / 2)
variance = (((studies[CI_UPPER] - studies[CI_LOWER]).abs() / (2 * z)) ** 2).clip(lower=1e-9)
combined = sm.stats.combine_effects(studies[EFFECT], variance, method_re="dl")
pooled = combined.summary_frame(alpha=1 - CI_LEVEL)
pooled_effect, pooled_lower, pooled_upper = pooled.loc["random effect", ["eff", "ci_low", "ci_upp"]]
studies = studies.copy()
weight_column = (
    "w_re" if combined.tau2 > 0 else "w_fe"
)  # tau2 is clipped at 0: no between-study variance, equal to fixed weights
studies[WEIGHT] = 100 * pooled[weight_column].iloc[: len(studies)].to_numpy()

# Rows: studies top to bottom in table order, the pooled diamond a row and a half below the last one
width, height = 800, 450
margin = {"l": 160, "r": 90, "t": 80, "b": 90}
study_rows = np.arange(len(studies), 0, -1, dtype=float)
pooled_row = -0.5
row_px = (height - margin["t"] - margin["b"]) / (len(studies) + 2)

# Axis span: every interval, the null line and the diamond, padded on both sides
lowest = min(studies[CI_LOWER].min(), pooled_lower, NULL_EFFECT)
highest = max(studies[CI_UPPER].max(), pooled_upper, NULL_EFFECT)
pad = 0.06 * (highest - lowest)

fig = go.Figure()

# Studies: square marker at the effect, area proportional to weight, whisker over the interval
largest_marker = min(18, 0.8 * row_px)
fig.add_trace(
    go.Scatter(
        x=studies[EFFECT],
        y=study_rows,
        mode="markers",
        marker={
            "symbol": "square",
            "color": BRAND,
            "size": studies[WEIGHT],
            "sizemode": "area",
            "sizeref": 2 * studies[WEIGHT].max() / largest_marker**2,
            "sizemin": 4,
            "opacity": 1,
            "line": {"width": 0},
        },
        error_x={
            "type": "data",
            "symmetric": False,
            "array": studies[CI_UPPER] - studies[EFFECT],
            "arrayminus": studies[EFFECT] - studies[CI_LOWER],
            "color": BRAND,
            "thickness": 2,
            "width": 0,
        },
        customdata=studies[[STUDY, CI_LOWER, CI_UPPER, WEIGHT]],
        hovertemplate="<b>%{customdata[0]}</b><br>g = %{x:.2f} [%{customdata[1]:.2f}, %{customdata[2]:.2f}]"
        "<br>Weight %{customdata[3]:.1f}%<extra></extra>",
        showlegend=False,
    )
)

# Pooled diamond: centred on the estimate, tips at the pooled interval's bounds
fig.add_trace(
    go.Scatter(
        x=[pooled_lower, pooled_effect, pooled_upper, pooled_effect, pooled_lower],
        y=[pooled_row, pooled_row + 0.42, pooled_row, pooled_row - 0.42, pooled_row],
        mode="lines",
        fill="toself",
        fillcolor=ANYPLOT_NEUTRAL,
        line={"color": ANYPLOT_NEUTRAL, "width": 1},
        hoveron="fills",
        hovertemplate=f"<b>Pooled (random effects)</b><br>g = {pooled_effect:.2f} [{pooled_lower:.2f}, {pooled_upper:.2f}]"
        "<extra></extra>",
        showlegend=False,
    )
)

# Null-effect line through every row, with its labels set beside it, never on it
fig.add_vline(x=NULL_EFFECT, line={"color": INK_SOFT, "width": 1.5, "dash": "dash"}, layer="below")
direction_labels = [
    ("No effect", "center", 0, 1, "bottom", 4),
    ("← Massed practice better", "right", -8, 0, "top", -22),
    ("Spaced practice better →", "left", 8, 0, "top", -22),
]
for text, xanchor, xshift, y, yanchor, yshift in direction_labels:
    fig.add_annotation(
        x=NULL_EFFECT,
        y=y,
        yref="paper",
        text=text,
        showarrow=False,
        xanchor=xanchor,
        xshift=xshift,
        yanchor=yanchor,
        yshift=yshift,
        font={"size": 10, "color": INK_MUTED},
    )

# Style
fig.update_layout(
    autosize=False,
    width=width,
    height=height,
    margin=margin,
    title={
        "text": "Test Scores after Spaced Practice · forest-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": EFFECT, "font": {"size": 12, "color": INK}, "standoff": 30},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [lowest - pad, highest + pad],
        "showgrid": True,
        "gridcolor": GRID,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "ticks": "",
    },
    yaxis={
        "tickmode": "array",
        "tickvals": [*study_rows, pooled_row],
        "ticktext": [*studies[STUDY].astype(str), "<b>Pooled (random effects)</b>"],
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [pooled_row - 1, len(studies) + 0.8],
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "ticks": "",
    },
    showlegend=False,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=width, height=height, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
