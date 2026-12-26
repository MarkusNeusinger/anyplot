"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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

R_OUT, R_IN, R_NEEDLE = 1.0, 0.62, 0.58


def point(v, r):
    """Cartesian position of value v at radius r: minimum at the left end, maximum at the right end."""
    theta = math.pi * (1 - (v - low) / (high - low))
    return r * math.cos(theta), r * math.sin(theta)


def num(v):
    return f"{v:g}"


fig = go.Figure()

# Zones: filled ring segments, hover shows the range of the zone
for i in range(n_zones):
    a, b = cuts[i], cuts[i + 1]
    steps = [a + (b - a) * k / 60 for k in range(61)]
    outer = [point(v, R_OUT) for v in steps]
    inner = [point(v, R_IN) for v in reversed(steps)]
    xs, ys = zip(*outer, *inner, outer[0], strict=True)
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            fill="toself",
            fillcolor=zone_colors[i],
            line={"color": PAGE_BG, "width": 3},
            hoveron="fills",
            text=f"{num(a)} to {num(b)} {unit}".strip(),
            hoverinfo="text",
            hoverlabel={"font": {"family": "Arial", "size": 14}},
            showlegend=False,
        )
    )

# Needle: from the hub to just short of the band, stopped at the scale ends for a value beyond them
shown = min(max(value, low), high)
tip = point(shown, R_NEEDLE)
fig.add_trace(
    go.Scatter(
        x=[0, tip[0]], y=[0, tip[1]], mode="lines", line={"color": INK, "width": 5}, hoverinfo="skip", showlegend=False
    )
)
fig.add_trace(
    go.Scatter(
        x=[0],
        y=[0],
        mode="markers",
        marker={"size": 28, "color": INK, "line": {"color": PAGE_BG, "width": 3}},
        text=f"{MEASURE}<br>{num(value)} {unit}".strip(),
        hoverinfo="text",
        hoverlabel={"font": {"family": "Arial", "size": 14}},
        showlegend=False,
    )
)

# Scale ends and zone limits, numbered at their boundaries just outside the band
for v in cuts:
    lx, ly = point(v, R_OUT + 0.06 + 0.07 * abs(math.cos(math.pi * (1 - (v - low) / (high - low)))))
    fig.add_annotation(
        x=lx, y=ly, text=num(v), showarrow=False, font={"size": 17, "color": INK_SOFT, "family": "Arial"}
    )

# Value and measure name, clear below the hub
fig.add_annotation(
    x=0,
    y=-0.17,
    text=f"<b>{num(value)} {unit}</b>".strip(),
    showarrow=False,
    font={"size": 44, "color": INK, "family": "Arial"},
)
fig.add_annotation(x=0, y=-0.33, text=MEASURE, showarrow=False, font={"size": 20, "color": INK_SOFT, "family": "Arial"})

fig.update_layout(
    title={
        "text": "Workplace Noise · gauge-basic · python · plotly · anyplot.ai",
        "x": 0.5,
        "font": {"size": 16, "color": INK, "family": "Arial"},
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial", "color": INK},
    xaxis={"visible": False, "range": [-1.2, 1.2], "scaleanchor": "y", "constrain": "domain"},
    yaxis={"visible": False, "range": [-0.42, 1.14]},
    autosize=False,
    margin={"l": 20, "r": 20, "t": 40, "b": 10},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
