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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette status colors, low end to high end: good, caution, ochre, bad, rose.
# Fewer zones step from green at the low end to red; a gauge without limits is one muted track.
ZONE_COLORS = ["#009E73", "#DDCC77", "#BD8233", "#AE3030", "#954477"]
COLOR_STEPS = {2: [0, 3], 3: [0, 1, 3], 4: [0, 1, 2, 3]}
# Zone names sit on the band: dark text on the light fills, light text on the dark ones
NAME_COLORS = ["#1A1A17", "#1A1A17", "#1A1A17", "#FAF8F1", "#FAF8F1"]

# Column constants
VALUE = "UV Index"  # role: value
MIN_VALUE = "min_value"  # role: min_value
MAX_VALUE = "max_value"  # role: max_value
THRESHOLDS = ["threshold_1", "threshold_2", "threshold_3", "threshold_4"]  # role: threshold_
ZONE_NAMES = "zone_names"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("uv.csv")
# Invented noon reading; the limits are the categories of the global solar UV index
df = pd.DataFrame(
    {
        VALUE: [9],
        MIN_VALUE: [0],
        MAX_VALUE: [14],
        THRESHOLDS[0]: [3],
        THRESHOLDS[1]: [6],
        THRESHOLDS[2]: [8],
        THRESHOLDS[3]: [11],
        ZONE_NAMES: ["Low, Moderate, High, Very high, Extreme"],
    }
)

# Plot
row = df.iloc[0]
value, lo, hi = float(row[VALUE]), float(row[MIN_VALUE]), float(row[MAX_VALUE])
thresholds = sorted(float(t) for t in row.reindex(THRESHOLDS).dropna())
name_cell = row.get(ZONE_NAMES)
names = [n.strip() for n in name_cell.split(",") if n.strip()] if pd.notna(name_cell) else []


def to_angle(v):
    """Map a value on the scale to an angle: -π/2 at the minimum, +π/2 at the maximum."""
    return -np.pi / 2 + (np.clip(np.asarray(v, dtype=float), lo, hi) - lo) / (hi - lo) * np.pi


# Pixel geometry of the view: 780 x 412.5 view pixels, one data unit per pixel, hub at the origin
R_OUT, R_IN = 262, 165
R_NAME, NEEDLE_TIP = 241, 203
NAME_SIZE = 17
X_HALF = 390
Y_BOTTOM, Y_TOP = -113.0, 299.5
x_scale = alt.Scale(domain=[-X_HALF, X_HALF])
y_scale = alt.Scale(domain=[Y_BOTTOM, Y_TOP])
x_enc = alt.X("x:Q", scale=x_scale, axis=None)
y_enc = alt.Y("y:Q", scale=y_scale, axis=None)

# Zone arcs, one per interval between consecutive boundaries
bounds = [lo, *thresholds, hi]
n_zones = len(bounds) - 1
color_idx = COLOR_STEPS.get(n_zones, np.rint(np.linspace(0, len(ZONE_COLORS) - 1, n_zones)).astype(int))
fills = [INK_MUTED] * n_zones if n_zones == 1 else [ZONE_COLORS[i] for i in color_idx]
name_colors = [PAGE_BG] * n_zones if n_zones == 1 else [NAME_COLORS[i] for i in color_idx]
mid_angles = to_angle([(a + b) / 2 for a, b in zip(bounds[:-1], bounds[1:], strict=True)])
zones_df = pd.DataFrame(
    {
        "startAngle": to_angle(bounds[:-1]),
        "endAngle": to_angle(bounds[1:]),
        "fill": fills,
        "name": [names[i] if i < len(names) else f"Zone {i + 1}" for i in range(n_zones)],
        "label": [names[i] if i < len(names) else "" for i in range(n_zones)],
        "range": [f"{a:g} to {b:g}" for a, b in zip(bounds[:-1], bounds[1:], strict=True)],
        "nameColor": name_colors,
        "hub_y": 0.0,
        "x": R_NAME * np.sin(mid_angles),
        "y": R_NAME * np.cos(mid_angles),
        "rotation": np.degrees(mid_angles),
    }
)
zone_tooltip = [alt.Tooltip("name:N", title="Zone"), alt.Tooltip("range:N", title="Range")]
gauge_arcs = (
    alt.Chart(zones_df)
    .mark_arc(innerRadius=R_IN, outerRadius=R_OUT, cornerRadius=6, stroke=PAGE_BG, strokeWidth=4)
    .encode(
        theta=alt.Theta("startAngle:Q", scale=None),
        theta2="endAngle:Q",
        x=alt.value(390),
        y=alt.Y("hub_y:Q", scale=y_scale, axis=None),
        color=alt.Color("fill:N", scale=None, legend=None),
        tooltip=zone_tooltip,
    )
)
zone_names = (
    alt.Chart(zones_df[zones_df["label"] != ""])
    .mark_text(fontSize=NAME_SIZE, fontWeight="bold", baseline="middle")
    .encode(
        x=x_enc,
        y=y_enc,
        text="label:N",
        angle=alt.Angle("rotation:Q", scale=None),
        color=alt.Color("nameColor:N", scale=None, legend=None),
        tooltip=zone_tooltip,
    )
)

