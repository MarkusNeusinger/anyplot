"""anyplot.ai
mohr-circle: Mohr's Circle for Stress Analysis
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import importlib.util
import os
import sys

import numpy as np


# Ensure we import the installed pygal package, not this file
pygal_spec = importlib.util.find_spec("pygal")
if pygal_spec and pygal_spec.origin != __file__:
    import pygal
    from pygal.style import Style
else:
    _script_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir]
    try:
        import pygal
        from pygal.style import Style
    finally:
        sys.path.insert(0, _script_dir)

# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LABEL_GAP = 34  # px between a point's center and the start of its label


def signed(value, fmt=".1f"):
    """Format a number with a true minus sign."""
    return format(value, fmt).replace("-", "\u2212")


# Data: concrete column under eccentric axial load + lateral shear; replace with your own stress state
sigma_x = 110  # Normal stress in x-direction (MPa) — axial + bending
sigma_y = -10  # Normal stress in y-direction (MPa) — transverse compression
tau_xy = 30  # Shear stress on xy-plane (MPa) — lateral force

# Plot: everything below derives from the stress state above
# Mohr's Circle parameters
center = (sigma_x + sigma_y) / 2
radius = np.sqrt(((sigma_x - sigma_y) / 2) ** 2 + tau_xy**2)
sigma_1 = center + radius
sigma_2 = center - radius
tau_max = radius
theta_p2 = np.degrees(np.arctan2(tau_xy, (sigma_x - sigma_y) / 2))

# Circle points (200 points for smooth curve)
theta = np.linspace(0, 2 * np.pi, 200)
circle_pts = [(float(center + radius * np.cos(t)), float(radius * np.sin(t))) for t in theta]

# Reference stress points on the circle
point_a = (float(sigma_x), float(tau_xy))
point_b = (float(sigma_y), float(-tau_xy))

# 2θp angle arc — smaller radius keeps arc fully inside circle, improves dark-theme visibility
arc_r = radius * 0.45
arc_angles = np.linspace(0, np.radians(theta_p2), 50)
arc_mid = len(arc_angles) // 2
arc_pts = [
    {
        "value": (float(center + arc_r * np.cos(a)), float(arc_r * np.sin(a))),
        "label": f"2θp = {signed(theta_p2)}°" if i == arc_mid else None,
    }
    for i, a in enumerate(arc_angles)
]

# Label placement: which side of its point each label sits on, so labels stay outside the circle and change sides
# with the sign of the stresses. Offsets are relative to pygal's default label position (point + 44 px right, baseline
# 59 px below), expressed as CSS translate rules per series.
side_a = 1 if sigma_x >= center else -1  # A lies right of the center when sigma_x > center
up_a = 1 if tau_xy >= 0 else -1  # A lies above the sigma axis when tau_xy > 0
side_arc = 1 if np.cos(arc_angles[arc_mid]) >= 0 else -1
DEFAULT_DX, DEFAULT_DY = 44, 59  # pygal draws labels at point + (value_font_size, 4/3 * value_font_size)
ABOVE, CENTERED, BELOW = -25, 15, 72  # baseline offset from the point's center


def shift(side, baseline):
    """CSS declarations that move one printed label to its side of the point and set its text anchor."""
    dx = side * LABEL_GAP - DEFAULT_DX
    dy = baseline - DEFAULT_DY
    anchor = "start" if side > 0 else "end"
    return f"transform: translate({dx}px, {dy}px); text-anchor: {anchor};"


# pygal's own ".reactive" rule sets every line to stroke_width and beats the series-level width, so the widths are
# restated with !important (inline css carries no chart-id prefix): circle 7 px, arc 8 px, the reference lines and the
# A-B diameter thinner. Labels: A, B, sigma_1, sigma_2, +tau_max, -tau_max and 2 theta_p, each outside the circle.
chart_css = [
    "file://style.css",
    "file://graph.css",
    "inline:.series.serie-0 .line { stroke-width: 2px !important; stroke-opacity: 1 !important; }",
    "inline:.series.serie-1 .line { stroke-width: 7px !important; stroke-opacity: 1 !important; }",
    "inline:.series.serie-2 .line { stroke-width: 3px !important; stroke-opacity: 1 !important; }",
    "inline:.series.serie-5 .line { stroke-width: 8px !important; stroke-opacity: 1 !important; }",
    f"inline:.text-overlay .serie-2 text:nth-of-type(1) {{ {shift(side_a, ABOVE if up_a > 0 else BELOW)} }}",
    f"inline:.text-overlay .serie-2 text:nth-of-type(2) {{ {shift(-side_a, BELOW if up_a > 0 else ABOVE)} }}",
    f"inline:.text-overlay .serie-3 text:nth-of-type(1) {{ {shift(1, ABOVE)} }}",
    f"inline:.text-overlay .serie-3 text:nth-of-type(2) {{ {shift(-1, ABOVE)} }}",
    f"inline:.text-overlay .serie-4 text:nth-of-type(1) {{ {shift(1, ABOVE)} }}",
    f"inline:.text-overlay .serie-4 text:nth-of-type(2) {{ {shift(1, BELOW)} }}",
    f"inline:.text-overlay .serie-5 text:nth-of-type(1) {{ {shift(side_arc, CENTERED)} }}",
]

# Axis ranges — tight around circle with balanced padding
padding = 18
y_min = -(radius + padding)
y_max = radius + padding
# pygal's plot area is wider than tall (measured ~1.11:1); scale the x span to match so one MPa spans the same pixels on both axes
plot_aspect = 1.114
x_half = (y_max - y_min) / 2 * plot_aspect
x_min = float(center - x_half)
x_max = float(center + x_half)

# Reference lines through center (horizontal σ-axis + vertical at center)
ref_lines = [
    (float(x_min), 0.0),
    (float(x_max), 0.0),
    None,
    (float(center), float(y_min)),
    (float(center), float(y_max)),
]

# colors[0] = INK_MUTED for structural reference lines (neutral anchor, theme-adaptive)
# colors[1:] = Imprint palette, so Mohr's Circle = #009E73 (brand green, first categorical)
custom_colors = (INK_MUTED,) + IMPRINT_PALETTE[:5]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=custom_colors,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=44,
    value_colors=(INK,) * len(custom_colors),  # printed labels take the theme ink, not pygal's black
    tooltip_font_size=30,
    stroke_width=2.5,
    opacity=0.95,
    opacity_hover=1.0,
)

# Square canvas — equal aspect ratio ensures the circle appears as a true circle
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="mohr-circle · python · pygal · anyplot.ai",
    x_title="Normal Stress σ (MPa)",
    y_title="Shear Stress τ (MPa)",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    dots_size=5,
    stroke=True,
    show_x_guides=True,
    show_y_guides=True,
    truncate_legend=-1,
    range=(y_min, y_max),
    xrange=(x_min, x_max),
    x_value_formatter=lambda x: f"{x:.0f}",
    y_value_formatter=lambda y: f"{y:.0f} MPa",
    print_values=False,
    print_labels=True,
    css=chart_css,
)


def point_text(p):
    """Tooltip text of a stress point: its normal and shear stress in MPa."""
    return f"σ = {signed(p[0])} MPa, τ = {signed(p[1])} MPa"


# Reference lines through center (neutral structural layer — drawn behind data)
chart.add(
    "Reference axes",
    ref_lines,
    stroke=True,
    dots_size=0,
    stroke_style={"width": 2, "dasharray": "10, 6"},
    show_dots=False,
    allow_interruptions=True,
)

# Mohr's Circle outline — first categorical series → brand green #009E73
chart.add("Mohr's Circle", circle_pts, stroke=True, dots_size=0, stroke_style={"width": 7}, fill=False)

# Stress points A and B with diameter line
chart.add(
    f"A({sigma_x}, {tau_xy})  B({sigma_y}, {int(-tau_xy)})",
    [
        {"value": point_a, "label": f"A ({signed(sigma_x, 'd')}, {signed(tau_xy, 'd')})"},
        {"value": point_b, "label": f"B ({signed(sigma_y, 'd')}, {signed(-tau_xy, 'd')})"},
    ],
    formatter=point_text,
    stroke=True,
    dots_size=14,
    stroke_style={"width": 3, "dasharray": "8, 5"},
)

# Principal stresses on horizontal axis
chart.add(
    f"σ₁ = {sigma_1:.1f}, σ₂ = {sigma_2:.1f} MPa",
    [
        {"value": (float(sigma_1), 0.0), "label": f"σ₁ = {signed(sigma_1)}"},
        {"value": (float(sigma_2), 0.0), "label": f"σ₂ = {signed(sigma_2)}"},
    ],
    formatter=point_text,
    stroke=False,
    dots_size=16,
)

# Max shear stress at top and bottom of circle
chart.add(
    f"τ_max = ±{tau_max:.1f} MPa",
    [
        {"value": (float(center), float(tau_max)), "label": f"τ_max = {signed(tau_max)}"},
        {"value": (float(center), float(-tau_max)), "label": f"−τ_max = {signed(-tau_max)}"},
    ],
    formatter=point_text,
    stroke=False,
    dots_size=16,
)

# 2θp angle arc — bold stroke, higher width for dark-theme contrast
chart.add(f"2θp = {theta_p2:.1f}°", arc_pts, stroke=True, dots_size=0, stroke_style={"width": 8})

# Save — theme-suffixed filenames required by pipeline
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
