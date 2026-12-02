""" anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-02
"""

import os
import sys


# Prevent this file from shadowing the installed plotnine package
sys.path = [p for p in sys.path if p not in ("", ".") and not p.endswith("/python")]

import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_area,
    geom_blank,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: pH curve takes position 1, the derivative position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
EQUIVALENCE_RED = "#AE3030"  # Imprint position 5, semantic emphasis for the equivalence point

# Constants
PH_MAX = 14  # the pH scale runs from 0 to 14
TRANSITION_HALF_WIDTH = 3  # mL either side of the equivalence point that the ribbon covers
TRANSITION_BAND = 1.2  # pH units the ribbon extends above and below the curve

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH, sampled densely around the equivalence point
volume_hcl = 25.0
conc_hcl = 0.1
conc_naoh = 0.1
moles_hcl = volume_hcl * conc_hcl / 1000

volume_ml = np.concatenate(
    [np.linspace(0, 24, 80, endpoint=False), np.linspace(24, 26, 40, endpoint=False), np.linspace(26, 50, 80)]
)
volume_ml = np.unique(np.append(volume_ml, volume_hcl))

moles_naoh = conc_naoh * volume_ml / 1000
total_volume_L = (volume_hcl + volume_ml) / 1000
excess_h = np.clip(moles_hcl - moles_naoh, 1e-14, None) / total_volume_L
excess_oh = np.clip(moles_naoh - moles_hcl, 1e-14, None) / total_volume_L
ph_acid = -np.log10(excess_h)
ph_base = 14.0 + np.log10(excess_oh)
ph = np.where(moles_naoh < moles_hcl - 1e-10, ph_acid, np.where(moles_naoh > moles_hcl + 1e-10, ph_base, 7.0))

df = pd.DataFrame({VOLUME: volume_ml, PH: ph})

# Plot: reads only df and the constants above
PANEL = "panel"
VALUE = "value"
DERIV_PANEL = "dpH/dV (pH per mL)"
DERIV = "dpH/dV"

# Derivative dpH/dV in pH per mL; its maximum locates the equivalence point
dph_dv = np.nan_to_num(np.gradient(df[PH].to_numpy(), df[VOLUME].to_numpy()), nan=0.0, posinf=0.0, neginf=0.0)
dph_max = dph_dv.max()
df[DERIV] = dph_dv

eq_row = df.loc[dph_dv.argmax()]
eq_volume = float(eq_row[VOLUME])
eq_ph = float(eq_row[PH])
vol_max = df[VOLUME].max()

# Two stacked panels with their own y scales: pH on top, its derivative below
panels = [PH, DERIV_PANEL]
df_ph = pd.DataFrame({VOLUME: df[VOLUME], VALUE: df[PH], PANEL: PH})
df_deriv = pd.DataFrame({VOLUME: df[VOLUME], VALUE: df[DERIV], PANEL: DERIV_PANEL})
df_ph[PANEL] = pd.Categorical(df_ph[PANEL], categories=panels)
df_deriv[PANEL] = pd.Categorical(df_deriv[PANEL], categories=panels)

# Transition region around the equivalence point, drawn on the pH panel only
near_eq = df[(df[VOLUME] - eq_volume).abs() <= TRANSITION_HALF_WIDTH]
df_ribbon = pd.DataFrame(
    {
        VOLUME: near_eq[VOLUME],
        "ymin": (near_eq[PH] - TRANSITION_BAND).clip(0, PH_MAX),
        "ymax": (near_eq[PH] + TRANSITION_BAND).clip(0, PH_MAX),
        PANEL: pd.Categorical([PH] * len(near_eq), categories=panels),
    }
)

# Fixes the pH panel to the full 0-14 scale
df_scale = pd.DataFrame(
    {VOLUME: [eq_volume, eq_volume], VALUE: [0, PH_MAX], PANEL: pd.Categorical([PH] * 2, categories=panels)}
)


def panel_frame(volume, value, panel, label=None):
    """One-row frame for a marker or label on a single panel."""
    frame = pd.DataFrame({VOLUME: [volume], VALUE: [value], PANEL: pd.Categorical([panel], categories=panels)})
    if label is not None:
        frame["label"] = label
    return frame


df_eq = panel_frame(eq_volume, eq_ph, PH)
df_eq_label = panel_frame(
    eq_volume + 0.04 * vol_max, 0.42 * PH_MAX, PH, f"Equivalence Point\n({eq_volume:.0f} mL, pH {eq_ph:.0f})"
)
df_band_label = panel_frame(
    eq_volume - TRANSITION_HALF_WIDTH - 0.01 * vol_max, 0.70 * PH_MAX, PH, "Steep transition region"
)
df_peak_label = panel_frame(
    eq_volume + 0.04 * vol_max, 0.80 * dph_max, DERIV_PANEL, f"Peak dpH/dV = {dph_max:.1f} pH/mL\nat {eq_volume:.0f} mL"
)

title = "titration-curve · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Transition region shading around the equivalence point
    + geom_ribbon(aes(x=VOLUME, ymin="ymin", ymax="ymax"), data=df_ribbon, fill=IMPRINT_PALETTE[0], alpha=0.25)
    + geom_blank(aes(x=VOLUME, y=VALUE), data=df_scale)
    # Derivative area fill
    + geom_area(aes(x=VOLUME, y=VALUE), data=df_deriv, fill=IMPRINT_PALETTE[1], alpha=0.18)
    # pH curve and derivative trace, each in its own panel
    + geom_line(aes(x=VOLUME, y=VALUE), data=df_ph, color=IMPRINT_PALETTE[0], size=1.5)
    + geom_line(aes(x=VOLUME, y=VALUE), data=df_deriv, color=IMPRINT_PALETTE[1], size=1.0)
    # Equivalence point: dashed line drawn above the curves through both panels, plus the diamond
    + geom_vline(xintercept=eq_volume, linetype="dashed", color=INK, size=0.6)
    + geom_point(aes(x=VOLUME, y=VALUE), data=df_eq, color=EQUIVALENCE_RED, size=4, shape="D", stroke=0.5)
    # Annotations
    + geom_text(
        aes(x=VOLUME, y=VALUE, label="label"), data=df_eq_label, size=9, ha="left", color=INK, fontstyle="italic"
    )
    + geom_text(aes(x=VOLUME, y=VALUE, label="label"), data=df_band_label, size=9, ha="right", color=INK_SOFT)
    + geom_text(
        aes(x=VOLUME, y=VALUE, label="label"), data=df_peak_label, size=9, ha="left", color=INK, fontweight="bold"
    )
    # Scales and panels
    + facet_grid("panel ~ .", scales="free_y")
    + scale_x_continuous(limits=(df[VOLUME].min(), vol_max), expand=(0, 0))
    + scale_y_continuous(breaks=lambda lim: MaxNLocator(nbins=9, steps=[2, 5, 10]).tick_values(*lim))
    + labs(x=VOLUME, y=f"{PH}  |  dpH/dV (pH per mL)", title=title)
    # Theme: Imprint chrome, adaptive to the light and dark surface
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 10}),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        strip_text=element_text(size=8, color=INK_SOFT),
        panel_spacing_y=0.04,
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_line(color=INK_SOFT, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
