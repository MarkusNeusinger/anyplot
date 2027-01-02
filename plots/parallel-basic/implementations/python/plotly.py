""" anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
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


# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MIX = "Mix"  # role: category
DIMENSIONS = ["Density (kg/m³)", "Cement (kg/m³)", "Water-cement ratio", "Strength (MPa)"]  # role: dimension_
DENSITY, CEMENT, RATIO, STRENGTH = DIMENSIONS

# Data: replace this block with your own table, for example df = pd.read_csv("concrete_mixes.csv")
rng = np.random.default_rng(42)
n_per_mix = 30
mix_cement = {"Mix A": 300, "Mix B": 360, "Mix C": 420}
frames = []
for mix, cement_mean in mix_cement.items():
    cement = rng.normal(cement_mean, 32, n_per_mix)
    ratio = 0.86 - 0.00105 * cement + rng.normal(0, 0.022, n_per_mix)
    strength = 98 - 102 * ratio + rng.normal(0, 2.5, n_per_mix)
    density = 2060 + 0.55 * cement + rng.normal(0, 18, n_per_mix)
    frames.append(pd.DataFrame({MIX: mix, DENSITY: density, CEMENT: cement, RATIO: ratio, STRENGTH: strength}))
df = pd.concat(frames, ignore_index=True)

# Plot
# Parcoords has no categorical legend: a stepped colorscale plus a colorbar with
# one tick per mix stands in for it. Colors are plain hex, so hues match across themes.
mix_names = list(df[MIX].unique())
codes = df[MIX].map({name: i for i, name in enumerate(mix_names)})
n_mixes = len(mix_names)
colorscale = []
for i in range(n_mixes):
    colorscale += [[i / n_mixes, IMPRINT_PALETTE[i]], [(i + 1) / n_mixes, IMPRINT_PALETTE[i]]]


def axis_range(values):
    pad = 0.04 * (values.max() - values.min())
    return [float(values.min() - pad), float(values.max() + pad)]


fig = go.Figure(
    data=go.Parcoords(
        line={
            "color": codes,
            "colorscale": colorscale,
            "showscale": True,
            "cmin": -0.5,
            "cmax": n_mixes - 0.5,
            "colorbar": {
                "title": {"text": MIX, "font": {"size": 12, "color": INK}},
                "tickvals": list(range(n_mixes)),
                "ticktext": mix_names,
                "tickfont": {"size": 10, "color": INK_SOFT},
                "len": 0.6,
                "y": 0.5,
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
            },
        },
        dimensions=[{"label": dim, "values": df[dim], "range": axis_range(df[dim])} for dim in DIMENSIONS],
        labelfont={"size": 12, "color": INK},
        tickfont={"size": 10, "color": INK_SOFT},
        # Range labels would repeat the end ticks, so they are drawn fully transparent
        rangefont={"size": 10, "color": "rgba(0,0,0,0)"},
    )
)

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "parallel-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 110, "t": 110, "b": 60},
    # Parcoords draws its own axis lines in black, invisible on the dark page; thin INK_SOFT
    # lines sit on the evenly spaced axis positions (paper x runs over the plot area).
    shapes=[
        {
            "type": "line",
            "xref": "paper",
            "yref": "paper",
            "x0": i / (len(DIMENSIONS) - 1),
            "x1": i / (len(DIMENSIONS) - 1),
            "y0": 0,
            "y1": 1,
            "layer": "above",
            "line": {"color": INK_SOFT, "width": 1.5},
        }
        for i in range(len(DIMENSIONS))
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
