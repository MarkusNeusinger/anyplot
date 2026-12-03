"""anyplot.ai
pyramid-basic: Basic Pyramid Chart
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-04-29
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
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette (positions 1 and 2)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TITLE = "Population Distribution · pyramid-basic · python · plotly · anyplot.ai"

# Columns
AGE_GROUP = "Age Group"  # role: category
MALE = "Male"  # role: value_left
FEMALE = "Female"  # role: value_right

# Axis title of the shared value scale
VALUE_LABEL = "Population (thousands)"

# Data — Germany-scale population pyramid (~89M total), values in thousands
df = pd.DataFrame(
    {
        AGE_GROUP: ["0–9", "10–19", "20–29", "30–39", "40–49", "50–59", "60–69", "70–79", "80+"],
        MALE: [3800, 4200, 4700, 6300, 6900, 6500, 5800, 3600, 1900],
        FEMALE: [3600, 3900, 4400, 6100, 6700, 6500, 6200, 4600, 3200],
    }
)

# Plot
max_val = float(np.nanmax(df[[MALE, FEMALE]].to_numpy(dtype=float)))
tick_step = 2 * 10 ** (len(str(int(max_val))) - 1)
tick_limit = int(np.ceil(max_val / tick_step) * tick_step)
tick_vals = list(range(-tick_limit, tick_limit + 1, tick_step))
tick_text = [f"{abs(v):,}" for v in tick_vals]

fig = go.Figure()
for side, sign, color in [(MALE, -1, IMPRINT_PALETTE[0]), (FEMALE, 1, IMPRINT_PALETTE[1])]:
    fig.add_trace(
        go.Bar(
            y=df[AGE_GROUP],
            x=sign * df[side],
            orientation="h",
            name=side,
            marker_color=color,
            hovertemplate=f"{side}<br>Age: %{{y}}<br>Population: %{{customdata:,}}k<extra></extra>",
            customdata=df[side],
        )
    )

fig.update_layout(
    autosize=False,
    title={"text": TITLE, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": VALUE_LABEL, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": tick_vals,
        "ticktext": tick_text,
        "range": [-tick_limit, tick_limit],
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "zerolinewidth": 1,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": AGE_GROUP, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "categoryorder": "array",
        "categoryarray": df[AGE_GROUP].tolist(),
        "linecolor": INK_SOFT,
    },
    barmode="overlay",
    bargap=0.15,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.03,
        "xanchor": "center",
        "x": 0.5,
    },
    margin={"l": 70, "r": 40, "t": 90, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
