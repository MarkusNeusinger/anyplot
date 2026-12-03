""" anyplot.ai
bullet-basic: Basic Bullet Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os
import sys


# Prevent self-import: remove this script's own directory from sys.path so that
# "import plotly" resolves to the installed package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
FONT = "Helvetica Neue, Arial, sans-serif"

# Imprint palette: position 1 is the measure bar
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Qualitative bands: grayscale ink at graded opacity, darkest for the poor range
BAND_INK = "26,26,23" if THEME == "light" else "240,239,232"
BAND_OPACITY = [0.34, 0.2, 0.09]

# Columns: set these to your table's column names
LABEL = "Metric"  # role: label
ACTUAL = "Actual"  # role: actual
TARGET = "Target"  # role: target
RANGES = ["Poor up to", "Satisfactory up to", "Good up to"]  # role: range_

# Data: replace this block with your own table, for example df = pd.read_csv("kpis.csv")
df = pd.DataFrame(
    {
        LABEL: ["Revenue ($K)", "Profit ($K)", "Customers", "Satisfaction (score)"],
        ACTUAL: [275, 41, 320, 4.2],
        TARGET: [250, 80, 400, 4.5],
        RANGES[0]: [150, 50, 200, 3.0],
        RANGES[1]: [200, 70, 350, 4.0],
        RANGES[2]: [300, 120, 500, 5.0],
    }
)

# Plot: reads only df and the constants above
fig = go.Figure()
n = len(df)
row_height = 1.0 / (n + 0.5 * (n - 1))  # the gap below each bullet holds its tick row
spacing = 0.5 * row_height

for i, (_, row) in enumerate(df.iterrows()):
    y_end = 1.0 - i * (row_height + spacing)
    y_start = max(0.0, y_end - row_height)  # guards float rounding below zero
    limits = [row[col] for col in RANGES]
    edges = [0, *limits]
    fig.add_trace(
        go.Indicator(
            mode="number+gauge",
            value=row[ACTUAL],
            number={"font": {"size": 15, "color": INK, "family": FONT}},
            domain={"x": [0.2, 0.94], "y": [y_start, y_end]},
            title={"text": row[LABEL], "font": {"size": 13, "color": INK, "family": FONT}, "align": "left"},
            gauge={
                "shape": "bullet",
                "axis": {"range": [0, limits[-1]], "tickfont": {"size": 11, "color": INK_SOFT, "family": FONT}},
                "bar": {"color": IMPRINT_PALETTE[0], "thickness": 0.4},
                "bgcolor": PAGE_BG,
                "threshold": {"line": {"color": INK, "width": 3}, "thickness": 0.8, "value": row[TARGET]},
                "steps": [
                    {"range": [edges[k], edges[k + 1]], "color": f"rgba({BAND_INK},{BAND_OPACITY[k]})"}
                    for k in range(len(limits))
                ],
            },
        )
    )

fig.update_layout(
    autosize=False,
    title={
        "text": "bullet-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "family": FONT, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": FONT},
    margin={"l": 40, "r": 40, "t": 60, "b": 30},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
