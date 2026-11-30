"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (full list; spectral types use the semantic exception below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warm-yellow anchor, used for G-type (sun-like golden)

# Constants
# Spectral classes in hot-to-cool order: temperature range in K (the Morgan-Keenan convention)
SPECTRAL_CLASSES = {
    "O": (30000, 40000),
    "B": (10000, 30000),
    "A": (7500, 10000),
    "F": (6000, 7500),
    "G": (5200, 6000),
    "K": (3700, 5200),
    "M": (2400, 3700),
}
# Semantic exception to the canonical order: hot violet to cool red, closest Imprint hues
SPECTRAL_COLORS = {
    "O": "#C475FD",  # Imprint lavender (violet, hottest)
    "B": "#4467A3",  # Imprint blue
    "A": "#2ABCCD",  # Imprint cyan (blue-white)
    "F": "#99B314",  # Imprint lime (white-yellow)
    "G": ANYPLOT_AMBER,  # amber anchor (golden, sun-like)
    "K": "#BD8233",  # Imprint ochre (orange)
    "M": "#AE3030",  # Imprint matte red (coolest)
}
LABEL_SHIFT = {"Main Sequence": (-160, 45), "Red Giants": (30, 35)}  # px, keeps labels off the dense marks
EDGE_WIDTH = {"A": 1.5, "F": 1.5}  # thicker stroke for the pale cyan and lime on the light page
SUN_TEMPERATURE = 5778  # K
SUN_LUMINOSITY = 1.0  # L☉
TEMPERATURE_TICKS = [2500, 5000, 10000, 20000, 40000]  # K, one per doubling

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

temperatures = []
luminosities = []
regions = []

# Main sequence stars (L ~ T^4 relationship with scatter)
for (t_lo, t_hi), n in zip(SPECTRAL_CLASSES.values(), [15, 40, 45, 50, 55, 50, 45], strict=True):
    temp = np.random.uniform(t_lo, t_hi, n)
    log_lum = 4.0 * np.log10(temp / 5778) + np.random.normal(0, 0.3, n)
    temperatures.extend(temp)
    luminosities.extend(10**log_lum)
    regions.extend(["Main Sequence"] * n)

# Red giants (cool but bright)
n_rg = 35
temperatures.extend(np.random.uniform(3000, 5200, n_rg))
luminosities.extend(10 ** np.random.uniform(1.5, 3.5, n_rg))
regions.extend(["Red Giants"] * n_rg)

# Supergiants (bright across temperatures)
n_sg = 20
temperatures.extend(np.random.uniform(3500, 30000, n_sg))
luminosities.extend(10 ** np.random.uniform(4.0, 5.8, n_sg))
regions.extend(["Supergiants"] * n_sg)

# White dwarfs (hot but dim)
n_wd = 30
temperatures.extend(np.random.uniform(7000, 30000, n_wd))
luminosities.extend(10 ** np.random.uniform(-4, -1.5, n_wd))
regions.extend(["White Dwarfs"] * n_wd)

# Spectral type from temperature: bins between the class boundaries, coolest class first
class_bounds = [lo for lo, _ in SPECTRAL_CLASSES.values()][::-1]
spectral_types = pd.cut(temperatures, bins=[0, *class_bounds[1:], np.inf], labels=list(SPECTRAL_CLASSES)[::-1]).astype(
    str
)

df = pd.DataFrame(
    {
        STAR_NAME: [f"HR-{i + 1:03d}" for i in range(len(temperatures))],
        TEMPERATURE: temperatures,
        LUMINOSITY: luminosities,
        SPECTRAL_TYPE: spectral_types,
        REGION: regions,
    }
)

# Plot
fig = go.Figure()

for i, (stype, rows) in enumerate(df.groupby(SPECTRAL_TYPE, sort=False)):
    fig.add_trace(
        go.Scatter(
            x=rows[TEMPERATURE],
            y=rows[LUMINOSITY],
            mode="markers",
            name=str(stype),
            customdata=rows[STAR_NAME],
            marker={
                "size": 11,
                "color": SPECTRAL_COLORS.get(stype, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
                "line": {"width": EDGE_WIDTH.get(stype, 0.5), "color": INK_SOFT},
                "opacity": 0.55,
            },
            hovertemplate=(
                f"{SPECTRAL_TYPE}: {stype}<br>%{{customdata}}<br>Temperature: %{{x:,.0f}} K"
                "<br>Luminosity: %{y:.4g} L☉<br><extra></extra>"
            ),
        )
    )

# Sun reference point: star focal point using the G-type color
fig.add_trace(
    go.Scatter(
        x=[SUN_TEMPERATURE],
        y=[SUN_LUMINOSITY],
        mode="markers",
        name="☉ Sun",
        marker={"size": 22, "color": ANYPLOT_AMBER, "line": {"width": 2, "color": "#BD8233"}, "symbol": "star"},
        hovertemplate=(
            f"The Sun<br>Temperature: {SUN_TEMPERATURE:,} K<br>Luminosity: {SUN_LUMINOSITY} L☉<br><extra></extra>"
        ),
    )
)

# Sun label annotation with arrow (log10 coords required for log-type axes in Plotly)
fig.add_annotation(
    x=np.log10(SUN_TEMPERATURE),
    y=np.log10(SUN_LUMINOSITY),
    xref="x",
    yref="y",
    text="<b>☉ Sun</b>",
    showarrow=True,
    arrowhead=0,
    arrowwidth=1.5,
    arrowcolor=INK_SOFT,
    ax=-55,
    ay=-40,
    font={"size": 14, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderpad=4,
    opacity=0.9,
)

# Region label annotations at each region's geometric center (theme-adaptive backgrounds)
for label, rows in df.groupby(REGION, sort=False):
    fig.add_annotation(
        x=np.log10(rows[TEMPERATURE]).mean(),
        y=np.log10(rows[LUMINOSITY]).mean(),
        xref="x",
        yref="y",
        xshift=LABEL_SHIFT.get(label, (0, 0))[0],
        yshift=LABEL_SHIFT.get(label, (0, 0))[1],
        text=f"<b>{label}</b>",
        showarrow=False,
        font={"size": 14, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=6,
        opacity=0.9,
    )

# Secondary x-axis: spectral class letters at the middle of each class's temperature range
class_centers = {k: (lo + hi) / 2 for k, (lo, hi) in SPECTRAL_CLASSES.items()}
x_range = [np.log10(df[TEMPERATURE].max() * 1.1), np.log10(df[TEMPERATURE].min() / 1.1)]

# Empty trace to activate xaxis2
fig.add_trace(go.Scatter(x=[], y=[], xaxis="x2", showlegend=False, hoverinfo="skip"))

title = "scatter-hr-diagram · python · plotly · anyplot.ai"

# Layout — canvas 800×450 at scale=4 → 3200×1800 px output
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": TEMPERATURE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "range": x_range,
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
        "tickvals": TEMPERATURE_TICKS,
        "ticktext": [f"{t:,}" for t in TEMPERATURE_TICKS],
    },
    yaxis={
        "title": {"text": LUMINOSITY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
    },
    xaxis2={
        "tickfont": {"size": 10, "color": INK_SOFT},
        "overlaying": "x",
        "side": "top",
        "type": "log",
        "range": x_range,
        "tickvals": list(class_centers.values()),
        "ticktext": list(class_centers.keys()),
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "matches": "x",
    },
    legend={
        "title": {"text": SPECTRAL_TYPE, "font": {"size": 10, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.98,
        "y": 0.02,
        "xanchor": "right",
        "yanchor": "bottom",
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

# Save — 3200×1800 landscape (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
