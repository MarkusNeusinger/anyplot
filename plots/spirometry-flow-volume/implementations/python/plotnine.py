""" anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_path,
    geom_point,
    geom_ribbon,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_fill_manual,
    scale_linetype_manual,
    scale_size_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: measured loop is the brand green (first series); the predicted
# normal loop is the violet second-series anchor; the deficit ribbon uses the amber
# caution anchor; PEF focal point uses the matte-red semantic anchor.
BRAND = "#009E73"  # Imprint position 1 — measured loop
PREDICTED = "#C475FD"  # Imprint position 2 (violet) — predicted normal reference
DEFICIT = "#DDCC77"  # amber anchor — caution / deficit
PEF_RED = "#AE3030"  # Imprint position 5 (matte red) — PEF emphasis

# Constants
MEASURED = "Measured"
PREDICTED_NORMAL = "Predicted normal"
DEFICIT_LABEL = "Deficit vs predicted"

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
n = 150


def expiratory(volume, v_peak, fvc, pef):
    # Sharp rise to PEF at v_peak, then a straight decline to zero flow at FVC
    rise = pef * np.sin(0.5 * np.pi * np.clip(volume / v_peak, 0, 1))
    decline = pef * (fvc - volume) / (fvc - v_peak)
    return np.where(volume <= v_peak, rise, decline)


vol_m = np.unique(np.append(np.linspace(0, 4.8, n), 0.5))
vol_p = np.unique(np.append(np.linspace(0, 5.2, n), 0.6))
df = pd.DataFrame(
    {
        VOLUME: vol_m,
        FLOW_EXP: expiratory(vol_m, 0.5, 4.8, 9.5),
        FLOW_INSP: -6.0 * np.sin(np.pi * vol_m / 4.8),
        VOLUME_PRED: vol_p,
        FLOW_PRED_EXP: expiratory(vol_p, 0.6, 5.2, 10.5),
        FLOW_PRED_INSP: -6.8 * np.sin(np.pi * vol_p / 5.2),
    }
)

# Plot: reads only df and the constants above
flow_loop = "Flow (L/s)"
measured = pd.DataFrame(
    {
        VOLUME: np.concatenate([df[VOLUME], df[VOLUME][::-1]]),
        flow_loop: np.concatenate([df[FLOW_EXP], df[FLOW_INSP][::-1]]),
        "type": MEASURED,
    }
)
predicted = pd.DataFrame(
    {
        VOLUME: np.concatenate([df[VOLUME_PRED], df[VOLUME_PRED][::-1]]),
        flow_loop: np.concatenate([df[FLOW_PRED_EXP], df[FLOW_PRED_INSP][::-1]]),
        "type": PREDICTED_NORMAL,
    }
)
loops = pd.concat([predicted, measured], ignore_index=True)

# Deficit between the measured and the predicted expiratory limb
df_ribbon = pd.DataFrame(
    {
        VOLUME: df[VOLUME],
        "flow_measured": df[FLOW_EXP],
        "flow_predicted": np.interp(df[VOLUME], df[VOLUME_PRED], df[FLOW_PRED_EXP]),
        "fill_label": DEFICIT_LABEL,
    }
)

# PEF is the highest point of the measured expiratory limb
peak = df[FLOW_EXP].idxmax()
pef, fvc = df[FLOW_EXP].max(), df[VOLUME].max()

# FEV1: volume after one second of the measured limb; each volume step takes its size divided by its mean flow
limb = df[[VOLUME, FLOW_EXP]].dropna()
step_volume = np.diff(limb[VOLUME].to_numpy())
step_flow = (limb[FLOW_EXP].to_numpy()[1:] + limb[FLOW_EXP].to_numpy()[:-1]) / 2
elapsed = np.cumsum(step_volume / step_flow)
fev1 = np.interp(1.0, elapsed, limb[VOLUME].to_numpy()[1:])

df_pef = pd.DataFrame({VOLUME: [df[VOLUME][peak]], flow_loop: [pef], "label": [f"PEF = {pef:.1f} L/s"]})
clinical_text = f"FVC = {fvc:.1f} L\nFEV₁ = {fev1:.1f} L\nPEF = {pef:.1f} L/s\nFEV₁/FVC = {fev1 / fvc:.0%}"

# Axis ranges from the data, with room for the legend above and the callout below
x_max = max(df[VOLUME].max(), df[VOLUME_PRED].max())
y_min = min(df[FLOW_INSP].min(), df[FLOW_PRED_INSP].min())
y_max = max(df[FLOW_EXP].max(), df[FLOW_PRED_EXP].max())
y_pad = 0.07 * (y_max - y_min)
label_lift = (y_max - pef) + 0.025 * (y_max - y_min)  # lifts the PEF label above the predicted peak

plot = (
    ggplot(loops, aes(x=VOLUME, y=flow_loop, color="type", linetype="type", size="type", alpha="type"))
    + geom_ribbon(
        data=df_ribbon,
        mapping=aes(x=VOLUME, ymin="flow_measured", ymax="flow_predicted", fill="fill_label"),
        inherit_aes=False,
        alpha=0.30,
        color="none",
    )
    + geom_hline(yintercept=0, color=INK, size=0.5, alpha=0.55)
    + geom_path(show_legend=True)
    + geom_point(data=df_pef, mapping=aes(x=VOLUME, y=flow_loop), color=PEF_RED, size=5, alpha=0.95, inherit_aes=False)
    + geom_text(
        data=df_pef,
        mapping=aes(x=VOLUME, y=flow_loop, label="label"),
        color=PEF_RED,
        size=8.5,
        ha="center",
        va="bottom",
        nudge_y=label_lift,
        fontweight="bold",
        inherit_aes=False,
    )
    + annotate(
        "label",
        x=0.88 * x_max,
        y=0.75 * df[FLOW_INSP].min(),
        label=clinical_text,
        size=8,
        color=INK,
        fill=ELEVATED_BG,
        ha="left",
        va="top",
        label_size=0.3,
        label_padding=0.4,
    )
    + scale_color_manual(name="Curve", values={MEASURED: BRAND, PREDICTED_NORMAL: PREDICTED})
    + scale_linetype_manual(name="Curve", values={MEASURED: "solid", PREDICTED_NORMAL: "dashed"})
    + scale_size_manual(name="Curve", values={MEASURED: 1.4, PREDICTED_NORMAL: 0.9})
    + scale_alpha_manual(name="Curve", values={MEASURED: 0.95, PREDICTED_NORMAL: 0.7})
    + scale_fill_manual(name=" ", values={DEFICIT_LABEL: DEFICIT})
    + guides(
        color=guide_legend(order=1),
        linetype=guide_legend(order=1),
        size=guide_legend(order=1),
        alpha=guide_legend(order=1),
        fill=guide_legend(order=2, override_aes={"alpha": 0.5}),
    )
    + scale_x_continuous(minor_breaks=[])
    + scale_y_continuous(minor_breaks=[])
    + coord_cartesian(xlim=(-0.058 * x_max, 1.154 * x_max), ylim=(y_min - y_pad, y_max + 2.4 * y_pad))
    + labs(title="spirometry-flow-volume · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=13, weight="bold", color=INK),
        axis_title=element_text(size=11, color=INK),
        axis_text=element_text(size=9, color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        legend_title=element_text(size=10, weight="bold", color=INK),
        legend_text=element_text(size=9, color=INK_SOFT),
        legend_position=(0.86, 0.9),
        legend_box="vertical",
        legend_background=element_rect(fill=ELEVATED_BG + "CC", color=INK_SOFT, size=0.4),
        legend_key=element_rect(fill="none", color="none"),
        legend_key_width=26,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
