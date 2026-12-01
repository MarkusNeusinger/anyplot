"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#E3DFD4" if THEME == "light" else "#33322D"

# Imprint palette: all eight positions; the measured loop takes position 1 (brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
PREDICTED = INK_MUTED  # theme-adaptive muted: the normal reference loop
PEF_RED = IMPRINT_PALETTE[4]  # semantic emphasis on the key clinical point

# Constants
FEV1_SHARE = 0.79  # FEV1 as a share of FVC in a healthy adult; the loop has no time axis to read it from

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
np.random.seed(42)
n = 150
fvc, pef = 4.8, 9.5  # forced vital capacity (L), peak expiratory flow (L/s) of a healthy adult
fvc_pred, pef_pred = 5.2, 10.5  # predicted normal loop: slightly higher capacity

volume = np.linspace(0, fvc, n)
pef_volume = 0.15 * fvc
rise = volume <= pef_volume
# Expiratory limb: sharp rise to PEF then roughly linear decline
flow_exp = np.where(
    rise,
    pef * np.divide(volume, pef_volume, where=rise, out=np.zeros_like(volume)) ** 0.6,
    pef * np.clip(1 - (volume - pef_volume) / (fvc - pef_volume), 0, None) ** 1.3,
)
flow_exp = np.clip(flow_exp + np.random.normal(0, 0.05, n), 0, None)
# Inspiratory limb: symmetric U-shaped curve (negative flow) on the same volume grid
flow_insp = -6.0 * np.sin(np.pi * volume / fvc) ** 0.8 + np.random.normal(0, 0.04, n)[::-1]
for limb in (flow_exp, flow_insp):
    limb[[0, -1]] = 0

volume_pred = np.linspace(0, fvc_pred, n)
pef_volume_pred = 0.15 * fvc_pred
rise_pred = volume_pred <= pef_volume_pred
flow_pred_exp = np.where(
    rise_pred,
    pef_pred * np.divide(volume_pred, pef_volume_pred, where=rise_pred, out=np.zeros_like(volume_pred)) ** 0.6,
    pef_pred * np.clip(1 - (volume_pred - pef_volume_pred) / (fvc_pred - pef_volume_pred), 0, None) ** 1.3,
)
flow_pred_insp = -6.5 * np.sin(np.pi * volume_pred / fvc_pred) ** 0.8
for limb in (flow_pred_exp, flow_pred_insp):
    limb[[0, -1]] = 0

df = pd.DataFrame(
    {
        VOLUME: volume,
        FLOW_EXP: flow_exp,
        FLOW_INSP: flow_insp,
        VOLUME_PRED: volume_pred,
        FLOW_PRED_EXP: flow_pred_exp,
        FLOW_PRED_INSP: flow_pred_insp,
    }
)

# Plot: reads only df and the constants above
fvc = df[VOLUME].max()
pef_idx = int(df[FLOW_EXP].idxmax())  # PEF sits on the highest point of the measured expiratory limb
pef = df[FLOW_EXP][pef_idx]
fev1 = FEV1_SHARE * fvc
flow_all = df[[FLOW_EXP, FLOW_INSP, FLOW_PRED_EXP, FLOW_PRED_INSP]].to_numpy()
volume_top = max(df[VOLUME].max(), df[VOLUME_PRED].max())
flow_low, flow_high = np.nanmin(flow_all) - 1.0, np.nanmax(flow_all)
x_ticks = list(range(int(volume_top) + 1))
y_ticks = list(range(int(np.ceil(flow_low / 5)) * 5, int(flow_high // 5) * 5 + 1, 5))

# Style - theme-adaptive Imprint chrome on the warm-cream / warm-black surface
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(BRAND, BRAND, PREDICTED, PREDICTED, PEF_RED),
    value_colors=(INK, INK, INK, INK, PEF_RED),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    tooltip_font_size=36,
    stroke_width=5,
    opacity=1.0,
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
)

# Chart
chart = pygal.XY(
    width=3200,
    height=1800,
    title="spirometry-flow-volume · python · pygal · anyplot.ai",
    x_title=VOLUME,
    y_title="Flow (L/s)",
    style=custom_style,
    show_dots=False,
    print_labels=True,  # draws the PEF point's own label next to it    show_y_guides=True,
    show_x_guides=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=28,
    value_formatter=lambda y: f"{y:.1f} L/s",
    x_value_formatter=lambda x: f"{x:.1f} L",
    margin_top=70,
    margin_bottom=40,
    margin_left=70,
    margin_right=60,
    xrange=(-0.2, volume_top + 0.4),
    range=(flow_low, flow_high),
    x_labels=x_ticks,
    x_labels_major=x_ticks,
    y_labels=y_ticks,
    show_x_labels=True,
    show_y_labels=True,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    truncate_legend=-1,
    explicit_size=True,
)


# Each limb is drawn from its start to the largest volume, or back from it, so the loop closes
def points(x, y):
    return [(float(a), float(b)) for a, b in zip(x, y, strict=True) if np.isfinite(a) and np.isfinite(b)]


# Measured loop solid and thick; predicted loop thin and dashed
chart.add("Measured (Expiratory)", points(df[VOLUME], df[FLOW_EXP]), stroke_style={"width": 5})
chart.add("Measured (Inspiratory)", points(df[VOLUME][::-1], df[FLOW_INSP][::-1]), stroke_style={"width": 5})
chart.add(
    "Predicted Normal (Expiratory)",
    points(df[VOLUME_PRED], df[FLOW_PRED_EXP]),
    stroke_style={"width": 4, "dasharray": "20,12"},
)
chart.add(
    "Predicted Normal (Inspiratory)",
    points(df[VOLUME_PRED][::-1], df[FLOW_PRED_INSP][::-1]),
    stroke_style={"width": 4, "dasharray": "20,12"},
)
chart.add(
    "PEF",
    [{"value": (float(df[VOLUME][pef_idx]), float(pef)), "label": f"PEF = {pef:.1f} L/s"}],
    stroke=False,
    show_dots=True,
    dots_size=16,
)

# Clinical values callout box (upper right, where the loop leaves the canvas open)
box_x, box_y, box_w, box_h = 2500, 270, 600, 290
clinical_lines = [
    ("Clinical Values", INK, "bold", 42),
    (f"FEV₁: {fev1:.1f} L  ({fev1 / fvc * 100:.0f}% FVC)", INK_SOFT, "normal", 38),
    (f"FVC:  {fvc:.1f} L", INK_SOFT, "normal", 38),
    (f"PEF:  {pef:.1f} L/s", PEF_RED, "bold", 38),
]
callout = (
    f'<rect x="{box_x}" y="{box_y}" width="{box_w}" height="{box_h}" rx="14" fill="{ELEVATED_BG}" '
    f'stroke="{GRID}" stroke-width="2"/>'
    f'<rect x="{box_x}" y="{box_y}" width="{box_w}" height="9" rx="4" fill="{BRAND}"/>'
)
for i, (txt, color, weight, size) in enumerate(clinical_lines):
    callout += (
        f'<text x="{box_x + 32}" y="{box_y + 70 + i * 56}" font-size="{size}" font-weight="{weight}" '
        f'font-family="DejaVu Sans, Helvetica, Arial, sans-serif" fill="{color}">{txt}</text>'
    )

# Save - interactive HTML (SVG with tooltips) + PNG
svg = chart.render().decode("utf-8").replace("</svg>", callout + "</svg>")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800)
