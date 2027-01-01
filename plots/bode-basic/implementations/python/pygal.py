""" anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import io
import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from PIL import Image, ImageDraw, ImageFont
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAG_H, PHASE_H = 960, 840  # panel heights; the top one is taller so its y title fits on one line
X_SHIFT = 5.0  # log10 frequencies are drawn shifted by this, so pygal's x = 0 axis line stays outside the range

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE = "Gain (dB)"  # role: magnitude_db
PHASE = "Phase (°)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order open loop: 5 Hz resonant pair (zeta 0.2) plus a real pole at 50 Hz
freq = np.logspace(-1, 3, 500)
s = 2j * np.pi * freq
wn = 2 * np.pi * 5.0
pole = 2 * np.pi * 50.0
response = (wn**2 * pole) / ((s + pole) * (s**2 + 2 * 0.2 * wn * s + wn**2))
df = pd.DataFrame(
    {FREQUENCY: freq, MAGNITUDE: 20 * np.log10(np.abs(response)), PHASE: np.degrees(np.unwrap(np.angle(response)))}
)

# Plot: reads only df and the constants above
f = df[FREQUENCY].to_numpy()
mag = df[MAGNITUDE].to_numpy()
phase = df[PHASE].to_numpy()
x = np.log10(f) + X_SHIFT


def crossing(i, level, series, other):
    """Log-frequency of the crossing of `series` with `level` between samples i and i+1, and `other` there."""
    t = (level - series[i]) / (series[i + 1] - series[i])
    return x[i] + t * (x[i + 1] - x[i]), other[i] + t * (other[i + 1] - other[i])


# Gain crossover: first 0 dB crossing after the peak; phase crossover: first -180 crossing.
# Each is interpolated between the two samples around it.
peak = int(np.nanargmax(mag))
gc = np.where(np.diff(np.sign(mag[peak:])))[0]
pc = np.where(np.diff(np.sign(phase + 180)))[0]
gc_x, gc_phase = crossing(peak + int(gc[0]), 0.0, mag, phase) if len(gc) else (None, None)
pc_x, pc_mag = crossing(int(pc[0]), -180.0, phase, mag) if len(pc) else (None, None)
gc_f = 10 ** (gc_x - X_SHIFT) if len(gc) else None
pc_f = 10 ** (pc_x - X_SHIFT) if len(pc) else None

# Axis ranges from the data, on 20 dB and 45 degree steps
mag_lo, mag_hi = 20 * np.floor(np.nanmin(mag) / 20), 20 * np.ceil(np.nanmax(mag) / 20)
phase_lo, phase_hi = 45 * np.floor(np.nanmin(phase) / 45), 45 * np.ceil(np.nanmax(phase) / 45)
mag_labels = [float(v) for v in np.arange(mag_lo, mag_hi + 1, 20)]
phase_labels = [float(v) for v in np.arange(phase_lo, phase_hi + 1, 45)]

# One tick size for all x labels: every decade and half-decade from the data's span
decades = np.arange(np.ceil(np.log10(np.nanmin(f))), np.floor(np.log10(np.nanmax(f))) + 1)
x_ticks = sorted(float(d + X_SHIFT + off) for d in decades for off in (0.0, np.log10(5)))
x_ticks = [t for t in x_ticks if np.nanmin(x) - 1e-9 <= t <= np.nanmax(x) + 1e-9]
x_major = [float(d + X_SHIFT) for d in decades]

curve = {"linecap": "round", "linejoin": "round"}
ref = {"width": 3, "dasharray": "18,10"}
margin_style = {"width": 4, "dasharray": "8,5"}


def pretty(v):
    return f"{10 ** (v - X_SHIFT):.4g}"


style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=3,
    opacity=1.0,
    opacity_hover=0.85,
    font_family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif",
    title_font_family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif",
    label_font_family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif",
    legend_font_family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif",
)

panel_kwargs = {
    "width": 3200,
    "style": style,
    "show_legend": True,
    "legend_at_bottom": True,
    "legend_at_bottom_columns": 3,
    "show_y_guides": True,
    "show_x_guides": True,
    "margin": 20,
    "margin_left": 150,
    "margin_right": 70,
    "margin_bottom": 140,
    "dots_size": 0,
    "stroke": True,
    "truncate_label": -1,
    "print_values": False,
    "x_value_formatter": pretty,
    "tooltip_fancy_mode": True,
    "tooltip_border_radius": 8,
    "css": [
        "file://style.css",
        "file://graph.css",
        "inline:.series.serie-0 .line { stroke-width: 8px !important; }",  # response curve, thicker than the grid
    ],
    "show_minor_x_labels": True,
    "x_labels": x_ticks,
    "x_labels_major": x_major,
}

x_lo, x_hi = float(np.nanmin(x)), float(np.nanmax(x))
mag_pts = list(zip(x.tolist(), mag.tolist(), strict=True))
phase_pts = list(zip(x.tolist(), phase.tolist(), strict=True))

# Magnitude panel (top)
mag_chart = pygal.XY(
    **panel_kwargs,
    title="bode-basic · python · pygal · anyplot.ai",
    y_title=MAGNITUDE,
    range=(float(mag_lo), float(mag_hi)),
    y_labels=mag_labels,
    margin_top=40,
    height=MAG_H,
)
mag_chart.add(
    "Magnitude",
    mag_pts,
    show_dots=False,
    formatter=lambda p: f"{10 ** (p[0] - X_SHIFT):.2g} Hz → {p[1]:.1f} dB",
    stroke_style=curve,
)
mag_chart.add("0 dB", [(x_lo, 0.0), (x_hi, 0.0)], show_dots=False, stroke_style=ref)
if pc_x is not None:
    gain_margin = -pc_mag
    mag_chart.add(
        f"Gain margin: {gain_margin:.1f} dB",
        [(float(pc_x), float(pc_mag)), (float(pc_x), 0.0)],
        show_dots=True,
        dots_size=8,
        formatter=lambda p: f"{10 ** (p[0] - X_SHIFT):.3g} Hz → {p[1]:.1f} dB",
        stroke_style=margin_style,
    )

# Phase panel (bottom)
phase_chart = pygal.XY(
    **panel_kwargs,
    x_title=FREQUENCY,
    y_title=PHASE,
    range=(float(phase_lo), float(phase_hi)),
    y_labels=phase_labels,
    margin_top=10,
    height=PHASE_H,
)
phase_chart.add(
    "Phase",
    phase_pts,
    show_dots=False,
    formatter=lambda p: f"{10 ** (p[0] - X_SHIFT):.2g} Hz → {p[1]:.1f}°",
    stroke_style=curve,
)
phase_chart.add("-180°", [(x_lo, -180.0), (x_hi, -180.0)], show_dots=False, stroke_style=ref)
if gc_x is not None:
    phase_margin = 180 + gc_phase
    phase_chart.add(
        f"Phase margin: {phase_margin:.1f}°",
        [(float(gc_x), float(gc_phase)), (float(gc_x), -180.0)],
        show_dots=True,
        dots_size=8,
        formatter=lambda p: f"{10 ** (p[0] - X_SHIFT):.3g} Hz → {p[1]:.1f}°",
        stroke_style=margin_style,
    )

# Compose the two panels into the 3200×1800 canvas
mag_png = cairosvg.svg2png(bytestring=mag_chart.render(), output_width=3200, output_height=MAG_H)
phase_png = cairosvg.svg2png(bytestring=phase_chart.render(), output_width=3200, output_height=PHASE_H)
combined = Image.new("RGB", (3200, 1800), PAGE_BG)
combined.paste(Image.open(io.BytesIO(mag_png)), (0, 0))
combined.paste(Image.open(io.BytesIO(phase_png)), (0, MAG_H))
draw = ImageDraw.Draw(combined)
draw.line([(150, MAG_H), (3130, MAG_H)], fill=INK_MUTED, width=1)

# Margin annotations in the empty corners of each panel: below the curve (magnitude), above it (phase)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
notes = []
if pc_x is not None:
    notes.append((f"Gain margin: {gain_margin:.1f} dB @ {pc_f:.1f} Hz", (560, 560), IMPRINT_PALETTE[2]))
if gc_x is not None:
    notes.append((f"Phase margin: {phase_margin:.1f}° @ {gc_f:.1f} Hz", (1790, MAG_H + 60), IMPRINT_PALETTE[2]))
for text, (nx, ny), color in notes:
    left, top, right, bottom = draw.textbbox((nx, ny), text, font=font)
    draw.rounded_rectangle(
        [(left - 20, top - 14), (right + 20, bottom + 14)], radius=12, fill=ELEVATED_BG, outline=INK_MUTED, width=2
    )
    draw.text((nx, ny), text, fill=INK if THEME == "dark" else color, font=font)

combined.save(f"plot-{THEME}.png", dpi=(300, 300))

# Interactive HTML: both pygal panels with their tooltips
panels = [
    c.render(is_unicode=True).replace('<?xml version="1.0" encoding="utf-8"?>', "") for c in (mag_chart, phase_chart)
]
html_content = (
    "<!DOCTYPE html>\n<html>\n<head>\n"
    "    <title>bode-basic · python · pygal · anyplot.ai</title>\n"
    "    <style>\n"
    f"        body {{ font-family: 'Helvetica Neue', sans-serif; background: {PAGE_BG}; margin: 0; padding: 40px 20px; }}\n"
    "        .container { max-width: 1200px; margin: 0 auto; }\n"
    "        .chart { width: 100%; margin: 8px 0; }\n"
    "    </style>\n</head>\n<body>\n"
    "    <div class='container'>\n"
    f"        <div class='chart'>{panels[0]}</div>\n"
    f"        <div class='chart'>{panels[1]}</div>\n"
    "    </div>\n</body>\n</html>"
)
with open(f"plot-{THEME}.html", "w") as fh:
    fh.write(html_content)
