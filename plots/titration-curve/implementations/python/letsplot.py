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
    scale_x_continuous,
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

# Imprint categorical palette — theme-independent data colors
BRAND = "#009E73"  # position 1: pH curve
COLOR_ACID = "#AE3030"  # position 5: acidic zone and equivalence marker (semantic red)
COLOR_BASE = "#4467A3"  # position 3: basic zone (semantic blue)

# Theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_y=element_line(color=GRID, size=0.4),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line=element_blank(),
    axis_title=element_text(color=INK, size=12, face="bold"),
    axis_text=element_text(color=INK_SOFT, size=10),
    plot_title=element_text(color=INK, size=16, hjust=0.5, face="bold"),
    plot_subtitle=element_text(color=INK_SOFT, size=12, hjust=0.5),
    legend_position="none",
    plot_margin=[20, 20, 10, 20],
)


# Columns
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Constants
ACID_ML = 25.0
ACID_MOLAR = 0.1
BASE_MOLAR = 0.1
NEUTRAL_PH = 7.0
PH_MAX = 14

# Data — strong acid/strong base: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
volume = np.linspace(0, 50, 201)
excess = (BASE_MOLAR * volume - ACID_MOLAR * ACID_ML) / (ACID_ML + volume)  # mol/L, negative = excess acid
with np.errstate(divide="ignore"):
    ph = np.where(
        np.isclose(excess, 0, atol=1e-9),
        NEUTRAL_PH,
        np.where(excess < 0, -np.log10(np.abs(excess)), PH_MAX + np.log10(np.abs(excess))),
    )
df = pd.DataFrame({VOLUME: volume, PH: ph})

# Plot
# Derived from df: the equivalence point is the steepest rise of the curve
equiv_volume = float(df[VOLUME].iloc[np.argmax(np.gradient(df[PH], df[VOLUME]))])
equiv_ph = float(df.loc[df[VOLUME] == equiv_volume, PH].iloc[0])
x_max = df[VOLUME].max()

plot = (
    ggplot(df, aes(x=VOLUME, y=PH))
    # Acidic (red tint) and basic (blue tint) zones around neutral pH
    + geom_rect(xmin=0, xmax=x_max, ymin=0, ymax=NEUTRAL_PH, fill=COLOR_ACID, alpha=0.10, size=0)
    + geom_rect(xmin=0, xmax=x_max, ymin=NEUTRAL_PH, ymax=PH_MAX, fill=COLOR_BASE, alpha=0.10, size=0)
    + geom_hline(yintercept=NEUTRAL_PH, color=INK_MUTED, size=0.5, linetype="dotted")
    + geom_text(x=x_max * 0.88, y=NEUTRAL_PH * 0.18, label="Acidic", color=INK_SOFT, size=4.5, fontface="bold")
    + geom_text(x=x_max * 0.88, y=NEUTRAL_PH * 1.82, label="Basic", color=INK_SOFT, size=4.5, fontface="bold")
    # Equivalence: dashed vertical line through the steepest part of the curve
    + geom_vline(xintercept=equiv_volume, color=COLOR_ACID, size=0.8, linetype="dashed", alpha=0.7)
    # Titration curve
    + geom_line(color=BRAND, size=2.0)
    + geom_point(x=equiv_volume, y=equiv_ph, color=COLOR_ACID, size=8, shape=18)
    + geom_label(
        x=equiv_volume + 8,
        y=equiv_ph + 1.8,
        label=f"Equivalence point\n{equiv_volume:.0f} mL, pH {equiv_ph:.1f}",
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        label_padding=0.3,
        label_r=0.15,
        fontface="bold",
    )
    + scale_x_continuous(limits=[0, x_max], breaks=list(range(0, int(x_max) + 1, 5)))
    + scale_y_continuous(limits=[0, PH_MAX], breaks=list(range(0, PH_MAX + 1, 2)))
    + labs(
        title="titration-curve · python · letsplot · anyplot.ai",
        subtitle="Strong acid–base: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH",
    )
    + anyplot_theme
    + ggsize(800, 450)
)

# Save — PNG (scale=4 → 3200×1800) and HTML (interactive)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
