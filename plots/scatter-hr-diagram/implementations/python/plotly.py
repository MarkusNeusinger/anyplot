"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning anchor, used here for sun-like G stars

# Constants
# Spectral classes, hottest first: temperature range in K and the hot-to-cool Imprint color (semantic exception)
CLASS_BOUNDS = {
    "O": (30000, 40000),
    "B": (10000, 30000),
    "A": (7500, 10000),
    "F": (6000, 7500),
    "G": (5200, 6000),
    "K": (3700, 5200),
    "M": (2400, 3700),
}
SPECTRAL_COLORS = {
    "O": "#C475FD",
    "B": "#4467A3",
    "A": "#2ABCCD",
    "F": "#99B314",
    "G": ANYPLOT_AMBER,
    "K": "#BD8233",
    "M": "#AE3030",
}
SUN_TEMPERATURE = 5778  # K
SUN_LUMINOSITY = 1.0  # L☉ by definition

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star name"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
rng = np.random.default_rng(42)
main_sequence_counts = {"O": 15, "B": 40, "A": 45, "F": 50, "G": 55, "K": 50, "M": 45}

temperature, luminosity, region = [], [], []

# Main sequence: L ~ T^4 with scatter
for letter, count in main_sequence_counts.items():
    low, high = CLASS_BOUNDS[letter]
    temp = rng.uniform(low, high, count)
    temperature.extend(temp)
    # Slope 4 up to ~7,500 K, steeper above it (mass-luminosity), so hot O and B dwarfs reach 10^4-10^5 L☉
    hot_boost = 2.2 * np.clip(np.log10(temp / 7500), 0, None)
    luminosity.extend(10 ** (4.0 * np.log10(temp / SUN_TEMPERATURE) + hot_boost + rng.normal(0, 0.3, count)))
    region.extend(["Main Sequence"] * count)

# Red giants: cool but bright
temperature.extend(rng.uniform(3000, 5200, 35))
luminosity.extend(10 ** rng.uniform(1.5, 3.5, 35))
region.extend(["Red Giants"] * 35)

# Supergiants: very bright across temperatures
temperature.extend(rng.uniform(3500, 30000, 20))
luminosity.extend(10 ** rng.uniform(4.0, 5.8, 20))
region.extend(["Supergiants"] * 20)

# White dwarfs: hot but dim
temperature.extend(rng.uniform(7000, 30000, 30))
luminosity.extend(10 ** rng.uniform(-4, -1.5, 30))
region.extend(["White Dwarfs"] * 30)

# The Sun as the one named reference star
temperature.append(SUN_TEMPERATURE)
luminosity.append(SUN_LUMINOSITY)
region.append("Main Sequence")

df = pd.DataFrame({TEMPERATURE: temperature, LUMINOSITY: luminosity, REGION: region})
df[STAR_NAME] = np.where(df.index == len(df) - 1, "Sun", None)

# Spectral type from the temperature, classified once for every star
class_edges = sorted(low for low, _ in CLASS_BOUNDS.values()) + [np.inf]
df[SPECTRAL_TYPE] = pd.cut(
    df[TEMPERATURE], bins=[-np.inf, *class_edges[1:]], labels=list(CLASS_BOUNDS)[::-1], right=True
).astype(str)

# Plot: reads only df and the constants above
stars = df[df[STAR_NAME].isna()]
named_stars = df[df[STAR_NAME].notna()]

# Axis ranges and ticks come from the data
t_low, t_high = df[TEMPERATURE].min(), df[TEMPERATURE].max()
x_range = [np.log10(t_high * 1.12), np.log10(t_low / 1.12)]
l_low, l_high = df[LUMINOSITY].min(), df[LUMINOSITY].max()
y_range = [np.log10(l_low) - 0.4, np.log10(l_high) + 0.4]
tick_values = [
    m * 10**e
    for e in range(int(np.log10(t_low)), int(np.log10(t_high)) + 1)
    for m in (1, 2, 3, 5)
    if t_low <= m * 10**e <= t_high
]

fig = go.Figure()

for letter in CLASS_BOUNDS:
    group = stars[stars[SPECTRAL_TYPE] == letter]
    # A, F and G colors are pale on the light page, so their outline is thicker
    stroke_width = 1.5 if letter in ("A", "F", "G") else 0.5
    fig.add_trace(
        go.Scatter(
            x=group[TEMPERATURE],
            y=group[LUMINOSITY],
            mode="markers",
            name=letter,
            marker={
                "size": 11,
                "color": SPECTRAL_COLORS.get(letter, IMPRINT_PALETTE[0]),
                "line": {"width": stroke_width, "color": INK_SOFT},
                "opacity": 0.55,
            },
            hovertemplate=(
                f"{SPECTRAL_TYPE}: {letter}<br>Temperature: %{{x:,.0f}} K<br>Luminosity: %{{y:.4g}} L☉<br><extra></extra>"
            ),
        )
    )

