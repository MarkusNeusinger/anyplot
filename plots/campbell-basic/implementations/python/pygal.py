"""anyplot.ai
campbell-basic: Campbell Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: modes take the first positions, engine orders the next ones
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRITICAL_COLOR = "#DDCC77"  # amber warning anchor, outside the categorical pool

# Columns: set these to your table's column names
SPEED = "Rotational Speed (RPM)"  # role: speed
FREQUENCY = ["1st Bending", "1st Torsional", "2nd Bending", "Axial"]  # role: frequency_mode_
ENGINE_ORDER = "Engine order"  # role: engine_order
CRITICAL = "Critical Speeds"  # role: critical_speeds
FREQUENCY_TITLE = "Frequency (Hz)"  # axis title shared by the mode columns

# Data: replace this block with your own table, for example df = pd.read_csv("modes.csv")
rng = np.random.default_rng(42)
speeds = np.linspace(0, 6000, 80)
# Natural frequency (Hz) at rest and its change per RPM from gyroscopic effects
rest_and_slope = [(25, 0.003), (62, -0.001), (105, 0.004), (122, -0.002)]
df = pd.DataFrame(
    {SPEED: pd.Series(speeds)}
    | {
        name: pd.Series(rest + slope * speeds + rng.normal(0, 0.15, len(speeds)))
        for name, (rest, slope) in zip(FREQUENCY, rest_and_slope, strict=True)
    }
    | {ENGINE_ORDER: pd.Series([1, 2, 3])}  # 1x, 2x and 3x excitation; the column is shorter than the speed grid
)

# Plot: reads only df and the constants above
speed_min, speed_max = float(df[SPEED].min()), float(df[SPEED].max())
freq_top = float(df[FREQUENCY].max().max()) * 1.08
orders = df[ENGINE_ORDER].dropna().astype(int).tolist()
eo_freq = {f"{order}× EO": order * df[SPEED] / 60 for order in orders}  # order lines in Hz: order x RPM / 60

# Critical speeds: where an engine order line crosses a mode curve (sign change, linear interpolation)
critical_points = []
for order, eo_name in zip(orders, eo_freq, strict=True):
    for name in FREQUENCY:
        x = df[SPEED].to_numpy()
        diff = eo_freq[eo_name].to_numpy() - df[name].to_numpy()
        for idx in np.where(np.diff(np.sign(diff)))[0]:
            frac = abs(diff[idx]) / (abs(diff[idx]) + abs(diff[idx + 1]))
            rpm = x[idx] + frac * (x[idx + 1] - x[idx])
            hz = order * rpm / 60
            if speed_min < rpm < speed_max and hz <= freq_top:
                critical_points.append(
                    {"value": (float(rpm), float(hz)), "label": f"{name} × {order}× EO\n{rpm:.0f} RPM / {hz:.1f} Hz"}
                )

LINE_WIDTH = 6

font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="4, 6",
    major_guide_stroke_dasharray="2, 4",
    # modes, then engine orders, both in Imprint order; critical speeds last in amber
    colors=tuple(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(FREQUENCY) + len(orders)))
    + (CRITICAL_COLOR,),
    font_family=font,
    title_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    tooltip_font_size=28,
    tooltip_font_family=font,
    opacity=1.0,
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    stroke_width=LINE_WIDTH,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="campbell-basic · python · pygal · anyplot.ai",
    x_title=SPEED,
    y_title=FREQUENCY_TITLE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=20,
    stroke=True,
    dots_size=0,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda x: f"{x:,.0f}",
    value_formatter=lambda y: f"{y:.1f}",
    margin_bottom=80,
    margin_left=100,
    margin_right=60,
    margin_top=50,
    x_label_rotation=0,
    truncate_legend=-1,
    range=(0, freq_top),
    xrange=(speed_min, speed_max),
    print_values=False,
    print_zeroes=False,
    tooltip_fancy_mode=True,
    js=[],
)

# Natural frequency mode curves — solid, thick lines with cubic interpolation
for name in FREQUENCY:
    points = [(float(r), float(f)) for r, f in zip(df[SPEED], df[name], strict=True)]
    label_idx = int(len(points) * 0.82)
    points[label_idx] = {"value": points[label_idx], "label": name}
    chart.add(name, points, stroke_style={"width": LINE_WIDTH}, show_dots=False, interpolate="cubic")

# Engine order lines — straight from the origin, butt caps keep the dash gaps open
EO_DASHES = ["40, 20", "24, 10, 8, 10", "10, 14"]
for i, (eo_name, freq) in enumerate(eo_freq.items()):
    visible = freq <= freq_top
    eo_points = [(float(r), float(f)) for r, f in zip(df[SPEED][visible], freq[visible], strict=True)]
    if eo_points:
        label_idx = int(len(eo_points) * 0.70)
        eo_points[label_idx] = {"value": eo_points[label_idx], "label": eo_name}
    chart.add(
        eo_name,
        eo_points,
        stroke_style={"width": LINE_WIDTH, "dasharray": EO_DASHES[i % len(EO_DASHES)]},
        show_dots=False,
    )

# Critical speed markers — amber warning dots with intersection details
chart.add(CRITICAL, critical_points, stroke=False, dots_size=15)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
