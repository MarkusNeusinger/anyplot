"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette + semantic anchors
BRAND = "#009E73"  # brand green — measured loop (first series)
LOSS = "#AE3030"  # matte red — semantic anchor for flow deficit / shortfall
PREDICTED = INK_MUTED  # muted neutral — reference / predicted-normal overlay

# Constants
FEV1_TIME = 1.0  # seconds of forced expiration after which FEV1 is read off the expiratory limb

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory
FLOW = "Flow (L/s)"  # role: extra
CURVE = "Curve"  # role: extra
LIMB = "Limb"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
np.random.seed(42)
n_points = 150

# Measured loop: sharp rise to PEF then decline, symmetric U-shaped inspiration
fvc_measured, pef_measured = 4.8, 9.5
vol_exp = np.linspace(0, fvc_measured, n_points)
flow_exp_raw = np.minimum(vol_exp / 0.3, 1.0) * (1.0 - (vol_exp / fvc_measured) ** 0.85)
flow_exp = np.maximum(pef_measured * flow_exp_raw / flow_exp_raw.max(), 0)
flow_insp = -5.5 * np.sin(np.linspace(np.pi, 0, n_points))

# Predicted normal loop
fvc_predicted, pef_predicted = 5.2, 10.8
vol_pred = np.linspace(0, fvc_predicted, n_points)
flow_pred_raw = np.minimum(vol_pred / 0.28, 1.0) * (1.0 - (vol_pred / fvc_predicted) ** 0.85)
flow_pred_exp = np.maximum(pef_predicted * flow_pred_raw / flow_pred_raw.max(), 0)
flow_pred_insp = -6.2 * np.sin(np.linspace(np.pi, 0, n_points))

df = pd.DataFrame(
    {
        VOLUME: vol_exp,
        FLOW_EXP: flow_exp,
        FLOW_INSP: flow_insp,
        VOLUME_PRED: vol_pred,
        FLOW_PRED_EXP: flow_pred_exp,
        FLOW_PRED_INSP: flow_pred_insp,
    }
)

# Plot: reads only df and the constants above
volume = df[VOLUME].to_numpy()
flow_measured = df[FLOW_EXP].to_numpy()
volume_pred = df[VOLUME_PRED].to_numpy()
flow_predicted = df[FLOW_PRED_EXP].to_numpy()
fvc_measured = volume.max()

# Long table for seaborn: one row per point, hue/style by curve, one frame per limb
limbs = {
    "Expiratory": [(VOLUME, FLOW_EXP, "Measured"), (VOLUME_PRED, FLOW_PRED_EXP, "Predicted Normal")],
    "Inspiratory": [(VOLUME, FLOW_INSP, "Measured"), (VOLUME_PRED, FLOW_PRED_INSP, "Predicted Normal")],
}
long_df = pd.concat(
    [
        pd.DataFrame({VOLUME: df[x], FLOW: df[y], CURVE: curve, LIMB: limb})
        for limb, parts in limbs.items()
        for x, y, curve in parts
    ],
    ignore_index=True,
)

# seaborn theming — theme-adaptive chrome
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Canvas — hard rule: 8 × 4.5 in @ 400 dpi = 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Plot using sns.lineplot with hue AND style for idiomatic seaborn dash control.
# style drives the dash pattern natively without post-hoc artist iteration.
for limb_name in limbs:
    limb_df = long_df[long_df[LIMB] == limb_name]
    sns.lineplot(
        data=limb_df,
        x=VOLUME,
        y=FLOW,
        hue=CURVE,
        style=CURVE,
        palette={"Measured": BRAND, "Predicted Normal": PREDICTED},
        dashes={"Measured": "", "Predicted Normal": (5, 3)},
        linewidth=2.5,
        ax=ax,
        legend=(limb_name == "Expiratory"),
    )

# Shade flow deficit between measured and predicted expiratory limbs
vol_shade = np.linspace(0, min(volume.max(), volume_pred.max()), 200)
flow_meas_interp = np.interp(vol_shade, volume, flow_measured)
flow_pred_interp = np.interp(vol_shade, volume_pred, flow_predicted)
ax.fill_between(vol_shade, flow_meas_interp, flow_pred_interp, alpha=0.12, color=LOSS, label="Flow deficit", zorder=1)

