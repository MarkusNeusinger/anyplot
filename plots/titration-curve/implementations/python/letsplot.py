"""anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_hline,
    geom_label,
    geom_line,
    geom_point,
    geom_rect,
    geom_text,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_PH, COLOR_DERIV, COLOR_BASIC, COLOR_EQUIV = (IMPRINT_PALETTE[i] for i in (0, 1, 2, 4))

# Constants
NEUTRAL_PH = 7.0  # the pH of pure water at 25 °C; splits the acidic and basic regions
PH_SCALE = (0.0, 14.0)  # the full pH scale

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# Strong acid / strong base: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
volume_acid_ml, conc_acid, conc_base = 25.0, 0.1, 0.1
volume_ml = np.linspace(0, 50, 201)
excess = (conc_base * volume_ml - conc_acid * volume_acid_ml) / (volume_acid_ml + volume_ml)  # mol/L, signed
with np.errstate(divide="ignore", invalid="ignore"):
    ph_values = np.where(
        np.isclose(excess, 0, atol=1e-12),
        NEUTRAL_PH,
        np.where(excess < 0, -np.log10(np.abs(excess)), 14.0 + np.log10(np.abs(excess))),
    )
df = pd.DataFrame({VOLUME: volume_ml, PH: ph_values})

# Plot: reads only df and the constants above
SERIES = "Series"
PH_LABEL, DERIV_LABEL = "pH curve", "dpH/dV (scaled)"
LABEL, X, Y = "label", "x", "y"

# Derivative dpH/dV, scaled onto the pH axis (lets-plot has no secondary y axis)
slope = np.gradient(df[PH].to_numpy(), df[VOLUME].to_numpy())
top_slope = slope.max()
deriv_share = 0.85  # the derivative peak reaches this share of the pH scale
deriv_scale = deriv_share * PH_SCALE[1] / top_slope

# Equivalence point: where the pH curve is steepest
eq_row = int(np.argmax(slope))
eq_volume, eq_ph = df[VOLUME].iloc[eq_row], df[PH].iloc[eq_row]
v_min, v_max = df[VOLUME].min(), df[VOLUME].max()

curves = pd.concat(
    [
        pd.DataFrame({VOLUME: df[VOLUME], Y: df[PH], SERIES: PH_LABEL, "slope": slope}),
        pd.DataFrame({VOLUME: df[VOLUME], Y: slope * deriv_scale, SERIES: DERIV_LABEL, "slope": slope}),
    ]
)
ph_curve = curves[curves[SERIES] == PH_LABEL]
deriv_curve = curves[curves[SERIES] == DERIV_LABEL]

# Pre-equivalence stretch of slow, gradual pH change: shaded and labeled for what it is
# (a strong acid with a strong base has no buffer region)
gradual = df[(df[VOLUME] >= 0.1 * eq_volume) & (df[VOLUME] <= 0.8 * eq_volume)]

regions = pd.DataFrame(
    {
        "xmin": [v_min, v_min],
        "xmax": [v_max, v_max],
        "ymin": [PH_SCALE[0], NEUTRAL_PH],
        "ymax": [NEUTRAL_PH, PH_SCALE[1]],
        "fill": [COLOR_EQUIV, COLOR_BASIC],
    }
)
region_labels = pd.DataFrame(
    {
        X: [
            v_max - 0.12 * (v_max - v_min),
            v_max - 0.1 * (v_max - v_min),
            0.5 * (gradual[VOLUME].min() + gradual[VOLUME].max()),
        ],
        Y: [0.12 * PH_SCALE[1], 0.94 * PH_SCALE[1], 0.2 * PH_SCALE[1]],
        LABEL: ["Acidic", "Basic", "Gradual pH rise"],
    }
)
eq_point = pd.DataFrame(
    {VOLUME: [eq_volume], PH: [eq_ph], LABEL: [f"Equivalence point\n{eq_volume:.0f} mL, pH {eq_ph:.1f}"]}
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line=element_blank(),
    axis_title=element_text(color=INK, size=12, face="bold"),
    axis_text=element_text(color=INK_SOFT, size=10),
    plot_title=element_text(color=INK, size=16, hjust=0.5, face="bold"),
    plot_subtitle=element_text(color=INK_SOFT, size=12, hjust=0.5),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_position="bottom",
    plot_margin=[20, 20, 10, 20],
)

plot = (
    ggplot()
    # Acidic (pH 0–7) and basic (pH 7–14) regions as faint background tints
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
        data=regions,
        alpha=0.10,
        size=0,
        tooltips="none",
        show_legend=False,
    )
    + geom_hline(yintercept=NEUTRAL_PH, color=INK_MUTED, size=0.5, linetype="dotted")
    # Slow pre-equivalence stretch, semi-transparent so the curve stays visible
    + geom_area(aes(x=VOLUME, y=PH), data=gradual, fill=COLOR_BASIC, alpha=0.25, tooltips="none")
    + geom_text(aes(x=X, y=Y, label=LABEL), data=region_labels, size=9, color=INK_SOFT, fontface="bold", alpha=0.8)
    # Derivative (dashed, subordinate to the pH curve)
    + geom_line(
        aes(x=VOLUME, y=Y, color=SERIES),
        data=deriv_curve,
        size=1.2,
        linetype="dashed",
        tooltips=layer_tooltips().title(DERIV_LABEL).line("dpH/dV: @slope pH/mL"),
    )
    + geom_line(
        aes(x=VOLUME, y=Y, color=SERIES),
        data=ph_curve,
        size=2.0,
        tooltips=layer_tooltips().title(PH_LABEL).line(f"Volume: @{{{VOLUME}}} mL").line(f"pH: @{Y}"),
    )
    # Equivalence point: dashed vertical line, diamond and annotation
    + geom_vline(xintercept=eq_volume, color=COLOR_EQUIV, size=0.8, linetype="dashed", alpha=0.7)
    + geom_point(aes(x=VOLUME, y=PH), data=eq_point, color=COLOR_EQUIV, size=8, shape=18)
    + geom_label(
        aes(x=VOLUME, y=PH, label=LABEL),
        data=eq_point,
        size=8,
        color=INK,
        fill=ELEVATED_BG,
        label_padding=0.25,
        label_r=0.15,
        fontface="bold",
        nudge_x=0.2 * (v_max - v_min),
        nudge_y=-0.12 * PH_SCALE[1],
    )
    + scale_color_manual(values={PH_LABEL: COLOR_PH, DERIV_LABEL: COLOR_DERIV}, breaks=[PH_LABEL, DERIV_LABEL])
    + scale_y_continuous(name=PH, limits=list(PH_SCALE), breaks=list(range(int(PH_SCALE[0]), int(PH_SCALE[1]) + 1, 2)))
    + labs(
        x=VOLUME,
        title="titration-curve · python · letsplot · anyplot.ai",
        subtitle="Strong acid–strong base: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH",
    )
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
