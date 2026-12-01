"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
BRAND = "#009E73"  # measured loop — always first series
MATTE_RED = "#AE3030"  # semantic anchor: obstruction / loss

# Constants
# FEV1 is a timed measurement (volume exhaled in the first second); the loop has no time axis, so it is a given number
FEV1 = 2.8  # measured (L)
FEV1_PRED = 4.0  # predicted normal (L)
ARROW_STEP = 4  # samples spanned by each direction arrow

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
# Simulated flow-volume loop, mild obstruction pattern: 200 samples per limb, measured and predicted normal
N = 200


def expiratory_limb(capacity, peak, decline):
    """Sharp rise to PEF then a decline (ascending volume): ~1 is linear, above 1 scooped toward the volume axis."""
    vol = np.linspace(0, capacity, N)
    t = vol / capacity
    raw = (1 - np.exp(-30 * t)) * (1 - t) ** decline
    return vol, raw / raw.max() * peak


def inspiratory_limb(capacity, peak):
    """Symmetric U-shaped curve below zero flow (ascending volume)."""
    vol = np.linspace(0, capacity, N)
    t = vol / capacity
    return vol, -peak * np.sin(np.pi * t) ** 0.8


vol_m, flow_exp_m = expiratory_limb(4.2, 8.5, 1.7)
_, flow_insp_m = inspiratory_limb(4.2, 5.5)
vol_p, flow_exp_p = expiratory_limb(4.8, 10.2, 1.0)
_, flow_insp_p = inspiratory_limb(4.8, 6.5)
df = pd.DataFrame(
    {
        VOLUME: vol_m,
        FLOW_EXP: flow_exp_m,
        FLOW_INSP: flow_insp_m,
        VOLUME_PRED: vol_p,
        FLOW_PRED_EXP: flow_exp_p,
        FLOW_PRED_INSP: flow_insp_p,
    }
)

# Plot: reads only df and the constants above
n = len(df)
fvc, fvc_pred = df[VOLUME].max(), df[VOLUME_PRED].max()
pef, pef_pred = df[FLOW_EXP].max(), df[FLOW_PRED_EXP].max()
insp_peak = -df[FLOW_INSP].min()

# Closed loops: expiration (0→FVC) then inspiration back (FVC→0)
vol_loop_m = np.concatenate([df[VOLUME], df[VOLUME][::-1]])
flow_loop_m = np.concatenate([df[FLOW_EXP], df[FLOW_INSP][::-1]])
vol_loop_p = np.concatenate([df[VOLUME_PRED], df[VOLUME_PRED][::-1]])
flow_loop_p = np.concatenate([df[FLOW_PRED_EXP], df[FLOW_PRED_INSP][::-1]])

# Peak Expiratory Flow point on the measured curve
pef_idx = int(df[FLOW_EXP].to_numpy().argmax())
pef_volume, pef_flow = df[VOLUME][pef_idx], df[FLOW_EXP][pef_idx]

# Common grid for obstruction-gap fills — single interpolation per limb
grid = np.linspace(0, fvc_pred, n)
exp_m_g = np.interp(grid, df[VOLUME], df[FLOW_EXP], right=0.0)
exp_p_g = np.interp(grid, df[VOLUME_PRED], df[FLOW_PRED_EXP])
insp_m_g = np.interp(grid, df[VOLUME], df[FLOW_INSP], right=0.0)
insp_p_g = np.interp(grid, df[VOLUME_PRED], df[FLOW_PRED_INSP])

# Landscape 3200×1800
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Obstruction gap between predicted and measured limbs
ax.fill_between(grid, exp_m_g, exp_p_g, color=MATTE_RED, alpha=0.13, zorder=1, label="Obstruction gap")
ax.fill_between(grid, insp_m_g, insp_p_g, color=MATTE_RED, alpha=0.09, zorder=1)

# Zero-flow reference line
ax.axhline(y=0, color=INK_SOFT, linewidth=0.8, alpha=0.5, zorder=1)

# Predicted normal loop (dashed muted reference)
ax.plot(vol_loop_p, flow_loop_p, color=INK_MUTED, linewidth=1.6, linestyle="--", zorder=2, label="Predicted Normal")

# Measured loop (solid brand green)
ax.plot(vol_loop_m, flow_loop_m, color=BRAND, linewidth=2.5, solid_capstyle="round", zorder=3, label="Measured")

# Directional arrows along the measured loop
for vol, flow, idx in (
    (df[VOLUME], df[FLOW_EXP], n // 5),
    (df[VOLUME], df[FLOW_EXP], int(n * 0.65)),
    (df[VOLUME][::-1].reset_index(drop=True), df[FLOW_INSP][::-1].reset_index(drop=True), n // 2),
):
    ax.add_patch(
        FancyArrowPatch(
            (vol[idx], flow[idx]),
            (vol[idx + ARROW_STEP], flow[idx + ARROW_STEP]),
            arrowstyle="-|>",
            mutation_scale=11,
            color=BRAND,
            linewidth=2.0,
            zorder=4,
        )
    )

# Mark PEF
ax.scatter(pef_volume, pef_flow, s=90, color=BRAND, edgecolors=PAGE_BG, linewidth=1.2, zorder=5)
ax.annotate(
    f"PEF = {pef_flow:.1f} L/s",
    xy=(pef_volume, pef_flow),
    xytext=(pef_volume + 0.5, pef_flow - 5.5),
    fontsize=8,
    fontweight="bold",
    color=INK,
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.2, "connectionstyle": "arc3,rad=0.2"},
)

# Breathing-direction labels
ax.text(fvc / 2, pef * 0.12, "EXPIRATION →", fontsize=8, color=INK_MUTED, fontweight="bold", ha="center")
ax.text(fvc / 2, -insp_peak * 0.72, "← INSPIRATION", fontsize=8, color=INK_MUTED, fontweight="bold", ha="center")

# Clinical values text box
textstr = (
    f"FVC      = {fvc:.1f} L   (pred {fvc_pred:.1f})\n"
    f"FEV₁     = {FEV1:.1f} L   (pred {FEV1_PRED:.1f})\n"
    f"FEV₁/FVC = {FEV1 / fvc:.0%}\n"
    f"PEF      = {pef_flow:.1f} L/s (pred {pef_pred:.1f})"
)
ax.text(
    0.975,
    0.96,
    textstr,
    transform=ax.transAxes,
    fontsize=8,
    color=INK,
    va="top",
    ha="right",
    family="monospace",
    multialignment="left",
    bbox={
        "boxstyle": "round,pad=0.5",
        "facecolor": ELEVATED_BG,
        "edgecolor": INK_SOFT,
        "alpha": 0.95,
        "linewidth": 0.8,
    },
)

# Axes & chrome
ax.set_xlabel(VOLUME, fontsize=10, color=INK)
ax.set_ylabel("Flow (L/s)", fontsize=10, color=INK)
ax.set_title("spirometry-flow-volume · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, color=INK, linewidth=0.8)

leg = ax.legend(fontsize=8, loc="lower left", framealpha=0.95)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.07, right=0.97, top=0.91, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