# Needle with a page-colored edge, ending inside the band below the zone names; opaque two-tone hub
needle_angle = float(to_angle(value))
needle_df = pd.DataFrame(
    [{"x": 0.0, "y": 0.0, "x2": NEEDLE_TIP * np.sin(needle_angle), "y2": NEEDLE_TIP * np.cos(needle_angle)}]
)
needle_edge = (
    alt.Chart(needle_df)
    .mark_rule(color=PAGE_BG, strokeWidth=12, strokeCap="round")
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
)
needle = (
    alt.Chart(needle_df)
    .mark_rule(color=INK, strokeWidth=7, strokeCap="round")
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
)
hub_df = pd.DataFrame([{"x": 0.0, "y": 0.0}])
hub_edge = alt.Chart(hub_df).mark_circle(size=2300, color=PAGE_BG, opacity=1).encode(x=x_enc, y=y_enc)
hub_outer = alt.Chart(hub_df).mark_circle(size=1500, color=INK, opacity=1).encode(x=x_enc, y=y_enc)
hub_inner = alt.Chart(hub_df).mark_circle(size=300, color=PAGE_BG, opacity=1).encode(x=x_enc, y=y_enc)

# Value in the text color, with the measure's name under it
value_df = pd.DataFrame([{"x": 0.0, "y": -62.0, "text": f"{value:g}"}])
value_label = (
    alt.Chart(value_df)
    .mark_text(fontSize=56, fontWeight="bold", color=INK, baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text:N")
)
metric_df = pd.DataFrame([{"x": 0.0, "y": -102.0, "text": VALUE}])
metric_label = (
    alt.Chart(metric_df)
    .mark_text(fontSize=22, color=INK_SOFT, baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text:N")
)

# Range labels under the arc ends, limit labels just outside the arc
r_mid = (R_OUT + R_IN) / 2
range_df = pd.DataFrame({"x": [-r_mid, r_mid], "y": [-22.0, -22.0], "text": [f"{lo:g}", f"{hi:g}"]})
range_labels = (
    alt.Chart(range_df)
    .mark_text(fontSize=20, color=INK_SOFT, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="text:N")
)
t_angles = to_angle(thresholds)
t_radius = R_OUT + 20
threshold_df = pd.DataFrame(
    {"x": t_radius * np.sin(t_angles), "y": t_radius * np.cos(t_angles), "text": [f"{t:g}" for t in thresholds]}
)
threshold_labels = (
    alt.Chart(threshold_df)
    .mark_text(fontSize=20, color=INK_SOFT, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="text:N")
)

chart = (
    alt.layer(
        gauge_arcs,
        zone_names,
        needle_edge,
        needle,
        hub_edge,
        hub_outer,
        hub_inner,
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
            "gauge-basic · python · altair · anyplot.ai", fontSize=20, anchor="middle", color=INK, fontWeight="normal"
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
# The hover box shows the zone name and range as large as the names on the band
tooltip_css = f"<style>#vg-tooltip-element.vg-tooltip {{ font-size: {NAME_SIZE}px !important; }}</style>"
html = chart.to_html(embed_options={"tooltip": {"theme": THEME}}).replace("</head>", f"{tooltip_css}</head>")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html)
