"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
TRACK = "#D9D7CE" if THEME == "light" else "#3A3A35"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Zones step from green (good) through amber and ochre to red and rose; the name text on each
# zone is dark or light, whichever has the better contrast on that color in both themes.
ZONE_COLORS = [IMPRINT_PALETTE[0], "#DDCC77", IMPRINT_PALETTE[3], IMPRINT_PALETTE[4], IMPRINT_PALETTE[6]]
# Zone names in the Zone names column run from the lowest zone up, separated by semicolons
ZONE_TEXT = ["#1A1A17", "#1A1A17", "#1A1A17", "#FAF8F1", "#FAF8F1"]

# Columns: set these to your table's column names
VALUE = "UV Index"  # role: value
MIN_VALUE = "min_value"  # role: min_value
MAX_VALUE = "max_value"  # role: max_value
THRESHOLDS = ["threshold_1", "threshold_2", "threshold_3", "threshold_4"]  # role: threshold_
ZONE_NAMES = "Zone names"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("gauge.csv")
# An invented noon reading on the global solar UV index, whose categories start at 3, 6, 8 and 11.
df = pd.DataFrame(
    {
        VALUE: [9],
        MIN_VALUE: [0],
        MAX_VALUE: [14],
        THRESHOLDS[0]: [3],
        THRESHOLDS[1]: [6],
        THRESHOLDS[2]: [8],
        THRESHOLDS[3]: [11],
        ZONE_NAMES: ["Low; Moderate; High; Very high; Extreme"],
    }
)

# Plot
row = df.iloc[0]
value, lo, hi = float(row[VALUE]), float(row[MIN_VALUE]), float(row[MAX_VALUE])
thresholds = sorted(float(t) for t in row[[c for c in THRESHOLDS if c in df.columns]].dropna())
names = (
    [n.strip() for n in str(row[ZONE_NAMES]).split(";")]
    if ZONE_NAMES in df.columns and pd.notna(row[ZONE_NAMES])
    else []
)


def to_angle(v):
    """Map a value on the scale to an angle: -π/2 at the minimum, +π/2 at the maximum."""
    return -np.pi / 2 + (np.asarray(v, dtype=float) - lo) / (hi - lo) * np.pi


# Pixel geometry of the view (units are view pixels; the origin is the dial's center)
R_OUT, R_IN = 262, 168
R_NAME, R_NEEDLE = 222, 190
X_HALF = 390
Y_BOTTOM, Y_TOP = -130, 272
x_scale = alt.Scale(domain=[-X_HALF, X_HALF])
y_scale = alt.Scale(domain=[Y_BOTTOM, Y_TOP])
center = {"x": 0.0, "y": 0.0}

# Zone arcs, one per interval between consecutive boundaries; a dial without limits is one gray track
bounds = [lo, *thresholds, hi]
n_zones = len(bounds) - 1
# Fewer zones than colors step from green to red; rose is kept for the fifth zone
top_color = len(ZONE_COLORS) - 1 if n_zones == len(ZONE_COLORS) else len(ZONE_COLORS) - 2
zone_idx = np.rint(np.linspace(0, top_color, n_zones)).astype(int)
if thresholds:
    fills = [ZONE_COLORS[i] for i in zone_idx]
    inks = [ZONE_TEXT[i] for i in zone_idx]
    name_idx = np.rint(np.linspace(0, len(names) - 1, n_zones)).astype(int) if names else []
    labels = [names[i] for i in name_idx] if names else [""] * n_zones
else:
    fills, inks, labels = [TRACK], [INK], [""]
