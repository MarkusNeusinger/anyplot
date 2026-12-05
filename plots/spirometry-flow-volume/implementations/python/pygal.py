"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: measured loop = brand green (position 1), predicted loop = theme muted,
# clinical markers = positions 3, 2 and 5 (FEV1 blue, FVC purple, PEF matte red)
BRAND = "#009E73"
PREDICTED = INK_MUTED
FEV1_BLUE = "#4467A3"
FVC_PURPLE = "#C475FD"
PEF_RED = "#AE3030"


# Constants
FEV1_SHARE = 0.79  # FEV1 as a share of FVC: a typical healthy adult sits near 0.8

# Column constants
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: spirometry flow-volume loop for a healthy adult male; replace with your own table
np.random.seed(42)


def loop(fvc, pef, trough, n, noise):
    """Expiratory limb (sharp rise to PEF at 15 % of FVC, then a roughly linear decline) and the
    symmetric U-shaped inspiratory limb below zero flow, on one volume grid."""
    volume = np.linspace(0, fvc, n)
    pef_volume = 0.15 * fvc
    rise = volume <= pef_volume
    expiratory = np.where(
        rise,
        pef * np.divide(volume, pef_volume, where=rise, out=np.zeros_like(volume)) ** 0.6,
        pef * np.clip(1 - (volume - pef_volume) / (fvc - pef_volume), 0, None) ** 1.3,
    )
    expiratory = np.clip(expiratory + np.random.normal(0, noise, n), 0, None)
    inspiratory = -trough * np.sin(np.pi * (fvc - volume) / fvc) ** 0.8 + np.random.normal(0, noise, n)
    expiratory[[0, -1]] = 0
    inspiratory[[0, -1]] = 0
    return volume, expiratory, inspiratory


volume, flow_exp, flow_insp = loop(4.8, 9.5, 6.0, 150, 0.05)
volume_pred, flow_pred_exp, flow_pred_insp = loop(5.2, 10.5, 6.5, 150, 0)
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

# Plot
fvc = df[VOLUME].max()
fev1 = FEV1_SHARE * fvc
peak = df.loc[df[FLOW_EXP].idxmax()]
fev1_flow = np.interp(fev1, df[VOLUME], df[FLOW_EXP])


def ticks(low, high):
    """Round tick positions, about five across the span, through zero."""
    raw = (high - low) / 4
    magnitude = 10 ** np.floor(np.log10(raw))
    step = magnitude * max(1, round(raw / magnitude))
    return [float(t) for t in np.arange(np.floor(low / step) * step, high + step / 2, step)]


x_ticks = [t for t in ticks(0, df[VOLUME_PRED].max()) if t <= df[VOLUME_PRED].max()]
y_low = 1.2 * df[[FLOW_INSP, FLOW_PRED_INSP]].min().min()
y_high = 1.1 * df[FLOW_PRED_EXP].max()
y_ticks = [t for t in ticks(y_low, y_high) if y_low <= t <= y_high]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(BRAND, BRAND, PREDICTED, PREDICTED, FEV1_BLUE, FVC_PURPLE, PEF_RED),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=7,
    opacity=1.0,
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title="spirometry-flow-volume · python · pygal · anyplot.ai",
    x_title=VOLUME,
    y_title="Flow (L/s)",
    style=custom_style,
    show_dots=False,
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_box_size=28,
    value_formatter=lambda y: f"{y:.1f} L/s",
    x_value_formatter=lambda x: f"{x:.1f} L",
    margin_top=70,
    margin_bottom=40,
    margin_left=70,
    margin_right=60,
    xrange=(-0.05 * df[VOLUME_PRED].max(), 1.25 * df[VOLUME_PRED].max()),
    range=(y_low, y_high),
    x_labels=x_ticks,
    x_labels_major=x_ticks,
    y_labels=y_ticks,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    truncate_legend=-1,
    explicit_size=True,
)

# Measured loop solid, predicted loop dashed
dashed = {"dasharray": "24,14"}
for name, x, y, style in (
    ("Measured (Expiratory)", VOLUME, FLOW_EXP, {}),
    ("Measured (Inspiratory)", VOLUME, FLOW_INSP, {}),
    ("Predicted Normal (Expiratory)", VOLUME_PRED, FLOW_PRED_EXP, dashed),
    ("Predicted Normal (Inspiratory)", VOLUME_PRED, FLOW_PRED_INSP, dashed),
):
    chart.add(name, list(zip(df[x].astype(float), df[y].astype(float), strict=True)), stroke_style=style)

# Clinical values as marked points whose legend entries carry the numbers
chart.add(
    f"FEV₁ = {fev1:.1f} L ({FEV1_SHARE * 100:.0f}% FVC)",
    [(float(fev1), float(fev1_flow))],
    stroke=False,
    show_dots=True,
    dots_size=16,
)
chart.add(f"FVC = {fvc:.1f} L", [(float(fvc), 0.0)], stroke=False, show_dots=True, dots_size=16)
chart.add(
    f"PEF = {peak[FLOW_EXP]:.1f} L/s",
    [(float(peak[VOLUME]), float(peak[FLOW_EXP]))],
    stroke=False,
    show_dots=True,
    dots_size=16,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
