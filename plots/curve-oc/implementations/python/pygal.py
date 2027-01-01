""" anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os
import re
import sys


# This file is named pygal.py — remove its own directory from sys.path so that
# `import pygal` resolves to the installed package, not this script itself.
_thisdir = os.path.dirname(os.path.abspath(__file__))
if _thisdir in sys.path:
    sys.path.remove(_thisdir)

from math import comb

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions, canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
RISK_RED = IMPRINT_PALETTE[4]  # semantic: producer's and consumer's risk

# Constants
AQL = 0.01  # Acceptable Quality Level (1%)
LTPD = 0.08  # Lot Tolerance Percent Defective (8%)
Y_TOP = 1.05  # headroom above certain acceptance (P = 1)
LABEL_DX, LABEL_DY = 90, -120  # beta label offset from its dot (px): free space right of LTPD

# Columns: set these to your table's column names
FRACTION = "Fraction Defective (p)"  # role: fraction_defective
ACCEPT = "P(accept)"  # role: probability_acceptance
PLAN = "Sampling plan"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
# Single-sample plans (n, c); P(accept) = sum C(n,k) p^k (1-p)^(n-k) for k = 0..c
fraction_defective = np.arange(0, 151) / 1000  # 0% to 15% in 0.1% steps (hits AQL and LTPD exactly)
rows = []
for n, c in [(50, 1), (50, 2), (100, 2), (100, 3)]:
    p = fraction_defective
    accept = sum(comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(c + 1))
    rows.append(pd.DataFrame({FRACTION: p, ACCEPT: accept, PLAN: f"n={n}, c={c}"}))
df = pd.concat(rows, ignore_index=True)

# Plot
plans = list(df[PLAN].unique())
curves = {plan: df[df[PLAN] == plan].dropna(subset=[FRACTION, ACCEPT]).sort_values(FRACTION) for plan in plans}
x_max = float(df[FRACTION].max())


def accept_at(plan, p):
    """P(accept) of a plan at fraction defective p, read from its curve."""
    return float(np.interp(p, curves[plan][FRACTION], curves[plan][ACCEPT]))


# Risk points sit on the reference plan: the one with the lowest consumer's risk at LTPD
reference = min(plans, key=lambda plan: accept_at(plan, LTPD))
pa_at_aql = accept_at(reference, AQL)
alpha = 1 - pa_at_aql
beta = accept_at(reference, LTPD)

# x ticks: the AQL and LTPD marks plus five even steps, dropping steps that crowd a mark
marks = [AQL, LTPD]
steps = [t for t in np.linspace(0, x_max, 6) if all(abs(t - m) > 0.06 * x_max for m in marks)]
x_ticks = sorted({*marks, *steps})

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=[IMPRINT_PALETTE[i] for i in range(len(plans))] + [INK_MUTED, INK_MUTED, RISK_RED, RISK_RED],
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    font_family="sans-serif",
    tooltip_font_size=36,
    opacity=0.9,
    opacity_hover=1.0,
)

# Line styles by plan position: dashes and widths back the color so plans stay distinguishable near p=0
linestyles = [
    {"width": "7px", "dasharray": "16, 10", "linecap": "round"},
    {"width": "7px", "dasharray": "4, 8", "linecap": "round"},
    {"width": "13px", "linecap": "round", "linejoin": "round"},
    {"width": "7px", "linecap": "round", "linejoin": "round"},
]

# The base style's `.reactive{stroke-width}` sits on each path and beats the width inherited from
# the series group, so the per-series widths are repeated on the path with !important.
chart = pygal.XY(
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.series.serie-0 .reactive{stroke-width:7px!important}",
        "inline:.series.serie-1 .reactive{stroke-width:7px!important}",
        "inline:.series.serie-2 .reactive{stroke-width:13px!important}",
        "inline:.series.serie-3 .reactive{stroke-width:7px!important}",
    ],
    width=3200,
    height=1800,
    style=custom_style,
    title="curve-oc · python · pygal · anyplot.ai",
    x_title=FRACTION,
    y_title=ACCEPT,
    show_dots=False,
    stroke=True,
    fill=False,
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=28,
    truncate_legend=-1,
    range=(0, Y_TOP),
    xrange=(0, x_max),
    x_value_formatter=lambda x: f"{x:.0%}",
    value_formatter=lambda y: f"{y:.2f}",
    allow_interruptions=True,
    x_labels=x_ticks,
    y_labels=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
    show_minor_y_labels=True,
    js=[],
    print_values=False,
    margin_top=40,
    margin_bottom=80,
    margin_left=60,
    spacing=20,
)

for i, plan in enumerate(plans):
    chart.add(
        plan,
        list(zip(curves[plan][FRACTION].tolist(), curves[plan][ACCEPT].tolist(), strict=True)),
        show_dots=False,
        stroke_style=linestyles[i % len(linestyles)],
        formatter=lambda v: f"P(accept)={v[1]:.3f}" if isinstance(v, (list, tuple)) else f"{v:.3f}",
    )

# AQL vertical reference line — thin dashed, subordinate to curves
chart.add(
    f"AQL ({AQL:.0%})",
    [(AQL, 0), (AQL, Y_TOP)],
    show_dots=False,
    stroke_style={"width": "4px", "dasharray": "14, 8", "linecap": "round"},
)

# LTPD vertical reference line
chart.add(
    f"LTPD ({LTPD:.0%})",
    [(LTPD, 0), (LTPD, Y_TOP)],
    show_dots=False,
    stroke_style={"width": "4px", "dasharray": "14, 8", "linecap": "round"},
)

# Producer's risk point (alpha at AQL for n=100, c=2)
chart.add(
    f"α={alpha:.1%} (producer risk)",
    [(AQL, pa_at_aql)],
    stroke=False,
    show_dots=True,
    dots_size=22,
    formatter=lambda v: f"α={1 - v[1]:.1%}" if isinstance(v, (list, tuple)) else f"{v:.3f}",
)

# Consumer's risk point (beta at LTPD for n=100, c=2)
chart.add(
    f"β={beta:.1%} (consumer risk)",
    [(LTPD, beta)],
    stroke=False,
    show_dots=True,
    dots_size=22,
    formatter=lambda v: f"β={v[1]:.1%}" if isinstance(v, (list, tuple)) else f"{v:.3f}",
)

# Post-process SVG: inject CSS to remove the 4-sided box frame (top/right spines).
# Pygal draws a full border rect around the plot area; there is no built-in option
# to suppress individual sides, so we hide the rect stroke via CSS.
_svg = chart.render()
_frame_css = (
    b'<style type="text/css">'
    b".graph .plot .background{stroke:none!important}"
    b".graph .plot rect.background{stroke:none!important}"
    b"</style>"
)
_svg_patched = (
    _svg.replace(b"</defs>", _frame_css + b"</defs>", 1)
    if b"</defs>" in _svg
    else _svg.replace(b"</svg>", _frame_css + b"</svg>", 1)
)

# Risk labels: pygal cannot place free text, so read the two risk dots (drawn last) from the SVG
# and add text beside them in the plot group's own coordinates.
_dots = re.findall(rb'<circle cx="([^"]+)" cy="([^"]+)" r="22"', _svg_patched)[-2:]
(ax, ay), (bx, by) = [(float(x), float(y)) for x, y in _dots]
_shift = re.search(rb'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot text-overlay">', _svg_patched)
_risk_labels = (
    f'<g transform="translate({_shift.group(1).decode()}, {_shift.group(2).decode()})" '
    f'font-family="sans-serif" font-size="38" fill="{INK}">'
    f'<text x="{ax - 12:.1f}" y="{ay + 62:.1f}" text-anchor="end">α={alpha:.1%}</text>'
    f'<line x1="{bx + 22:.1f}" y1="{by - 10:.1f}" x2="{bx + LABEL_DX - 8:.1f}" y2="{by + LABEL_DY - 12:.1f}" '
    f'stroke="{INK}" stroke-width="2"/>'
    f'<text x="{bx + LABEL_DX:.1f}" y="{by + LABEL_DY:.1f}" text-anchor="start">β={beta:.1%}</text>'
    "</g>"
).encode()
_svg_patched = _svg_patched.replace(b"</svg>", _risk_labels + b"</svg>", 1)

cairosvg.svg2png(bytestring=_svg_patched, write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(_svg_patched)
