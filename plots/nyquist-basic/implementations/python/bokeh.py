""" anyplot.ai
nyquist-basic: Nyquist Plot for Control Systems
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

# Remove the script's own directory from sys.path so that `import bokeh` resolves
# to the installed package rather than this file (which shares the name "bokeh.py").
import os as _os
import sys as _sys


_here = _os.path.dirname(_os.path.abspath(__file__))
_sys.path = [p for p in _sys.path if not p or _os.path.abspath(p) != _here]
del _sys, _os, _here

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

COLOR_POS = IMPRINT_PALETTE[0]  # brand green — positive frequency arc (first series)
COLOR_NEG = IMPRINT_PALETTE[2]  # blue — negative frequency mirror arc
COLOR_CRITICAL = IMPRINT_PALETTE[4]  # matte red — critical point (-1, 0), semantic danger anchor
COLOR_GM_LINE = IMPRINT_PALETTE[3]  # ochre — gain margin reference segment

# Constants
CRITICAL_POINT = -1.0  # the Nyquist critical point (-1, 0) of any open-loop response
UNIT_RADIUS = 1.0  # the unit circle marks |G| = 1

# Columns: set these to your table's column names
REAL = "Real"  # role: real
IMAGINARY = "Imaginary"  # role: imaginary
FREQUENCY = "Frequency (rad/s)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Open-loop transfer function G(s) = 50 / ((s+1)(s+2)(s+5)), a stable third-order system
poles = np.array([-1.0, -2.0, -5.0])
gain_k = 50.0
omega = np.concatenate(
    [np.logspace(-3, -1, 100), np.logspace(-1, 0.5, 300), np.logspace(0.5, 1.5, 200), np.logspace(1.5, 3, 100)]
)
response = gain_k / np.prod(np.array([1j * omega - p for p in poles]), axis=0)
df = pd.DataFrame({FREQUENCY: omega, REAL: response.real, IMAGINARY: response.imag})

# Plot: reads only df and the constants above
curve = df.sort_values(FREQUENCY).reset_index(drop=True)
freq = curve[FREQUENCY].to_numpy()
real_part = curve[REAL].to_numpy()
imag_part = curve[IMAGINARY].to_numpy()
n = len(curve)

magnitude = np.hypot(real_part, imag_part)
phase_deg = np.degrees(np.arctan2(imag_part, real_part))
MAGNITUDE = "|G(jω)|"
PHASE = "Phase (°)"

# Conjugate-symmetric mirror for negative frequencies
real_mirror = real_part[::-1]
imag_mirror = -imag_part[::-1]

# Gain crossover: first |G| = 1 crossing
above = magnitude > UNIT_RADIUS
gain_hits = np.flatnonzero(above[:-1] != above[1:])
gain_cross_idx = int(gain_hits[0]) if len(gain_hits) else None

# Phase crossover: first Im(G) sign change on the negative real axis
phase_hits = np.flatnonzero((imag_part[:-1] * imag_part[1:] < 0) & (real_part[:-1] < 0))
phase_cross_idx = int(phase_hits[0]) if len(phase_hits) else None

phase_margin_deg = 180 + phase_deg[gain_cross_idx] if gain_cross_idx is not None else None
gain_margin_db = (
    20 * np.log10(-abs(CRITICAL_POINT) / real_part[phase_cross_idx]) if phase_cross_idx is not None else None
)

source_pos = ColumnDataSource(
    {REAL: real_part, IMAGINARY: imag_part, FREQUENCY: freq, MAGNITUDE: magnitude, PHASE: phase_deg}
)
source_neg = ColumnDataSource({REAL: real_mirror, IMAGINARY: imag_mirror})

theta = np.linspace(0, 2 * np.pi, 200)
unit_x = (UNIT_RADIUS * np.cos(theta)).tolist()
unit_y = (UNIT_RADIUS * np.sin(theta)).tolist()

# Square 2400×2400: spec requires 1:1 aspect ratio so the unit circle is circular.
# Equal x/y data extents (same span) on a square canvas gives 1:1 pixel scaling
# without match_aspect=True (which causes Bokeh to shrink the rendered height).
W, H = 2400, 2400

x_lo_raw = min(np.nanmin(real_part), CRITICAL_POINT * 1.5) * 1.2
x_hi_raw = max(np.nanmax(real_part), UNIT_RADIUS) * 1.15
y_ext = max(np.nanmax(np.abs(imag_part)), UNIT_RADIUS * 1.2) * 1.2

# Force equal data extents so 1 unit on x == 1 unit on y (circle appears circular)
span = max(x_hi_raw - x_lo_raw, 2 * y_ext) * 1.02
x_center = (x_lo_raw + x_hi_raw) / 2
x_lo = x_center - span / 2
x_hi = x_center + span / 2
y_lo = -span / 2
y_hi = span / 2
unit = span / 70  # label offsets as a fraction of the visible extent

p = figure(
    width=W,
    height=H,
    title="nyquist-basic · python · bokeh · anyplot.ai",
    x_axis_label=REAL,
    y_axis_label=IMAGINARY,
    x_range=Range1d(x_lo, x_hi),
    y_range=Range1d(y_lo, y_hi),
    toolbar_location=None,  # prevents toolbar from adding height to the PNG
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# ── Reference elements ────────────────────────────────────────────────────────
p.line(
    unit_x, unit_y, line_color=INK_SOFT, line_width=2, line_dash="dashed", line_alpha=0.45, legend_label="Unit circle"
)

p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_width=1.5, line_alpha=0.35))
p.add_layout(Span(location=0, dimension="height", line_color=INK_SOFT, line_width=1.5, line_alpha=0.35))

if phase_cross_idx is not None:
    p.line(
        [real_part[phase_cross_idx], CRITICAL_POINT],
        [0.0, 0.0],
        line_color=COLOR_GM_LINE,
        line_width=3,
        line_dash="dotted",
        line_alpha=0.75,
    )

# ── Nyquist curves ────────────────────────────────────────────────────────────
line_pos = p.line(
    x=REAL, y=IMAGINARY, source=source_pos, line_color=COLOR_POS, line_width=4, line_alpha=0.95, legend_label="ω > 0"
)
p.line(
    x=REAL,
    y=IMAGINARY,
    source=source_neg,
    line_color=COLOR_NEG,
    line_width=2.5,
    line_dash="dashed",
    line_alpha=0.65,
    legend_label="ω < 0",
)

# ── Critical point (-1, 0) ────────────────────────────────────────────────────
p.scatter(
    [CRITICAL_POINT],
    [0],
    size=38,
    marker="x",
    color=COLOR_CRITICAL,
    line_width=7,
    legend_label=f"Critical point ({CRITICAL_POINT:g}, 0)".replace("-", "−"),
)

# ── Direction arrows — positive frequency arc ─────────────────────────────────
for idx in [n // 6, n // 3, n * 2 // 3]:
    if idx < n - 5:
        dx = real_part[idx + 5] - real_part[idx]
        dy = imag_part[idx + 5] - imag_part[idx]
        p.scatter(
            [real_part[idx]],
            [imag_part[idx]],
            size=20,
            marker="triangle",
            color=COLOR_POS,
            angle=[np.arctan2(dy, dx) - np.pi / 2],
            alpha=0.9,
        )

# ── Direction arrows — negative frequency mirror arc ──────────────────────────
for idx in [n // 6, n // 3, n * 2 // 3]:
    ridx = n - 1 - idx
    if ridx > 5 and ridx + 5 < len(real_mirror):
        dx = real_mirror[ridx + 5] - real_mirror[ridx]
        dy = imag_mirror[ridx + 5] - imag_mirror[ridx]
        if abs(dx) + abs(dy) > 1e-8:
            p.scatter(
                [real_mirror[ridx]],
                [imag_mirror[ridx]],
                size=18,
                marker="triangle",
                color=COLOR_NEG,
                angle=[np.arctan2(dy, dx) - np.pi / 2],
                alpha=0.65,
            )

# ── Crossover annotations ─────────────────────────────────────────────────────
if gain_cross_idx is not None:
    p.scatter(
        [real_part[gain_cross_idx]],
        [imag_part[gain_cross_idx]],
        size=28,
        marker="circle",
        color=COLOR_POS,
        line_color=PAGE_BG,
        line_width=3,
    )
    pm_text = f"  PM={phase_margin_deg:.1f}°"
    p.add_layout(
        Label(
            x=real_part[gain_cross_idx] + 1.4 * unit,
            y=imag_part[gain_cross_idx] - 3.5 * unit,
            text=f"Gain x-over ω={freq[gain_cross_idx]:.2f} rad/s{pm_text}",
            text_font_size="22pt",
            text_color=COLOR_POS,
            text_font_style="bold",
        )
    )

if phase_cross_idx is not None:
    p.scatter(
        [real_part[phase_cross_idx]],
        [imag_part[phase_cross_idx]],
        size=28,
        marker="diamond",
        color=COLOR_CRITICAL,
        line_color=PAGE_BG,
        line_width=3,
    )
    gm_text = f"  GM={gain_margin_db:.1f} dB"
    p.add_layout(
        Label(
            x=real_part[phase_cross_idx] - 1.4 * unit,
            y=imag_part[phase_cross_idx] + 5.6 * unit,
            text=f"Phase x-over ω={freq[phase_cross_idx]:.2f}{gm_text}",
            text_font_size="22pt",
            text_color=COLOR_CRITICAL,
            text_font_style="bold",
        )
    )

p.add_layout(
    Label(
        x=real_part[0] + 0.6 * unit,
        y=imag_part[0] - 1.4 * unit,
        text="ω → 0",
        text_font_size="22pt",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)
p.add_layout(
    Label(
        x=real_part[-1] + 3.4 * unit,
        y=imag_part[-1] - 2.0 * unit,
        text="ω → ∞",
        text_font_size="22pt",
        text_color=INK_MUTED,
        text_font_style="italic",
    )
)

# Frequency labels at the decades that lie on the outer locus (not at the ω → 0 end or the origin cluster)
decades = 10.0 ** np.arange(np.ceil(np.log10(np.nanmin(freq))) + 1, np.floor(np.log10(np.nanmax(freq))))
for kf in decades:
    idx = int(np.argmin(np.abs(freq - kf)))
    if 0.005 * np.nanmax(magnitude) <= magnitude[idx] < 0.99 * np.nanmax(magnitude):
        p.add_layout(
            Label(
                x=real_part[idx] + 1.7 * unit,
                y=imag_part[idx] + (2.6 if magnitude[idx] > 0.1 * np.nanmax(magnitude) else -4.3) * unit,
                text=f"ω={kf:g}",
                text_font_size="22pt",
                text_color=INK_MUTED,
                text_font_style="italic",
            )
        )

# ── Hover tool ────────────────────────────────────────────────────────────────
p.add_tools(
    HoverTool(
        renderers=[line_pos],
        tooltips=[
            ("ω", f"@{{{FREQUENCY}}}{{0.000}} rad/s"),
            ("G(jω)", f"@{{{REAL}}}{{0.000}} + @{{{IMAGINARY}}}{{0.000}}j"),
            (MAGNITUDE, f"@{{{MAGNITUDE}}}{{0.000}}"),
            ("Phase", f"@{{{PHASE}}}{{0.0}}°"),
        ],
        point_policy="snap_to_data",
        mode="mouse",
    )
)

# ── Chrome styling ────────────────────────────────────────────────────────────
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.offset = 12

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_tick_out = 0
p.yaxis.major_tick_out = 0

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.92
p.legend.border_line_color = INK_SOFT
p.legend.border_line_width = 1.5
p.legend.glyph_width = 36
p.legend.glyph_height = 36
p.legend.spacing = 8
p.legend.padding = 14
p.legend.margin = 20

# ── Save ──────────────────────────────────────────────────────────────────────
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot the saved HTML with headless Chrome, viewport pinned to the canvas
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)

driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# The headless window reserves a phantom title-bar height; pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so the anti-aliased canvas edge shows no white line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
