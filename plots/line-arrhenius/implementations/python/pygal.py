"""anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical positions 1→8, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAS_CONSTANT = 8.314  # J/(mol·K)
N_TEMPERATURE_LABELS = 5  # secondary x-axis labels showing the temperature in K

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature_K
RATE_CONSTANT = "Rate constant k (s⁻¹)"  # role: rate_constant_k

# Data: replace this block with your own table, for example df = pd.read_csv("rates.csv")
np.random.seed(42)
temperature_K = np.array([300, 330, 360, 400, 440, 480, 520, 560, 600])
activation_energy = 75000  # J/mol (75 kJ/mol), first-order decomposition
pre_exponential = 1.0e12  # s⁻¹
rate_k = pre_exponential * np.exp(-activation_energy / (GAS_CONSTANT * temperature_K))
rate_k = rate_k * np.exp(np.random.normal(0, 0.25, len(temperature_K)))
df = pd.DataFrame({TEMPERATURE: temperature_K, RATE_CONSTANT: rate_k})

# Plot: reads only df and the constants above
table = df.dropna(subset=[TEMPERATURE, RATE_CONSTANT])  # a missing value draws nothing
inv_T = 1000.0 / table[TEMPERATURE].to_numpy(dtype=float)  # 1000/T (×10⁻³ K⁻¹) for a readable x-axis
ln_k = np.log(table[RATE_CONSTANT].to_numpy(dtype=float))

# Linear regression: ln(k) = ln(A) − Ea/R × (1000/T) scaled
fit = stats.linregress(inv_T, ln_k)
slope, intercept = fit.slope, fit.intercept
r_squared = fit.rvalue**2
ea_r = -slope * 1000  # Ea/R in K (the axis is 1000/T)
ea_kj = ea_r * GAS_CONSTANT / 1000

# Regression line, slightly extended beyond the data
x_pad = 0.04
inv_T_fit = np.linspace(inv_T.min() - x_pad, inv_T.max() + x_pad, 80)
ln_k_fit = slope * inv_T_fit + intercept

# Y axis tight to the data, ticks every 2 units
y_floor = int(np.floor(ln_k.min()))
y_ceil = int(np.ceil(ln_k.max()))
y_labels_list = list(range(y_floor, y_ceil + 1, 2))
if y_labels_list[-1] < y_ceil:
    y_labels_list.append(y_ceil)

# Title fontsize — scaled from the 67-char baseline
title = "line-arrhenius · python · pygal · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_font_size = max(44, round(66 * ratio))

# Style — Imprint palette + theme-adaptive chrome
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=48,
    stroke_width=8,
    opacity=0.92,
    opacity_hover=1.0,
    title_font_family="sans-serif",
    label_font_family="sans-serif",
    major_label_font_family="sans-serif",
    legend_font_family="sans-serif",
    value_font_family="sans-serif",
)

# Chart — canonical 3200×1800 landscape canvas
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title="1000/T (K⁻¹)",
    y_title="ln(k)",
    show_dots=True,
    dots_size=12,
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=24,
    truncate_legend=-1,
    margin=40,
    margin_top=70,
    margin_bottom=140,
    margin_left=140,
    margin_right=60,
    tooltip_fancy_mode=True,
    tooltip_border_radius=8,
    y_value_formatter=lambda y: f"{y:.1f}",
    range=(y_floor - 0.5, y_ceil + 0.5),
    xrange=(float(inv_T.min() - 0.1), float(inv_T.max() + 0.1)),
    y_labels=y_labels_list,
    y_labels_major_every=1,
    print_values=False,
    show_minor_x_labels=False,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:"
        ".axis > .line { stroke: transparent !important; } "
        ".plot .background { rx: 10; ry: 10; } "
        ".legends .legend text { font-weight: 500; } "
        ".title { font-weight: 600; letter-spacing: 1px; }",
    ],
)

# X-axis labels: 1000/T value with the temperature in K, spread across the measured range
label_rows = np.unique(np.linspace(0, len(table) - 1, N_TEMPERATURE_LABELS).round().astype(int))
x_label_positions = sorted(float(x) for x in inv_T[label_rows])
chart.x_labels = x_label_positions
chart.x_labels_major = x_label_positions
chart.x_label_rotation = 0
chart.x_value_formatter = lambda x: f"{x:.2f} ({round(1000.0 / x)} K)"


# Hover text: each point's own label already names its values, so the raw value line stays empty
def no_value_text(_value):
    return ""


# Regression fit line — smooth, no dots
fit_points = [
    {"value": (float(x), float(y)), "label": f"Fit: ln(k) = {slope:.2f} × (1000/T) + {intercept:.2f}"}
    for x, y in zip(inv_T_fit, ln_k_fit, strict=False)
]
chart.add(
    f"Linear Fit (R² = {r_squared:.3f})",
    fit_points,
    show_dots=False,
    formatter=no_value_text,
    stroke_style={"linecap": "round", "linejoin": "round"},
)

# Experimental data points — markers with rich tooltips
data_points = [
    {"value": (float(x), float(y)), "label": f"T = {int(t)} K\nk = {k:.3e} s⁻¹\nln(k) = {y:.2f}\n1000/T = {x:.3f}"}
    for x, y, t, k in zip(inv_T, ln_k, table[TEMPERATURE], table[RATE_CONSTANT], strict=False)
]
chart.add("Experimental Data", data_points, stroke=False, dots_size=16, formatter=no_value_text)

# Activation energy — a dot on the regression line with pygal's own value label
sorted_inv_T = np.sort(inv_T)
mid_x = float(
    (sorted_inv_T[len(sorted_inv_T) // 2 - 1] + sorted_inv_T[len(sorted_inv_T) // 2]) / 2
)  # between two measurements
mid_y = float(slope * mid_x + intercept)
chart.add(
    f"Eₐ = {ea_kj:.1f} kJ/mol  (Eₐ/R = {ea_r:.0f} K)",
    [{"value": (mid_x, mid_y), "label": f"Eₐ/R = {ea_r:.0f} K"}],
    dots_size=14,
    stroke=False,
    formatter=no_value_text,
)

# Save
svg = chart.render().decode("utf-8")
# Small extra: label the Eₐ dot (the only circle with r="14") with the slope annotation
dot = re.search(r'<circle cx="([^"]+)" cy="([^"]+)" r="14"', svg)
if dot:
    cx, cy = float(dot.group(1)), float(dot.group(2))
    label = (
        f'<text x="{cx + 60:.0f}" y="{cy - 70:.0f}" font-family="sans-serif" font-size="48" '
        f'font-weight="600" fill="{INK}">slope = −Eₐ/R = −{ea_r:.0f} K → Eₐ = {ea_kj:.1f} kJ/mol</text>'
    )
    svg = svg.replace("</svg>", label + "</svg>")
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
