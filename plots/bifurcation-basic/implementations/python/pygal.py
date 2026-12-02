""" anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: pygal 3.1.3 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — 8 hues, hybrid-v3 sort
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: bifurcation thresholds of the logistic map and the region they bound
R_PERIOD2 = 3.0
R_PERIOD4 = 3.449
R_PERIOD8 = 3.544
R_CHAOS = 3.57
R_MIN, R_MAX = 2.5, 4.0
REGIONS = {
    "Stable Fixed Point": (R_MIN, R_PERIOD2),
    "Period-Doubling Cascade": (R_PERIOD2, R_CHAOS),
    "Chaotic Regime": (R_CHAOS, R_MAX),
}
MAX_PER_REGION = {"Stable Fixed Point": 6000, "Period-Doubling Cascade": 18000, "Chaotic Regime": 28000}

# Columns: set these to your table's column names
PARAMETER = "Growth Rate Parameter (r)"  # role: parameter
STATE = "Steady-State Population (xₙ)"  # role: state

# Data: replace this block with your own table, for example df = pd.read_csv("bifurcation.csv")
# Logistic map x(n+1) = r * x(n) * (1 - x(n)); transient discarded, later iterations kept
np.random.seed(42)
transient, iterations = 200, 100
x0 = 0.1 + np.random.uniform(-0.01, 0.01)
# Variable-density sampling: more parameter values where the structure is richer
r_values = np.concatenate(
    [np.linspace(R_MIN, R_PERIOD2, 250), np.linspace(R_PERIOD2, R_CHAOS, 500), np.linspace(R_CHAOS, R_MAX, 700)]
)
x = np.full(len(r_values), x0)
for _ in range(transient):
    x = r_values * x * (1.0 - x)
states = np.empty((iterations, len(r_values)))
for i in range(iterations):
    x = r_values * x * (1.0 - x)
    states[i] = x
df = pd.DataFrame({PARAMETER: np.tile(r_values, iterations), STATE: states.ravel()})

# Plot: reads only df and the constants above
region_data = {}
for name, (lo, hi) in REGIONS.items():
    in_region = (df[PARAMETER] >= lo) & ((df[PARAMETER] < hi) | (hi == df[PARAMETER].max()))
    sub = df[in_region]
    if len(sub) > MAX_PER_REGION[name]:
        sub = sub.iloc[np.sort(np.random.choice(len(sub), MAX_PER_REGION[name], replace=False))]
    region_data[name] = [
        {"value": (round(float(r), 5), round(float(v), 5)), "label": f"r={r:.4f}, x={v:.4f}"}
        for r, v in zip(sub[PARAMETER], sub[STATE], strict=True)
    ]

# Color tuple: 3 Imprint data series + INK_MUTED for dashed annotation lines
region_colors = tuple(IMPRINT_PALETTE[: len(REGIONS)])
all_colors = region_colors + (INK_MUTED,)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="3, 8",
    colors=all_colors,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=32,
    stroke_width=2.5,
    opacity=0.55,
    opacity_hover=1.0,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="bifurcation-basic · python · pygal · anyplot.ai",
    x_title=PARAMETER,
    y_title=STATE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=22,
    stroke=False,
    dots_size=1.2,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda v: f"{v:.3f}",
    value_formatter=lambda v: f"{v:.4f}",
    margin_bottom=160,
    margin_left=70,
    margin_right=50,
    margin_top=55,
    xrange=(df[PARAMETER].min(), df[PARAMETER].max()),
    range=(0.0, 1.0),
    print_values=False,
    print_zeroes=False,
    js=[],
    x_labels=[R_MIN, R_PERIOD2, 3.2, R_PERIOD4, R_PERIOD8, 3.8, R_MAX],
    x_labels_major=[R_PERIOD2, R_PERIOD4, R_PERIOD8],
    y_labels=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
    truncate_legend=-1,
    no_data_text="",
    show_x_labels=True,
    show_y_labels=True,
    allow_interruptions=True,
    show_minor_x_labels=True,
    spacing=25,
    include_x_axis=True,
)

# Add each dynamical region as a separate series with per-point tooltip metadata
for name, (lo, hi) in REGIONS.items():
    chart.add(f"{name} (r≈{lo:g}–{hi:g})", region_data[name], stroke=False, show_dots=True, allow_interruptions=True)

# Dashed vertical lines at key bifurcation thresholds — no secondary axis
annotation_points = [
    (R_PERIOD2, f"r≈{R_PERIOD2:g}: Period-2 onset"),
    (R_PERIOD4, f"r≈{R_PERIOD4:g}: Period-4 onset"),
    (R_PERIOD8, f"r≈{R_PERIOD8:g}: Period-8 onset"),
]

annotation_data = []
for r_val, label in annotation_points:
    annotation_data.append({"value": (r_val, 0.0), "label": label})
    annotation_data.append({"value": (r_val, 1.0), "label": label})
    annotation_data.append(None)

chart.add(
    "Bifurcation Points",
    annotation_data,
    stroke=True,
    stroke_style={"width": 2.5, "dasharray": "10, 5"},
    show_dots=False,
    dots_size=0,
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
