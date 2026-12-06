""" anyplot.ai
heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-06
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

# Imprint sequential ramp, fields stops: the cells tile the whole disc
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
MAX_ANGULAR_LABELS = 8  # label at most this many angular positions, at an even step
MAX_RING_LABELS = 9  # more rings than this get a label at an even step, so the boxes never touch
LABEL_SPOKE = 45  # direction of the ring labels, degrees counterclockwise from the right: the upper right
HOLE = 0.16  # open hub, as a fraction of the radius, so the innermost ring is wider than its label

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: angular
DAY = "Day of week"  # role: radial
VIEWS = "Page views"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
hours = np.arange(24)
hour_labels = [f"{h % 12 or 12}{'am' if h < 12 else 'pm'}" for h in hours]
traffic = []
for day in days:
    if day in ("Sat", "Sun"):  # weekend: one broad midday peak
        views = 3500 * np.exp(-0.5 * ((hours - 13) / 3.5) ** 2) + np.random.normal(0, 80, hours.size)
    else:  # weekday: morning, lunch and evening peaks
        morning = np.exp(-0.5 * ((hours - 9) / 1.5) ** 2)
        lunch = 0.4 * np.exp(-0.5 * ((hours - 13) / 1.0) ** 2)
        evening = 0.8 * np.exp(-0.5 * ((hours - 20) / 2.0) ** 2)
        views = 5500 * (morning + lunch + evening) + np.random.normal(0, 150, hours.size)
    traffic.extend(np.clip(views, 0, None).round())
df = pd.DataFrame({DAY: np.repeat(days, hours.size), HOUR: hour_labels * len(days), VIEWS: traffic})

# Plot: reads only df and the constants above
angles = df[HOUR].dropna().unique()  # cyclic order as the table lists it
position = {label: i for i, label in enumerate(angles)}
step = 360 / len(angles)
ring_names = []

fig = go.Figure()
for d, (ring, cells) in enumerate(df.groupby(DAY, sort=False)):  # first ring innermost
    ring_names.append(str(ring))
    cells = cells.dropna(subset=[VIEWS])  # a missing value leaves its cell empty
    fig.add_trace(
        go.Barpolar(
            r=np.ones(len(cells)),
            base=np.full(len(cells), d),
            theta=cells[HOUR].map(position) * step,
            width=step,
            marker={"color": cells[VIEWS], "coloraxis": "coloraxis", "line": {"color": PAGE_BG, "width": 0.6}},
            name=str(ring),
            showlegend=False,
            customdata=cells[[HOUR, VIEWS]].to_numpy(dtype=object),
            hovertemplate=f"<b>{ring}</b> · %{{customdata[0]}}<br>{VIEWS}: %{{customdata[1]:,}}<extra></extra>",
        )
    )

# Style
label_every = max(1, round(len(angles) / MAX_ANGULAR_LABELS))

# Ring labels: upright and boxed along one spoke, so no cell edge runs through their letters.
# Annotations take paper fractions, and with fixed margins plotly centres the disc in the plot area.
WIDTH, HEIGHT = 600, 600
MARGIN = {"l": 20, "r": 20, "t": 52, "b": 68, "autoexpand": False}
plot_w = WIDTH - MARGIN["l"] - MARGIN["r"]
plot_h = HEIGHT - MARGIN["t"] - MARGIN["b"]
radius = min(plot_w, plot_h) / 2
spoke = np.radians(LABEL_SPOKE)
ring_every = int(np.ceil(len(ring_names) / MAX_RING_LABELS))
ring_mid = [HOLE + (1 - HOLE) * (d + 0.5) / len(ring_names) for d in range(len(ring_names))]
ring_labels = [
    {
        "text": name,
        "x": 0.5 + ring_mid[d] * radius / plot_w * np.cos(spoke),
        "y": 0.5 + ring_mid[d] * radius / plot_h * np.sin(spoke),
        "xref": "paper",
        "yref": "paper",
        "xanchor": "center",
        "yanchor": "middle",
        "showarrow": False,
        "font": {"size": 12, "color": INK, "weight": "bold"},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "borderpad": 2,
    }
    for d, name in enumerate(ring_names)
    if d % ring_every == 0
]

fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    annotations=ring_labels,
    title={
        "text": "Website Traffic · heatmap-polar · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
        "yanchor": "top",
    },
    polar={
        "bgcolor": PAGE_BG,
        "hole": HOLE,
        "domain": {"x": [0.0, 1.0], "y": [0.0, 1.0]},
        "angularaxis": {
            "direction": "clockwise",
            "rotation": 90,
            "tickvals": [position[label] * step for label in angles[::label_every]],
            "ticktext": [str(label) for label in angles[::label_every]],
            "tickfont": {"size": 13, "color": INK_SOFT},
            "ticks": "",
            "linecolor": INK_SOFT,
            "showgrid": False,
        },
        "radialaxis": {"range": [0, len(ring_names)], "visible": False},
    },
    coloraxis={
        "colorscale": SEQ_FIELDS,
        "colorbar": {
            "orientation": "h",
            "title": {"text": VIEWS, "side": "right", "font": {"size": 13, "color": INK}},
            "tickfont": {"size": 12, "color": INK_SOFT},
            "tickformat": ",",
            "nticks": 8,
            "outlinewidth": 0,
            "thickness": 12,
            "len": 0.56,
            "x": 0.53,
            "xanchor": "center",
            "y": -0.035,
            "yanchor": "top",
        },
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin=MARGIN,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
