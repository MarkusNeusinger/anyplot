"""anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#D9D4C7" if THEME == "light" else "#33322D"

# Imprint palette — data colors stay constant across themes
BRAND = "#009E73"  # measured patient loop — ALWAYS first series
PRED = INK_MUTED  # predicted normal reference (theme-adaptive muted)
PEF_COLOR = "#BD8233"  # ochre accent for Peak Expiratory Flow
FEV1_COLOR = "#C475FD"  # lavender accent for FEV1 marker

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory
FEV1 = "FEV1 (L)"  # role: extra
FLOW = "Flow (L/s)"  # role: extra
CURVE = "Curve"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
# Simulated spirometry flow-volume loop (mild obstructive pattern), one row per volume step
n_points = 160
fvc, pef, pif, fev1 = 4.2, 8.5, -6.0, 3.1  # measured FVC (L), PEF, peak inspiratory flow (L/s), FEV1 (L)
fvc_pred, pef_pred, pif_pred = 4.8, 10.2, -7.0  # predicted normal reference loop
peak_idx = int(0.08 * n_points)


def expiratory_flow(volume, fvc_limit, pef_limit, exponent):
    """Sharp rise to PEF over the first volume steps, then a roughly linear decline."""
    rise = np.linspace(0, pef_limit, peak_idx + 1)
    remaining = volume[peak_idx:]
    decline = pef_limit * (1 - ((remaining - remaining[0]) / (fvc_limit - remaining[0])) ** exponent)
    return np.concatenate([rise, decline[1:]])


volume = np.linspace(0, fvc, n_points)
volume_pred = np.linspace(0, fvc_pred, n_points)
df = pd.DataFrame(
    {
        VOLUME: volume,
        FLOW_EXP: expiratory_flow(volume, fvc, pef, 0.85),
        # symmetric U-shaped inspiratory limb below the zero-flow line
        FLOW_INSP: pif * np.sin(np.pi * volume / fvc),
        VOLUME_PRED: volume_pred,
        FLOW_PRED_EXP: expiratory_flow(volume_pred, fvc_pred, pef_pred, 0.95),
        FLOW_PRED_INSP: pif_pred * np.sin(np.pi * volume_pred / fvc_pred),
        FEV1: fev1,
    }
)

# Plot: reads only df and the constants above
# Long frames, one per drawn limb, with hover labels for the tooltips
limbs = [
    ("Predicted normal", "Expiratory limb", VOLUME_PRED, FLOW_PRED_EXP, 1.1, True),
    ("Predicted normal", "Inspiratory limb", VOLUME_PRED, FLOW_PRED_INSP, 1.1, False),
    ("Measured", "Expiratory limb", VOLUME, FLOW_EXP, 2.0, True),
    ("Measured", "Inspiratory limb", VOLUME, FLOW_INSP, 2.0, False),
]
limb_frames = [
    pd.DataFrame(
        {
            VOLUME: df[x_col],
            FLOW: df[y_col],
            CURVE: curve,
            "Volume": [f"{v:.2f} L" for v in df[x_col]],
            "Flow": [f"{v:.1f} L/s" for v in df[y_col]],
        }
    )
    for curve, _, x_col, y_col, _, _ in limbs
]

# Clinical markers and summary, all read off df
fvc = df[VOLUME].max()
pef = df[FLOW_EXP].max()
pef_volume = df.loc[df[FLOW_EXP].idxmax(), VOLUME]
fev1 = df[FEV1].iloc[0]
fev1_flow = np.interp(fev1, df[VOLUME], df[FLOW_EXP])
ratio = fev1 / fvc
clinical_text = f"FEV₁ {fev1:.1f} L   ·   FVC {fvc:.1f} L   ·   PEF {pef:.1f} L/s   ·   FEV₁/FVC {ratio:.0%}"

x_max = max(df[VOLUME].max(), df[VOLUME_PRED].max())
y_top = np.nanmax(df[[FLOW_EXP, FLOW_PRED_EXP]].to_numpy())
y_bottom = np.nanmin(df[[FLOW_INSP, FLOW_PRED_INSP]].to_numpy())
x_lim = [-0.03 * x_max, 1.125 * x_max]
y_lim = [1.14 * y_bottom, 1.08 * y_top]
y_breaks = list(range(int(np.floor(y_lim[0] / 2)) * 2, int(np.ceil(y_lim[1])) + 1, 2))

title = "spirometry-flow-volume · python · letsplot · anyplot.ai"

plot = ggplot()
# Filled loop interiors (inspiratory limb is the lower bound at each volume)
plot += geom_ribbon(aes(x=VOLUME_PRED, ymin=FLOW_PRED_INSP, ymax=FLOW_PRED_EXP), data=df, fill=PRED, alpha=0.12, size=0)
plot += geom_ribbon(aes(x=VOLUME, ymin=FLOW_INSP, ymax=FLOW_EXP), data=df, fill=BRAND, alpha=0.14, size=0)
# Zero-flow reference line dividing expiratory (upper) from inspiratory (lower)
plot += geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
# Both limbs of each loop: predicted normal dashed, measured solid and heavier
for (_, limb, _, _, width, in_legend), frame in zip(limbs, limb_frames, strict=True):
    plot += geom_line(
        aes(x=VOLUME, y=FLOW, color=CURVE, linetype=CURVE),
        data=frame,
        size=width,
        show_legend=in_legend,
        tooltips=layer_tooltips().title(limb).line("Volume|@Volume").line("Flow|@Flow"),
    )

# FEV1 and PEF markers with their labels
fev1_point = pd.DataFrame({VOLUME: [fev1], FLOW: [fev1_flow]})
plot += geom_point(aes(x=VOLUME, y=FLOW), data=fev1_point, color=FEV1_COLOR, size=6, shape=18)
plot += geom_label(
    aes(x=VOLUME, y=FLOW, label=LABEL),
    data=pd.DataFrame({VOLUME: [fev1 - 0.1], FLOW: [fev1_flow - 1.2], LABEL: [f"FEV₁ at {fev1:.1f} L"]}),
    size=4.5,
    color=FEV1_COLOR,
    fill=ELEVATED_BG,
    label_padding=0.25,
    hjust=1,
)
plot += geom_point(
    aes(x=VOLUME, y=FLOW),
    data=pd.DataFrame({VOLUME: [pef_volume], FLOW: [pef]}),
    color=PEF_COLOR,
    size=7,
    shape=16,
    tooltips=layer_tooltips()
    .title("Peak Expiratory Flow")
    .line(f"PEF|{pef:.1f} L/s")
    .line(f"Volume|{pef_volume:.2f} L"),
)
plot += geom_label(
    aes(x=VOLUME, y=FLOW, label=LABEL),
    data=pd.DataFrame({VOLUME: [pef_volume + 0.2], FLOW: [pef - 4.0], LABEL: [f"PEF {pef:.1f} L/s"]}),
    size=4.5,
    color=PEF_COLOR,
    fill=ELEVATED_BG,
    label_padding=0.25,
    hjust=0,
)
# Clinical summary box
plot += geom_label(
    aes(x=VOLUME, y=FLOW, label=LABEL),
    data=pd.DataFrame({VOLUME: [0.55 * x_max], FLOW: [y_top], LABEL: [clinical_text]}),
    size=4.5,
    color=INK,
    fill=ELEVATED_BG,
    label_padding=0.4,
    hjust=0.5,
)

plot = (
    plot
    # Combined color + linetype legend (shared empty name merges them)
    + scale_color_manual(values={"Measured": BRAND, "Predicted normal": PRED}, name="")
    + scale_linetype_manual(values={"Measured": "solid", "Predicted normal": "dashed"}, name="")
    + guides(color=guide_legend(override_aes={"size": 1.6}))
    + labs(x=VOLUME, y=FLOW, title=title)
    + coord_cartesian(xlim=x_lim, ylim=y_lim)
    + scale_y_continuous(breaks=y_breaks)
    # Sizing & theme-adaptive chrome
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        panel_grid_major_y=element_line(color=GRID, size=0.4),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        legend_position=[0.86, 0.93],
        legend_justification=[0.5, 1.0],
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[24, 24, 16, 16],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
