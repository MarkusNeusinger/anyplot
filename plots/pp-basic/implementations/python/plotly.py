""" anyplot.ai
pp-basic: Probability-Probability (P-P) Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
BRAND = "#009E73"  # brand green — within-range points (first categorical series)
NEUTRAL = INK  # totals / baseline / reference line (theme-adaptive)
MUTED = INK_MUTED  # confidence-band fill (theme-adaptive)

# Column constants
OBSERVED = "Observed value"  # role: observed
DISTRIBUTION = "Theoretical distribution"  # role: theoretical_distribution

# Data: replace this block with your own table, for example df = pd.read_csv("sample.csv")
rng = np.random.default_rng(42)
sample = rng.normal(loc=50, scale=10, size=200) + rng.exponential(scale=2, size=200)
df = pd.DataFrame({OBSERVED: sample, DISTRIBUTION: "normal"})

# Plot
observed_sorted = np.sort(df[OBSERVED].dropna().to_numpy())
n = len(observed_sorted)

# Empirical CDF with the plotting position i/(n+1); theoretical CDF of the fitted normal
empirical_cdf = np.arange(1, n + 1) / (n + 1)
mu, sigma = stats.norm.fit(observed_sorted)
theoretical_cdf = stats.norm.cdf(observed_sorted, loc=mu, scale=sigma)

# 95% Kolmogorov-Smirnov envelope around the diagonal
ks_band = 1.36 / np.sqrt(n)
diag = np.linspace(0, 1, 200)

fig = go.Figure()

# Confidence envelope, fainter than the points
fig.add_trace(
    go.Scatter(
        x=np.concatenate([diag, diag[::-1]]),
        y=np.concatenate([diag + ks_band, (diag - ks_band)[::-1]]),
        fill="toself",
        fillcolor="rgba(107,106,99,0.12)" if THEME == "light" else "rgba(168,167,159,0.12)",
        line={"width": 0},
        name="95% KS confidence band",
        hoverinfo="skip",
    )
)

# 45-degree reference line of perfect fit
fig.add_trace(
    go.Scatter(
        x=[0, 1],
        y=[0, 1],
        mode="lines",
        line={"color": NEUTRAL, "width": 2.5, "dash": "dash"},
        name="Perfect fit",
        hoverinfo="skip",
    )
)

# One point per observation
fig.add_trace(
    go.Scatter(
        x=theoretical_cdf,
        y=empirical_cdf,
        mode="markers",
        marker={"size": 8, "color": BRAND, "opacity": 0.75, "line": {"width": 0.6, "color": PAGE_BG}},
        name="Observations",
        customdata=observed_sorted,
        hovertemplate="Theoretical: %{x:.3f}<br>Empirical: %{y:.3f}<br>Value: %{customdata:.1f}<extra></extra>",
    )
)

# Layout
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin={"l": 70, "r": 40, "t": 80, "b": 60},
    title={
        "text": "pp-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    xaxis={
        "title": {"text": "Theoretical CDF (Normal)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-0.02, 1.02],
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1.2,
        "zeroline": False,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "dtick": 0.2,
    },
    yaxis={
        "title": {"text": "Empirical CDF", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-0.02, 1.02],
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1.2,
        "zeroline": False,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "dtick": 0.2,
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    legend={
        "x": 0.02,
        "y": 0.98,
        "xanchor": "left",
        "yanchor": "top",
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
)

# Save — square canvas: 600 × 600 × scale 4 = 2400 × 2400
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
