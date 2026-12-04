"""anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

# Ensure we import the installed pygal package, not this file
import importlib.util
import math
import os
import re
import sys

import cairosvg
import numpy as np
import pandas as pd


pygal_spec = importlib.util.find_spec("pygal")
if pygal_spec and pygal_spec.origin != __file__:
    import pygal
    from pygal.style import Style
else:
    _cwd = os.getcwd()
    sys.path = [p for p in sys.path if os.path.abspath(p) != _cwd]
    try:
        import pygal
        from pygal.style import Style
    finally:
        sys.path.insert(0, _cwd)

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — theme-independent categorical colors
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
R = 8.314  # J/(mol·K)


# Pressure formatter — handles scalar and (x, y) tuple passed by pygal's XY formatter
def fmt_p(v):
    p = v[1] if isinstance(v, (list, tuple)) else v
    return f"{p / 1e6:.1f} MPa" if p >= 1e6 else (f"{p / 1e3:.1f} kPa" if p >= 1e3 else f"{p:.1f} Pa")


# The pressure axis is plotted as log10(Pa) on a linear axis, so only pressure is logarithmic
def fmt_log(v):
    return fmt_p(10 ** (v[1] if isinstance(v, (list, tuple)) else v))


# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase boundary"  # role: phase_boundary

# Labels of the two landmark rows, which sit in the boundary column
TRIPLE_POINT = "Triple Point"
CRITICAL_POINT = "Critical Point"

# Data: replace this block with your own table, for example df = pd.read_csv("water_phases.csv")
# Water phase diagram (physically accurate constants)
triple_t = 273.16  # K
triple_p = 611.73  # Pa
critical_t = 647.1  # K
critical_p = 22.064e6  # Pa

# Sublimation curve (Solid-Gas): from 200 K to triple point
sub_t = np.linspace(200, triple_t, 80)
sub_p = triple_p * np.exp((51059 / R) * (1 / triple_t - 1 / sub_t))  # sublimation enthalpy, J/mol

# Vaporization curve (Liquid-Gas): from triple point to critical point
vap_t = np.linspace(triple_t, critical_t, 80)
vap_p = triple_p * np.exp((40700 / R) * (1 / triple_t - 1 / vap_t))  # vaporization enthalpy, J/mol

# Melting curve (Solid-Liquid): water has anomalous negative slope
melt_p = np.logspace(np.log10(triple_p), np.log10(critical_p * 5), 80)
melt_t = triple_t - (melt_p - triple_p) * 7.5e-8

df = pd.DataFrame(
    {
        BOUNDARY: ["Solid ↔ Gas (Sublimation)"] * len(sub_t)
        + ["Liquid ↔ Gas (Vaporization)"] * len(vap_t)
        + ["Solid ↔ Liquid (Melting)"] * len(melt_t)
        + [CRITICAL_POINT, TRIPLE_POINT],
        TEMPERATURE: np.concatenate([sub_t, vap_t, melt_t, [critical_t, triple_t]]),
        PRESSURE: np.concatenate([sub_p, vap_p, melt_p, [critical_p, triple_p]]),
    }
)

# Plot: reads only df and the constants above
t_span = df[TEMPERATURE].max() - df[TEMPERATURE].min()
t_range = (df[TEMPERATURE].min() - 0.045 * t_span, df[TEMPERATURE].max() + 0.32 * t_span)
y_ticks = [{"value": k, "label": fmt_p(10.0**k)} for k in range(0, math.ceil(math.log10(df[PRESSURE].max())) + 1, 2)]

# Title: 46 chars < 67 baseline → no scaling needed, use default 66
title = "phase-diagram-pt · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    value_font_size=36,
    legend_font_size=44,
    legend_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    major_label_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    value_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    stroke_width=5,
    opacity=0.92,
    opacity_hover=1.0,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="6,6",
    tooltip_font_size=36,
    tooltip_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    tooltip_border_radius=8,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=TEMPERATURE,
    y_title=PRESSURE,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=22,
    dots_size=2,
    stroke=True,
    show_x_guides=True,
    show_y_guides=True,
    explicit_size=True,
    truncate_legend=-1,
    spacing=20,
    margin=40,
    margin_bottom=120,
    margin_left=220,
    margin_right=160,
    tooltip_fancy_mode=True,
    tooltip_border_radius=8,
    xrange=t_range,
    print_values=False,
    x_value_formatter=lambda x: f"{x:.0f} K",
    value_formatter=fmt_log,
    y_labels=y_ticks,
    y_label_rotation=0,
)

# One series per boundary, then the single-row landmark points: Imprint order green, lavender, blue, ochre, red
landmarks = []  # single-row groups: (name, temperature, pressure), in the order they are added
for name, rows in df.groupby(BOUNDARY, sort=False):
    points = [
        {"value": (float(t), math.log10(p)), "label": f"{name}: {t:.0f} K, {fmt_p(p)}"}
        for t, p in zip(rows[TEMPERATURE], rows[PRESSURE], strict=True)
    ]
    if len(points) > 1:
        chart.add(
            name,
            points,
            show_dots=False,
            stroke_style={"width": 8, "linecap": "round", "linejoin": "round"},
            formatter=fmt_log,
        )
    else:
        t, p = rows[TEMPERATURE].iloc[0], rows[PRESSURE].iloc[0]
        landmarks.append((name, t, p))
        chart.add(f"{name} ({t:g} K, {fmt_p(p)})", points, dots_size=18, stroke=False, formatter=fmt_log)

# SVG post-processing: frame removal, phase region labels, callout annotations
svg = chart.render(is_unicode=True)
svg = svg.replace("</style>", "\nrect.background { stroke: none !important; stroke-width: 0 !important; }</style>", 1)

# Pixel position of each landmark dot pygal drew (the landmark series come last, one dot each)
shift_x, shift_y = map(float, re.search(r'translate\(([-\d.]+), ([-\d.]+)\)"\s+class="plot overlay"', svg).groups())
dots = [(float(x) + shift_x, float(y) + shift_y) for x, y in re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)"', svg)]
dots = dots[len(dots) - len(landmarks) :] if len(dots) >= len(landmarks) else []  # a missing value drops its dot
FONT = "font-family:DejaVu Sans,Helvetica,Arial,sans-serif;"
extra = []


def svg_text(x, y, text, style, anchor="start"):
    return f'<text x="{x:.0f}" y="{y:.0f}" style="{FONT}{style}text-anchor:{anchor};">{text}</text>'


# Callouts: the lower-pressure landmark (triple point) opens to the lower right, the other to the lower left
by_pressure = sorted(zip(landmarks, dots, strict=False), key=lambda item: item[0][2])
for rank, ((name, t, p), (x_d, y_d)) in enumerate(by_pressure):
    lower_right = rank == 0
    drop = 70 if lower_right else 230
    x_t, y_t = x_d + (125 if lower_right else -40), y_d + drop + 15 + (0 if lower_right else 25)
    anchor = "start" if lower_right else "end"
    extra.append(
        f'<line x1="{x_d:.0f}" y1="{y_d:.0f}" x2="{x_d + (110 if lower_right else -50):.0f}" '
        f'y2="{y_d + drop:.0f}" style="stroke:{INK_MUTED};stroke-width:2;opacity:0.7;"/>'
    )
    extra.append(svg_text(x_t, y_t, name, f"font-size:36px;fill:{INK};font-weight:600;", anchor))
    extra.append(svg_text(x_t, y_t + 45, f"{t:g} K  ·  {fmt_p(p)}", f"font-size:36px;fill:{INK_MUTED};", anchor))

# Phase region labels, placed relative to the two landmarks, colored by boundary membership
if by_pressure[1:]:
    (_, (tri_x, tri_y)), (_, (crit_x, crit_y)) = by_pressure[0], by_pressure[-1]
    region = "font-size:52px;font-weight:700;letter-spacing:4px;opacity:0.8;fill:"
    extra.append(svg_text(tri_x - 270, tri_y - 320, "SOLID", region + IMPRINT_PALETTE[2] + ";", "middle"))
    extra.append(svg_text(tri_x + 290, crit_y + 115, "LIQUID", region + IMPRINT_PALETTE[1] + ";", "middle"))
    extra.append(svg_text(tri_x + 620, tri_y + 215, "GAS", region + IMPRINT_PALETTE[0] + ";", "middle"))
    for k, word in enumerate(("SUPERCRITICAL", "FLUID")):
        small = "font-size:36px;font-weight:700;letter-spacing:4px;opacity:0.8;fill:" + IMPRINT_PALETTE[3] + ";"
        extra.append(svg_text(crit_x + 330, crit_y - 60 + 45 * k, word, small, "middle"))

svg = svg.replace("</svg>", "".join(extra) + "</svg>")
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800)

chart.render_to_file(f"plot-{THEME}.html")
