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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#E3DFD4" if THEME == "light" else "#33322D"

# Imprint palette: measured = brand green, predicted = muted (reference overlay),
# PEF = matte red (semantic anchor for the highlighted clinical peak)
BRAND = "#009E73"  # Imprint position 1 — ALWAYS first series
PREDICTED = INK_MUTED  # theme-adaptive muted — the normal reference loop
PEF_RED = "#AE3030"  # Imprint position 5 — emphasis on the key clinical point

# Constants
EXP_PEAK_SHARE = 0.15  # the expiratory flow peaks this share of the way through the forced vital capacity

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory
FEV1 = "FEV1 (L)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
# One row per volume step: the expiratory flow and the inspiratory flow at that volume, measured and predicted
np.random.seed(42)
n = 150
fvc_meas, pef_meas, insp_meas = (
    4.8,
    9.5,
    6.0,
)  # measured vital capacity (L), peak flow (L/s), peak inspiratory flow (L/s)
fvc_pred, pef_pred, insp_pred = 5.2, 10.5, 6.5  # predicted normal values


def exp_flow(vol, fvc, pef):
    """Expiratory flow: sharp rise to PEF, then a roughly linear decline to zero at FVC."""
    pef_vol = EXP_PEAK_SHARE * fvc
    rise = vol <= pef_vol
    return np.where(
        rise,
        pef * np.divide(vol, pef_vol, where=rise, out=np.zeros_like(vol)) ** 0.6,
        pef * np.clip(1 - (vol - pef_vol) / (fvc - pef_vol), 0, None) ** 1.3,
    )


vol_meas = np.linspace(0, fvc_meas, n)
vol_pred = np.linspace(0, fvc_pred, n)
flow_meas_exp = np.clip(exp_flow(vol_meas, fvc_meas, pef_meas) + np.random.normal(0, 0.05, n), 0, None)
flow_meas_insp = -insp_meas * np.sin(np.pi * (1 - vol_meas / fvc_meas)) ** 0.8 + np.random.normal(0, 0.04, n)
flow_meas_exp[[0, -1]] = 0
flow_meas_insp[[0, -1]] = 0
df = pd.DataFrame(
    {
        VOLUME: vol_meas,
        FLOW_EXP: flow_meas_exp,
        FLOW_INSP: flow_meas_insp,
        VOLUME_PRED: vol_pred,
        FLOW_PRED_EXP: exp_flow(vol_pred, fvc_pred, pef_pred),
        FLOW_PRED_INSP: -insp_pred * np.sin(np.pi * (1 - vol_pred / fvc_pred)) ** 0.8,
        FEV1: 3.8,  # FEV1 of the measured test (L)
    }
)
df.loc[[0, n - 1], [FLOW_PRED_EXP, FLOW_PRED_INSP]] = 0

# Plot
fvc = df[VOLUME].max()
fev1 = df[FEV1].max()
peak = df.loc[df[FLOW_EXP].idxmax()]
pef = peak[FLOW_EXP]
x_max = max(df[VOLUME].max(), df[VOLUME_PRED].max())
y_top = max(df[FLOW_EXP].max(), df[FLOW_PRED_EXP].max())
y_low = min(df[FLOW_INSP].min(), df[FLOW_PRED_INSP].min())


def loop(volume, expiratory, inspiratory):
    """One closed loop: out along the expiratory limb, back along the inspiratory limb."""
    return list(
        zip(volume.tolist() + volume.tolist()[::-1], expiratory.tolist() + inspiratory.tolist()[::-1], strict=True)
    )


# Style - theme-adaptive Imprint chrome on the warm-cream / warm-black surface
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(BRAND, PREDICTED, PEF_RED),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=46,
    value_label_font_size=46,
    value_colors=(INK, INK, PEF_RED),
    tooltip_font_size=36,
    stroke_width=6,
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
    y_title=FLOW_EXP,
    style=custom_style,
    show_dots=False,
    print_labels=True,
    show_y_guides=True,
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
    xrange=(-0.05 * x_max, x_max * 1.08),
    range=(y_low - 0.1 * y_top, y_top * 1.3),
    truncate_legend=-1,
    explicit_size=True,
)

# Measured loop solid and thick; predicted loop dashed and thinner. The legend carries the clinical values.
chart.add(
    f"Measured: FVC {fvc:.1f} L, FEV₁ {fev1:.1f} L ({fev1 / fvc * 100:.0f}% FVC)",
    loop(df[VOLUME], df[FLOW_EXP], df[FLOW_INSP]),
    stroke_style={"width": 7},
)
chart.add(
    "Predicted normal",
    loop(df[VOLUME_PRED], df[FLOW_PRED_EXP], df[FLOW_PRED_INSP]),
    stroke_style={"width": 5, "dasharray": "22,14"},
)

# PEF marker on the highest measured point; its printed label hangs from a second, hidden anchor point above both loops
chart.add(
    f"PEF = {pef:.1f} L/s",
    [
        (float(peak[VOLUME]), float(pef)),
        {
            "value": (float(peak[VOLUME]) - 0.02 * x_max, y_top * 1.12),
            "label": f"PEF = {pef:.1f} L/s",
            "color": "transparent",
        },
    ],
    stroke=False,
    show_dots=True,
    dots_size=16,
)

# Save - interactive HTML (SVG with tooltips) + PNG
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
chart.render_to_png(f"plot-{THEME}.png")
