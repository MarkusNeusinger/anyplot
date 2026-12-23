""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import norm


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the distribution the curve is drawn from and the clinical cut-offs
MEAN_WEIGHT = 3.4  # kg, mean birth weight of term singletons
SD_WEIGHT = 0.45  # kg, standard deviation
LOW_CUTOFF = 2.5  # kg, low birth weight lies below this value
HIGH_CUTOFF = 4.0  # kg, macrosomia lies above this value

# Columns: set these to your table's column names
BIRTH_WEIGHT = "Birth weight (kg)"  # role: x
DENSITY = "Probability density (per kg)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("normal_curve.csv")
grid = np.linspace(MEAN_WEIGHT - 4 * SD_WEIGHT, MEAN_WEIGHT + 4 * SD_WEIGHT, 401)
weights = np.union1d(grid, [LOW_CUTOFF, HIGH_CUTOFF])
df = pd.DataFrame({BIRTH_WEIGHT: weights, DENSITY: norm.pdf(weights, MEAN_WEIGHT, SD_WEIGHT)})

# Plot: reads only df and the constants above
curve = df.dropna().sort_values(BIRTH_WEIGHT)
x = curve[BIRTH_WEIGHT].to_numpy()
y = curve[DENSITY].to_numpy()
peak = np.nanmax(y)
p_low = norm.cdf(LOW_CUTOFF, MEAN_WEIGHT, SD_WEIGHT)
p_high = norm.sf(HIGH_CUTOFF, MEAN_WEIGHT, SD_WEIGHT)
low_color, high_color = IMPRINT_PALETTE[0], IMPRINT_PALETTE[1]


def segment(lo, hi):
    """Curve points between lo and hi, with the end points interpolated so the fill starts exactly there."""
    inside = (x > lo) & (x < hi)
    ends = np.clip([lo, hi], x.min(), x.max())
    xs = np.concatenate([[ends[0]], x[inside], [ends[1]]])
    return xs, np.interp(xs, x, y)


fig = go.Figure()
for (lo, hi), color in [((-np.inf, LOW_CUTOFF), low_color), ((HIGH_CUTOFF, np.inf), high_color)]:
    xs, ys = segment(lo, hi)
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"width": 0, "color": color, "simplify": False},
            fill="tozeroy",
            fillcolor=color,
            opacity=0.75,
            hovertemplate="%{x:.2f} kg<extra></extra>",
            showlegend=False,
        )
    )

fig.add_trace(
    go.Scatter(
        x=x,
        y=y,
        mode="lines",
        line={"width": 3, "color": INK, "simplify": False},
        hovertemplate="Birth weight %{x:.2f} kg<br>Density %{y:.3f} per kg<extra></extra>",
        showlegend=False,
    )
)

# Cut-off lines from zero to the curve, so each fill visibly starts at its cut-off
for cut in (LOW_CUTOFF, HIGH_CUTOFF):
    fig.add_shape(
        type="line", x0=cut, x1=cut, y0=0, y1=peak * 1.08, line={"color": INK_SOFT, "width": 1.5, "dash": "dash"}
    )
    fig.add_annotation(
        x=cut,
        y=peak * 1.08,
        text=f"{cut:.2f} kg",
        showarrow=False,
        yanchor="bottom",
        font={"size": 11, "color": INK_SOFT},
    )

# Probability labels, one per tail, pointing into the shaded region
for cut, prob, color, name, side in [
    (LOW_CUTOFF, p_low, low_color, f"Low birth weight<br>below {LOW_CUTOFF:.2f} kg", -1),
    (HIGH_CUTOFF, p_high, high_color, f"Macrosomia<br>above {HIGH_CUTOFF:.2f} kg", 1),
]:
    tip = cut + side * 0.25 * SD_WEIGHT
    fig.add_annotation(
        x=tip,
        y=norm.pdf(tip, MEAN_WEIGHT, SD_WEIGHT) * 0.45,
        ax=MEAN_WEIGHT + side * 3.1 * SD_WEIGHT,
        ay=peak * 0.6,
        axref="x",
        ayref="y",
        text=f"{name}<br><b>{prob:.2%}</b> of births (this tail)",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1.5,
        arrowcolor=color,
        xanchor="center",
        align="center",
        font={"size": 12, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=color,
        borderwidth=2,
        borderpad=6,
    )

fig.add_annotation(
    x=MEAN_WEIGHT,
    y=peak * 0.4,
    text=f"Both tails together<br><b>{p_low + p_high:.2%}</b>",
    showarrow=False,
    font={"size": 12, "color": INK},
)

# Style
title = "Term Birth Weight · density-normal-shaded · python · plotly · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))
sd_steps = MEAN_WEIGHT + SD_WEIGHT * np.arange(-4, 5)
sd_names = ["−4σ", "−3σ", "−2σ", "−1σ", "μ", "+1σ", "+2σ", "+3σ", "+4σ"]

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 40, "t": 60, "b": 70},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    xaxis={
        "title": {"text": BIRTH_WEIGHT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": sd_steps,
        "ticktext": [f"{v:.2f}<br>{s}" for v, s in zip(sd_steps, sd_names, strict=True)],
        "range": [x.min(), x.max()],
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "ticks": "",
    },
    yaxis={
        "title": {"text": DENSITY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, peak * 1.18],
        "gridcolor": GRID,
        "showline": True,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "ticks": "",
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
