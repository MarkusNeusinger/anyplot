""" anyplot.ai
heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
Library: plotly 7.1.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp (fields: colored cells fill the plot), single-polarity cycle count
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

font_family = "Palatino, Georgia, serif"

# Columns
AMPLITUDE = "Cycle Amplitude (MPa)"  # role: amplitude
MEAN = "Cycle Mean Stress (MPa)"  # role: mean
COUNT = "Cycle Count"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("rainflow.csv")
# Rainflow matrix: exponential decay in amplitude x Gaussian in mean stress. Most cycles
# are small, centred on the service mean stress, with a tensile-dominated secondary regime.
np.random.seed(42)

n_bins = 20
amplitude_edges = np.linspace(10, 200, n_bins + 1)
mean_edges = np.linspace(-50, 250, n_bins + 1)
amplitude_centers = (amplitude_edges[:-1] + amplitude_edges[1:]) / 2
mean_centers = (mean_edges[:-1] + mean_edges[1:]) / 2
amp_grid, mean_grid = np.meshgrid(amplitude_centers, mean_centers, indexing="ij")

amp_decay = np.exp(-amp_grid / 45)
counts = 850 * amp_decay * np.exp(-((mean_grid - 100) ** 2) / (2 * 55**2))
counts += 180 * amp_decay * np.exp(-((mean_grid - 175) ** 2) / (2 * 25**2))
counts += np.random.exponential(1.5, counts.shape)
counts = np.round(counts).astype(int)
counts[counts < 2] = 0

df = pd.DataFrame({AMPLITUDE: amp_grid.ravel().round(1), MEAN: mean_grid.ravel().round(1), COUNT: counts.ravel()})

# Plot
# Zero-count bins become NaN so the page shows through; sqrt spreads the 2-600 span so
# moderate bins stay distinguishable, and the colorbar ticks carry the original counts.
table = df.pivot(index=AMPLITUDE, columns=MEAN, values=COUNT).astype(float)
table = table.where(table > 0)
z_max = int(np.nanmax(table.values))
raw_ticks = [v for v in [2, 25, 100, 200, 400, z_max] if v <= z_max]

title_text = "heatmap-rainflow · python · plotly · anyplot.ai"
n_chars = len(title_text)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_size = max(11, round(16 * ratio))

fig = go.Figure(
    data=go.Heatmap(
        z=np.sqrt(table.values),
        x=table.columns,
        y=table.index,
        colorscale=SEQ_FIELDS,
        colorbar={
            "title": {"text": COUNT, "font": {"size": 12, "family": font_family, "color": INK}},
            "tickfont": {"size": 10, "family": font_family, "color": INK_SOFT},
            "tickvals": [np.sqrt(v) for v in raw_ticks],
            "ticktext": [str(v) for v in raw_ticks],
            "thickness": 18,
            "len": 0.75,
            "outlinewidth": 0,
            "bgcolor": ELEVATED_BG,
        },
        hovertemplate="Mean: %{x} MPa<br>Amplitude: %{y} MPa<br>Cycles: %{customdata:.0f}<extra></extra>",
        customdata=table.values,
        xgap=1,
        ygap=1,
        connectgaps=False,
    )
)

# Annotations — absolute data-coordinate placement (axref/ayref="x"/"y") keeps
# text boxes inside the plot regardless of pixel scaling.
fig.add_annotation(
    xref="x",
    yref="y",
    axref="x",
    ayref="y",
    x=100,
    y=25,
    ax=5,
    ay=148,
    text="<b>Primary service loads</b><br>Low-amplitude cycles<br>dominate count",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.2,
    arrowwidth=2,
    arrowcolor=INK_SOFT,
    font={"size": 13, "family": font_family, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderpad=5,
    borderwidth=1,
)
fig.add_annotation(
    xref="x",
    yref="y",
    axref="x",
    ayref="y",
    x=175,
    y=20,
    ax=110,
    ay=120,
    text="<b>Tensile-dominated</b><br>loading regime",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.2,
    arrowwidth=2,
    arrowcolor=INK_MUTED,
    font={"size": 13, "family": font_family, "color": INK_MUTED},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderpad=4,
    borderwidth=1,
)

fig.update_layout(
    autosize=False,
    title={
        "text": title_text,
        "font": {"size": title_size, "family": font_family, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": MEAN, "font": {"size": 12, "family": font_family, "color": INK}},
        "tickfont": {"size": 10, "family": font_family, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": AMPLITUDE, "font": {"size": 12, "family": font_family, "color": INK}},
        "tickfont": {"size": 10, "family": font_family, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "range": [5, 205],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 60, "t": 80, "b": 60},
)

# Save — square canvas (2400×2400) suits the symmetric heatmap grid
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
