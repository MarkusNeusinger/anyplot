""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette zone colors (semantic: bad → warning → good)
ZONE_COLORS = ["#AE3030", "#DDCC77", "#009E73"]

# Column constants
VALUE = "value"  # role: value
MIN_VALUE = "min_value"  # role: min_value
MAX_VALUE = "max_value"  # role: max_value
THRESHOLDS = ["threshold_1", "threshold_2"]  # role: threshold_
METRIC = "Current Sales"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
df = pd.DataFrame({VALUE: [72], MIN_VALUE: [0], MAX_VALUE: [100], THRESHOLDS[0]: [30], THRESHOLDS[1]: [70]})

# Plot
row = df.iloc[0]
value, lo, hi = float(row[VALUE]), float(row[MIN_VALUE]), float(row[MAX_VALUE])
thresholds = sorted(float(t) for t in row[THRESHOLDS].dropna())


def to_angle(v):
    """Map a value on the scale to an angle: -π/2 at the minimum, +π/2 at the maximum."""
    return -np.pi / 2 + (np.asarray(v, dtype=float) - lo) / (hi - lo) * np.pi


# Pixel geometry of the view (the view is 580 px wide; units are view pixels)
R_OUT, R_IN = 272, 170
X_HALF = 290
Y_BOTTOM, Y_TOP = -283.5, 278.5
x_scale = alt.Scale(domain=[-X_HALF, X_HALF])
y_scale = alt.Scale(domain=[Y_BOTTOM, Y_TOP])

# Zone arcs, one per interval between consecutive boundaries
bounds = [lo, *thresholds, hi]
n_zones = len(bounds) - 1
zone_idx = np.rint(np.linspace(0, len(ZONE_COLORS) - 1, n_zones)).astype(int)
zones_df = pd.DataFrame(
    {
        "startAngle": to_angle(bounds[:-1]),
        "endAngle": to_angle(bounds[1:]),
        "color": [ZONE_COLORS[i] for i in zone_idx],
        "zone": [f"{a:g}–{b:g}" for a, b in zip(bounds[:-1], bounds[1:], strict=True)],
    }
)
gauge_arcs = (
    alt.Chart(zones_df)
    .mark_arc(innerRadius=R_IN, outerRadius=R_OUT, cornerRadius=6, stroke=PAGE_BG, strokeWidth=4)
    .encode(
        theta=alt.Theta("startAngle:Q", scale=None),
        theta2="endAngle:Q",
        color=alt.Color("color:N", scale=None, legend=None),
        tooltip=[alt.Tooltip("zone:N", title="Zone")],
    )
)

# Needle and two-tone hub
needle_angle = float(to_angle(value))
needle_len = R_IN - 12
needle_df = pd.DataFrame(
    [{"x": 0.0, "y": 0.0, "x2": needle_len * np.sin(needle_angle), "y2": needle_len * np.cos(needle_angle)}]
)
needle = (
    alt.Chart(needle_df)
    .mark_rule(color=INK, strokeWidth=7, strokeCap="round")
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), x2="x2:Q", y2="y2:Q")
)
hub_df = pd.DataFrame([{"x": 0.0, "y": 0.0}])
hub_outer = (
    alt.Chart(hub_df)
    .mark_circle(size=1500, color=INK)
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None))
)
hub_inner = (
    alt.Chart(hub_df)
    .mark_circle(size=300, color=PAGE_BG)
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None))
)

# Prominent value label, colored like the zone the value falls in
value_color = ZONE_COLORS[zone_idx[np.searchsorted(thresholds, value, side="right")]]
value_df = pd.DataFrame([{"x": 0.0, "y": -140.0, "text": f"{value:g}"}])
value_label = (
    alt.Chart(value_df)
    .mark_text(fontSize=64, fontWeight="bold", color=value_color, baseline="middle")
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="text:N")
)
metric_df = pd.DataFrame([{"x": 0.0, "y": -225.0, "text": METRIC}])
metric_label = (
    alt.Chart(metric_df)
    .mark_text(fontSize=20, color=INK_MUTED, baseline="middle")
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="text:N")
)

# Range labels under the arc ends, threshold labels just outside the arc
r_mid = (R_OUT + R_IN) / 2
range_df = pd.DataFrame({"x": [-r_mid, r_mid], "y": [-40.0, -40.0], "text": [f"{lo:g}", f"{hi:g}"]})
range_labels = (
    alt.Chart(range_df)
    .mark_text(fontSize=20, color=INK_SOFT, fontWeight="bold")
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="text:N")
)
t_angles = to_angle(thresholds)
t_radius = R_OUT + 22
threshold_df = pd.DataFrame(
    {"x": t_radius * np.sin(t_angles), "y": t_radius * np.cos(t_angles), "text": [f"{t:g}" for t in thresholds]}
)
threshold_labels = (
    alt.Chart(threshold_df)
    .mark_text(fontSize=20, color=INK_SOFT, fontWeight="bold")
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="text:N")
)

chart = (
    alt.layer(gauge_arcs, needle, hub_outer, hub_inner, threshold_labels, range_labels, value_label, metric_label)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "gauge-basic · python · altair · anyplot.ai", fontSize=20, anchor="middle", color=INK, fontWeight="normal"
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