mid_angles = (to_angle(bounds[:-1]) + to_angle(bounds[1:])) / 2
zones_df = pd.DataFrame(
    {
        **center,
        "startAngle": to_angle(bounds[:-1]),
        "endAngle": to_angle(bounds[1:]),
        "color": fills,
        "zone": [label or "Range" for label in labels],
        "range": [f"{a:g} to {b:g}" for a, b in zip(bounds[:-1], bounds[1:], strict=True)],
        "name": labels,
        "ink": inks,
        "nx": R_NAME * np.sin(mid_angles),
        "ny": R_NAME * np.cos(mid_angles),
        "tilt": np.degrees(mid_angles),
    }
)
xy = {"x": alt.X("x:Q", scale=x_scale, axis=None), "y": alt.Y("y:Q", scale=y_scale, axis=None)}
zone_tip = [alt.Tooltip("zone:N", title="Zone"), alt.Tooltip("range:N", title="Range")]
gauge_arcs = (
    alt.Chart(zones_df)
    .mark_arc(innerRadius=R_IN, outerRadius=R_OUT, cornerRadius=6, stroke=PAGE_BG, strokeWidth=4)
    .encode(
        **xy,
        theta=alt.Theta("startAngle:Q", scale=None),
        theta2="endAngle:Q",
        color=alt.Color("color:N", scale=None, legend=None),
        tooltip=zone_tip,
    )
)
zone_names = (
    alt.Chart(zones_df[zones_df["name"] != ""])
    .mark_text(fontSize=22, fontWeight="bold", baseline="middle")
    .encode(
        x=alt.X("nx:Q", scale=x_scale, axis=None),
        y=alt.Y("ny:Q", scale=y_scale, axis=None),
        angle=alt.Angle("tilt:Q", scale=None),
        color=alt.Color("ink:N", scale=None, legend=None),
        text="name:N",
        tooltip=zone_tip,
    )
)

# Needle with a page-colored edge, ending in the band below the names; a value beyond an end stops there
needle_angle = float(to_angle(min(max(value, lo), hi)))
needle_df = pd.DataFrame(
    [{**center, "x2": R_NEEDLE * np.sin(needle_angle), "y2": R_NEEDLE * np.cos(needle_angle), "reading": f"{value:g}"}]
)
needle_tip = [alt.Tooltip("reading:N", title=VALUE)]
needle_edge = (
    alt.Chart(needle_df)
    .mark_rule(color=PAGE_BG, strokeWidth=12, strokeCap="round")
    .encode(**xy, x2="x2:Q", y2="y2:Q", tooltip=needle_tip)
)
needle = (
    alt.Chart(needle_df)
    .mark_rule(color=INK, strokeWidth=6, strokeCap="round")
    .encode(**xy, x2="x2:Q", y2="y2:Q", tooltip=needle_tip)
)
hub = (
    alt.Chart(pd.DataFrame([center]))
    .mark_circle(size=1700, color=INK, opacity=1, stroke=PAGE_BG, strokeWidth=3)
    .encode(**xy)
)
hub_core = alt.Chart(pd.DataFrame([center])).mark_circle(size=320, color=PAGE_BG, opacity=1).encode(**xy)

# The value in the text color, the measure's name under it
value_df = pd.DataFrame([{"x": 0.0, "y": -74.0, "text": f"{value:g}"}])
value_label = (
    alt.Chart(value_df)
    .mark_text(fontSize=50, fontWeight="bold", color=INK, baseline="middle")
    .encode(**xy, text="text:N")
)
metric_df = pd.DataFrame([{"x": 0.0, "y": -114.0, "text": VALUE}])
metric_label = alt.Chart(metric_df).mark_text(fontSize=22, color=INK, baseline="middle").encode(**xy, text="text:N")

# Range labels under the arc ends, limit numbers just outside the arc
r_mid = (R_OUT + R_IN) / 2
range_df = pd.DataFrame({"x": [-r_mid, r_mid], "y": [-24.0, -24.0], "text": [f"{lo:g}", f"{hi:g}"]})
range_labels = alt.Chart(range_df).mark_text(fontSize=22, color=INK_SOFT, fontWeight="bold").encode(**xy, text="text:N")
t_angles = to_angle(thresholds)
t_radius = R_OUT + 22
threshold_df = pd.DataFrame(
    {"x": t_radius * np.sin(t_angles), "y": t_radius * np.cos(t_angles), "text": [f"{t:g}" for t in thresholds]}
)
threshold_labels = (
    alt.Chart(threshold_df).mark_text(fontSize=22, color=INK_SOFT, fontWeight="bold").encode(**xy, text="text:N")
)

chart = (
    alt.layer(
        gauge_arcs,
        zone_names,
        needle_edge,
        needle,
        hub,
        hub_core,
        threshold_labels,
        range_labels,
        value_label,
        metric_label,
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "gauge-basic · python · altair · anyplot.ai", fontSize=22, anchor="middle", color=INK, fontWeight="normal"
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