# Mark PEF (peak expiratory flow) — the clinical highlight on the measured curve
pef_idx = np.argmax(flow_measured)
pef_actual = flow_measured[pef_idx]
pef_df = pd.DataFrame({VOLUME: [volume[pef_idx]], FLOW: [pef_actual]})
sns.scatterplot(
    data=pef_df, x=VOLUME, y=FLOW, color=LOSS, s=120, zorder=5, edgecolor=PAGE_BG, linewidth=1.2, legend=False, ax=ax
)
ax.annotate(
    f"PEF = {pef_actual:.1f} L/s",
    xy=(volume[pef_idx], pef_actual),
    xytext=(volume[pef_idx] + 0.7, pef_actual + 0.3),
    fontsize=9,
    fontweight="bold",
    color=LOSS,
    arrowprops={"arrowstyle": "->", "color": LOSS, "lw": 1.2},
    zorder=5,
)

# Mark FEV1 point on the measured expiratory curve
exp_limb = df[[VOLUME, FLOW_EXP]].dropna()
vol_steps = np.diff(exp_limb[VOLUME].to_numpy())
mean_flow = (exp_limb[FLOW_EXP].to_numpy()[1:] + exp_limb[FLOW_EXP].to_numpy()[:-1]) / 2
elapsed = np.concatenate([[0], np.cumsum(vol_steps / mean_flow)])  # seconds since the start of the blow
fev1_measured = np.interp(FEV1_TIME, elapsed, exp_limb[VOLUME].to_numpy())
fev1_flow = np.interp(fev1_measured, volume, flow_measured)
fev1_df = pd.DataFrame({VOLUME: [fev1_measured], FLOW: [fev1_flow]})
sns.scatterplot(
    data=fev1_df,
    x=VOLUME,
    y=FLOW,
    color=BRAND,
    marker="D",
    s=90,
    zorder=5,
    edgecolor=PAGE_BG,
    linewidth=1.0,
    legend=False,
    ax=ax,
)
ax.annotate(
    f"FEV₁ = {fev1_measured:.1f} L",
    xy=(fev1_measured, fev1_flow),
    xytext=(fev1_measured + 0.2, fev1_flow + 2.3),
    fontsize=9,
    fontweight="semibold",
    color=BRAND,
    arrowprops={"arrowstyle": "->", "color": BRAND, "lw": 1.0},
    zorder=5,
)

# Clinical values callout box
fev1_fvc_ratio = fev1_measured / fvc_measured * 100
textstr = (
    f"FVC      = {fvc_measured:.1f} L\n"
    f"FEV₁     = {fev1_measured:.1f} L\n"
    f"FEV₁/FVC = {fev1_fvc_ratio:.0f}%\n"
    f"PEF      = {pef_actual:.1f} L/s"
)
props = {"boxstyle": "round,pad=0.5", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.95, "linewidth": 0.8}
ax.text(
    0.975,
    0.04,
    textstr,
    transform=ax.transAxes,
    fontsize=8,
    color=INK,
    verticalalignment="bottom",
    horizontalalignment="right",
    multialignment="left",
    bbox=props,
    family="monospace",
    zorder=6,
)

# Zero-flow reference line separating expiratory and inspiratory limbs
ax.axhline(y=0, color=INK_SOFT, linewidth=0.7, linestyle="-", zorder=1)

# Labels and title
ax.set_xlabel(VOLUME, fontsize=10)
ax.set_ylabel(FLOW, fontsize=10)
ax.set_title(
    "spirometry-flow-volume · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6)
ax.xaxis.grid(False)
sns.despine(ax=ax)

# Single legend pass (measured, predicted, flow deficit) — no redundant override
handles, labels = ax.get_legend_handles_labels()
legend = ax.legend(handles=handles, labels=labels, fontsize=8, loc="upper right", framealpha=0.95)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
for text in legend.get_texts():
    text.set_color(INK)

fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
