""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette zone colors (semantic exception): red = bad, amber = caution, green = good
ZONE_LOW = "#AE3030"
ZONE_MID = "#DDCC77"
ZONE_HIGH = "#009E73"

# Columns: set these to your table's column names
VALUE = "Sales target achieved (%)"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
# Zone boundaries: red up to 30, amber up to 70, green above
df = pd.DataFrame({VALUE: [72], MIN_VALUE: [0], MAX_VALUE: [100], THRESHOLDS[0]: [30], THRESHOLDS[1]: [70]})

# Plot
value = df[VALUE].iloc[0]
low = df[MIN_VALUE].iloc[0]
high = df[MAX_VALUE].iloc[0]
bounds = df[THRESHOLDS].iloc[0].dropna().tolist()  # a missing boundary is no boundary
cuts = [low, *bounds, high]
# Red below the first boundary, green above the last, amber in every zone between
zone_colors = [ZONE_LOW, *[ZONE_MID] * (len(bounds) - 1), ZONE_HIGH]

fig = go.Figure(
    go.Indicator(
        mode="gauge+number",
        value=value,
        number={"font": {"size": 48, "color": INK, "family": "Arial"}, "suffix": "%"},
        title={
            "text": (
                "<b>Sales Target Achievement</b>"
                f"<br><span style='font-size:11px;color:{INK_SOFT}'>"
                "gauge-basic · python · plotly · anyplot.ai</span>"
            ),
            "font": {"size": 16, "color": INK, "family": "Arial"},
        },
        gauge={
            "shape": "angular",
            "axis": {
                "range": [low, high],
                "tickwidth": 1,
                "tickcolor": INK_SOFT,
                "tickfont": {"size": 10, "color": INK_SOFT, "family": "Arial"},
                "ticksuffix": "%",
                "dtick": 10,
            },
            # The bar is hidden: the threshold line below is the needle
            "bar": {"color": INK, "thickness": 0.0},
            "bgcolor": ELEVATED_BG,
            "borderwidth": 1,
            "bordercolor": INK_SOFT,
            "steps": [{"range": [cuts[i], cuts[i + 1]], "color": zone_colors[i]} for i in range(len(cuts) - 1)],
            "threshold": {"line": {"color": INK, "width": 4}, "thickness": 0.95, "value": value},
        },
        domain={"x": [0.05, 0.95], "y": [0.05, 0.85]},
    )
)

fig.update_layout(
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial", "color": INK},
    autosize=False,
    margin={"l": 40, "r": 40, "t": 70, "b": 40},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