# Sun reference point: star marker in the G-type color
for _, sun in named_stars.iterrows():
    fig.add_trace(
        go.Scatter(
            x=[sun[TEMPERATURE]],
            y=[sun[LUMINOSITY]],
            mode="markers",
            name=f"☉ {sun[STAR_NAME]}",
            marker={"size": 22, "color": ANYPLOT_AMBER, "line": {"width": 2, "color": "#BD8233"}, "symbol": "star"},
            hovertemplate=f"{sun[STAR_NAME]}<br>Temperature: {sun[TEMPERATURE]:,.0f} K<br>Luminosity: {sun[LUMINOSITY]:.1f} L☉<br><extra></extra>",
        )
    )
    # Label below and to the cool side of the star, where the main sequence leaves room
    fig.add_annotation(
        x=np.log10(sun[TEMPERATURE]),
        y=np.log10(sun[LUMINOSITY]),
        xref="x",
        yref="y",
        text=f"<b>☉ {sun[STAR_NAME]}</b>",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1.5,
        arrowcolor=INK_SOFT,
        ax=45,
        ay=50,
        font={"size": 14, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderpad=4,
        opacity=0.9,
    )

# Region labels sit in the empty space beside each population: below the giants and supergiants,
# above the white dwarfs, and above the main sequence with a leader line
regions = stars.groupby(REGION, sort=False)
median_lum = regions[LUMINOSITY].median()
dimmest, brightest, largest = median_lum.idxmin(), median_lum.idxmax(), regions.size().idxmax()
for name, group in regions:
    x_pos = np.log10(group[TEMPERATURE].median())
    label = {
        "x": x_pos,
        "xref": "x",
        "yref": "y",
        "text": f"<b>{name}</b>",
        "font": {"size": 14, "color": INK},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "borderpad": 6,
        "opacity": 0.9,
    }
    if name == dimmest:
        label.update(y=np.log10(group[LUMINOSITY].max()), yanchor="bottom", yshift=8, showarrow=False)
    elif name == largest:
        # Leader from the cool end of the band down into the empty area below it
        cool_end = group[group[TEMPERATURE] <= group[TEMPERATURE].quantile(0.1)]
        label.update(
            x=np.log10(cool_end[TEMPERATURE].median()),
            y=np.log10(cool_end[LUMINOSITY].median()),
            showarrow=True,
            arrowhead=0,
            arrowwidth=1.5,
            arrowcolor=INK_SOFT,
            ax=-110,
            ay=50,
        )
    elif name == brightest:
        # Cool end of the supergiants, where the hot main-sequence band does not reach
        label.update(x=np.log10(group[TEMPERATURE].min()), y=np.log10(group[LUMINOSITY].median()), showarrow=False)
    else:
        # Giants: left of the cluster, on the hot side, where nothing is drawn
        label.update(
            x=np.log10(group[TEMPERATURE].max()),
            y=np.log10(group[LUMINOSITY].median()),
            xanchor="right",
            xshift=-12,
            showarrow=False,
        )
    fig.add_annotation(label)

# Secondary x-axis: spectral class letters at the middle of each class's temperature range
class_mid = {letter: float(np.sqrt(low * high)) for letter, (low, high) in CLASS_BOUNDS.items()}

# Empty trace to activate xaxis2
fig.add_trace(go.Scatter(x=[], y=[], xaxis="x2", showlegend=False, hoverinfo="skip"))

title = "scatter-hr-diagram · python · plotly · anyplot.ai"

# Layout: canvas 800×450 at scale=4 → 3200×1800 px output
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
        "tickvals": tick_values,
        "ticktext": [f"{v:,}" for v in tick_values],
    },
    yaxis={
        "title": {"text": LUMINOSITY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "range": y_range,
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
        "tickvals": list(class_mid.values()),
        "ticktext": list(class_mid.keys()),
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
    },
    legend={
        "title": {"text": SPECTRAL_TYPE, "font": {"size": 10, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 1.01,
        "y": 1,
        "xanchor": "left",
        "yanchor": "top",
    },
    margin={"l": 80, "r": 90, "t": 70, "b": 60},
)

# Save: 3200×1800 landscape (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
