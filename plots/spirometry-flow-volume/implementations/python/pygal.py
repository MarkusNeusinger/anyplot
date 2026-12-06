""" anyplot.ai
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

# Imprint palette: measured = brand green (first series), PEF = matte red (the one
# highlighted clinical point); the predicted reference loop takes the muted anchor
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MEASURED = IMPRINT_PALETTE[0]
PEF_RED = IMPRINT_PALETTE[4]
PREDICTED = INK_MUTED

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
# A healthy adult's measured loop and the predicted normal loop, both sampled at
# 150 volumes from 0 to their FVC: sharp rise to PEF, roughly linear decline, and a
# U-shaped inspiratory limb below zero flow
np.random.seed(42)
n_points = 150


def limb_flows(fvc, pef, peak_insp, noise):
    volume = np.linspace(0, fvc, n_points)
    pef_volume = 0.15 * fvc
    share = np.clip(volume / pef_volume, 0, 1) ** 0.6
    decline = np.clip(1 - (volume - pef_volume) / (fvc - pef_volume), 0, None) ** 1.3
    expiratory = np.where(volume <= pef_volume, pef * share, pef * decline)
    expiratory = np.clip(expiratory + np.random.normal(0, noise, n_points), 0, None)
    inspiratory = -peak_insp * np.sin(np.pi * volume / fvc) ** 0.8 + np.random.normal(0, noise, n_points)
    expiratory[[0, -1]] = 0
    inspiratory[[0, -1]] = 0
    return volume, expiratory, inspiratory


volume, flow_exp, flow_insp = limb_flows(fvc=4.8, pef=9.5, peak_insp=6.0, noise=0.05)
volume_pred, flow_pred_exp, flow_pred_insp = limb_flows(fvc=5.2, pef=10.5, peak_insp=6.5, noise=0.0)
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
measured = df.sort_values(VOLUME)
predicted = df.sort_values(VOLUME_PRED)


def point(x, y):
    return None if pd.isna(x) or pd.isna(y) else (float(x), float(y))


# Each loop is one closed path: the expiratory limb out to FVC, the inspiratory limb
# back, and the first point again
measured_loop = [point(v, f) for v, f in zip(measured[VOLUME], measured[FLOW_EXP], strict=True)]
measured_loop += [point(v, f) for v, f in zip(measured[VOLUME][::-1], measured[FLOW_INSP][::-1], strict=True)]
measured_loop.append(measured_loop[0])
predicted_loop = [point(v, f) for v, f in zip(predicted[VOLUME_PRED], predicted[FLOW_PRED_EXP], strict=True)]
predicted_loop += [
    point(v, f) for v, f in zip(predicted[VOLUME_PRED][::-1], predicted[FLOW_PRED_INSP][::-1], strict=True)
]
predicted_loop.append(predicted_loop[0])

# Clinical values from the measured loop: PEF is the expiratory peak, FVC the loop's
# width, FEV1 the volume exhaled in the first second (time = integral of dV / flow)
expiration = df[[VOLUME, FLOW_EXP]].dropna().sort_values(VOLUME)
exp_volume = expiration[VOLUME].to_numpy()
exp_flow = expiration[FLOW_EXP].to_numpy()
peak = df[FLOW_EXP].idxmax()
pef = df.loc[peak, FLOW_EXP]
fvc = exp_volume[-1] - exp_volume[0]
with np.errstate(divide="ignore"):
    seconds = np.concatenate([[0.0], np.cumsum(np.diff(exp_volume) / ((exp_flow[1:] + exp_flow[:-1]) / 2))])
fev1 = np.interp(1.0, seconds, exp_volume) - exp_volume[0]

# Axis limits hug both loops with a little room
volumes = df[[VOLUME, VOLUME_PRED]].to_numpy()
flows = df[[FLOW_EXP, FLOW_INSP, FLOW_PRED_EXP, FLOW_PRED_INSP]].to_numpy()
x_lo, x_hi = np.nanmin(volumes), np.nanmax(volumes)
y_lo, y_hi = np.nanmin(flows), np.nanmax(flows)
x_pad, y_pad = 0.03 * (x_hi - x_lo), 0.06 * (y_hi - y_lo)

# Style - theme-adaptive Imprint chrome on the warm-cream / warm-black surface
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(MEASURED, PREDICTED, PEF_RED),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=7,
    stroke_width_hover=9,
    opacity=1.0,
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title="spirometry-flow-volume · python · pygal · anyplot.ai",
    x_title=VOLUME,
    y_title="Flow (L/s)",
    style=custom_style,
    # pygal puts the line width on every path at the same specificity, so the thinner
    # predicted loop needs !important
    css=["file://style.css", "file://graph.css", "inline:.serie-1 .line { stroke-width: 4.5 !important; }"],
    show_dots=False,
    show_y_guides=True,
    show_x_guides=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=28,
    value_formatter=lambda y: f"{y:g}",
    x_value_formatter=lambda x: f"{x:g}",
    formatter=lambda xy: f"{xy[0]:.2f} L, {xy[1]:.2f} L/s",
    margin_top=50,
    margin_bottom=40,
    margin_left=60,
    margin_right=60,
    xrange=(x_lo - x_pad, x_hi + x_pad),
    range=(y_lo - y_pad, y_hi + y_pad),
    truncate_legend=-1,
    explicit_size=True,
)
chart.add("Measured", measured_loop)
chart.add("Predicted normal", predicted_loop, stroke_style={"dasharray": "22, 14"})
chart.add(f"PEF {pef:.2f} L/s", [point(df.loc[peak, VOLUME], pef)], stroke=False, show_dots=True, dots_size=16)
svg = chart.render(is_unicode=True)

# Clinical values card in the upper right, which a flow-volume loop leaves open: the
# expiratory limb peaks early and has fallen close to zero flow by the largest volumes
card_x, card_y, card_w, card_h = 2510, 150, 630, 290
card_lines = [
    ("Clinical values", INK, "bold", 44),
    (f"FEV₁  {fev1:.2f} L  ({fev1 / fvc:.0%} of FVC)", INK_SOFT, "normal", 40),
    (f"FVC  {fvc:.2f} L", INK_SOFT, "normal", 40),
    (f"PEF  {pef:.2f} L/s", PEF_RED, "bold", 40),
]
card = [
    f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="{card_h}" rx="14" fill="{ELEVATED_BG}"'
    f' stroke="{GRID}" stroke-width="2"/>',
    f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="9" rx="4" fill="{MEASURED}"/>',
]
for i, (text, color, weight, size) in enumerate(card_lines):
    card.append(
        f'<text x="{card_x + 34}" y="{card_y + 78 + i * 64}" font-size="{size}" font-weight="{weight}"'
        f' fill="{color}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif">{text}</text>'
    )
svg = svg.replace("</svg>", "".join(card) + "</svg>")

# Save - interactive HTML (SVG with tooltips) + PNG
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800)
