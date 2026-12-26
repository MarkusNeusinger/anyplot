"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import math
import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette zone colors (semantic exception): green = good, amber = caution, red = bad
ZONE_GOOD = "#009E73"
ZONE_CAUTION = "#DDCC77"
ZONE_BAD = "#AE3030"


def zone_color(t):
    """Colour at position t (0 = green, 0.5 = amber, 1 = red) along the ramp of the zone steps."""
    stops = [ZONE_GOOD, ZONE_CAUTION, ZONE_BAD]
    k = min(int(t * 2), 1)
    a, b = stops[k], stops[k + 1]
    f = t * 2 - k
    mix = [round(int(a[i : i + 2], 16) * (1 - f) + int(b[i : i + 2], 16) * f) for i in (1, 3, 5)]
    return "#" + "".join(f"{c:02X}" for c in mix)


# Columns: set these to your table's column names
VALUE = "Workplace noise level (dB)"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_
MEASURE = "Workplace noise level"  # name of the measure, shown below the value

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
# Invented reading of 78 dB on a 30 to 120 dB scale. Limits: 70 dB (US EPA, level to protect
# hearing over a lifetime of exposure) and 85 dB (NIOSH recommended exposure limit, 8 h shift)
df = pd.DataFrame({VALUE: [78], MIN_VALUE: [30], MAX_VALUE: [120], THRESHOLDS[0]: [70], THRESHOLDS[1]: [85]})

# Plot
value = df[VALUE].iloc[0]
low = df[MIN_VALUE].iloc[0]
high = df[MAX_VALUE].iloc[0]
unit = VALUE.rsplit("(", 1)[-1].rstrip(")") if "(" in VALUE else ""
bounds = df[THRESHOLDS].iloc[0].dropna().tolist()  # a missing boundary is no boundary
cuts = [low, *bounds, high]
n_zones = len(cuts) - 1
# Steps from green to red; without thresholds the track is one neutral colour
zone_colors = [zone_color(i / (n_zones - 1)) for i in range(n_zones)] if bounds else [INK_MUTED]


def num(v):
    return f"{v:g}"


unit_suffix = f" {unit}" if unit else ""
shown = min(max(value, low), high)  # the needle stops at a scale end for a value beyond it

fig = go.Figure(
    go.Indicator(
        mode="gauge",
        value=value,
        title={"text": MEASURE, "font": {"size": 20, "color": INK_SOFT, "family": "Arial"}},
        domain={"x": [0.1, 0.9], "y": [0.2, 0.9]},
        gauge={
            "shape": "angular",
            "axis": {
                "range": [low, high],
                "tickmode": "array",
                "tickvals": cuts,
                "ticktext": [num(v) for v in cuts],
                "tickfont": {"size": 17, "color": INK_SOFT, "family": "Arial"},
                "tickcolor": INK_SOFT,
                "ticklen": 8,
            },
            "bar": {"color": "rgba(0,0,0,0)", "thickness": 0},
            "bgcolor": PAGE_BG,
            "borderwidth": 0,
            "steps": [
                {"range": [cuts[i], cuts[i + 1]], "color": zone_colors[i], "line": {"color": PAGE_BG, "width": 3}}
                for i in range(n_zones)
            ],
        },
    )
)

# Needle and hub on top of the gauge, in the paper coordinates of its domain
theta = math.pi * (1 - (shown - low) / (high - low))
CX, CY, RX, RY = 0.5, 0.203, 0.2316, 0.4757
fig.add_shape(
    type="line",
    xref="paper",
    yref="paper",
    x0=CX,
    y0=CY,
    x1=CX + RX * math.cos(theta),
    y1=CY + RY * math.sin(theta),
    line={"color": INK, "width": 5},
)
HUB_X, HUB_Y = 0.0074, 0.0151
fig.add_shape(
    type="circle",
    xref="paper",
    yref="paper",
    x0=CX - HUB_X,
    x1=CX + HUB_X,
    y0=CY - HUB_Y,
    y1=CY + HUB_Y,
    fillcolor=INK,
    line={"color": PAGE_BG, "width": 3},
)
fig.add_annotation(
    xref="paper",
    yref="paper",
    x=CX,
    y=0.03,
    text=f"<b>{num(value)}{unit_suffix}</b>",
    showarrow=False,
    font={"size": 44, "color": INK, "family": "Arial"},
)
fig.update_layout(
    title={
        "text": "Workplace Noise · gauge-basic · python · plotly · anyplot.ai",
        "x": 0.5,
        "font": {"size": 16, "color": INK, "family": "Arial"},
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial", "color": INK},
    autosize=False,
    margin={"l": 20, "r": 20, "t": 60, "b": 20},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
