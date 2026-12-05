""" anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot import ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 is the pH curve; red (position 5) marks the equivalence point and the acidic zone,
# blue (position 3) the basic zone
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
COLOR_ACID = IMPRINT_PALETTE[4]
COLOR_BASE = IMPRINT_PALETTE[2]

# Constants
NEUTRAL_PH = 7.0  # pH of pure water at 25 °C: the boundary between acidic and basic
PH_SCALE = (0, 14)  # the full pH scale the spec asks for

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# Strong acid/strong base: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
volume_acid_ml = 25.0
conc_acid = 0.1
conc_base = 0.1
volume_ml = np.linspace(0, 50, 201)
excess_mol = (conc_acid * volume_acid_ml - conc_base * volume_ml) / 1000  # H+ left over (negative: OH- left over)
excess_conc = excess_mol / ((volume_acid_ml + volume_ml) / 1000)
at_equivalence = np.isclose(excess_mol, 0, atol=1e-9)
ph = np.where(
    at_equivalence,
    7.0,
    np.where(
        excess_conc > 0,
        -np.log10(np.abs(np.where(at_equivalence, 1.0, excess_conc))),
        14.0 + np.log10(np.abs(np.where(at_equivalence, 1.0, excess_conc))),
    ),
)
df = pd.DataFrame({VOLUME: volume_ml, PH: ph})

# Plot
x_min, x_max = df[VOLUME].min(), df[VOLUME].max()
x_span = x_max - x_min

# Equivalence point: the steepest part of the curve
equiv_row = df.iloc[int(np.argmax(np.gradient(df[PH], df[VOLUME])))]
equiv_point = pd.DataFrame(
    {
        VOLUME: [equiv_row[VOLUME]],
        PH: [equiv_row[PH]],
        "label": [f"Equivalence point\n{equiv_row[VOLUME]:.0f} mL, pH {equiv_row[PH]:.1f}"],
    }
)

# Acidic and basic zones, split at neutral pH, with a word label each where the curve is far away
zones = pd.DataFrame(
    {
        "xmin": [x_min, x_min],
        "xmax": [x_max, x_max],
        "ymin": [PH_SCALE[0], NEUTRAL_PH],
        "ymax": [NEUTRAL_PH, PH_SCALE[1]],
        "fill": [COLOR_ACID, COLOR_BASE],
    }
)
zone_labels = pd.DataFrame(
    {
        "x": [x_max - 0.12 * x_span, x_min + 0.12 * x_span],
        "y": [NEUTRAL_PH * 0.2, NEUTRAL_PH + (PH_SCALE[1] - NEUTRAL_PH) * 0.65],
        "label": ["Acidic", "Basic"],
        "color": [INK_SOFT, INK_SOFT],
    }
)

anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major_y=element_line(color=GRID, size=0.3),  # noqa: F405
    panel_grid_major_x=element_blank(),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    panel_border=element_blank(),  # noqa: F405
    axis_line=element_blank(),  # noqa: F405
    axis_title=element_text(color=INK, size=12, face="bold"),  # noqa: F405
    axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    plot_title=element_text(color=INK, size=16, hjust=0.5, face="bold"),  # noqa: F405
    plot_subtitle=element_text(color=INK_SOFT, size=12, hjust=0.5),  # noqa: F405
    legend_position="none",
    plot_margin=[20, 20, 10, 20],
)

plot = (
    ggplot()  # noqa: F405
    # Acidic (red tint) and basic (blue tint) zones
    + geom_rect(  # noqa: F405
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),  # noqa: F405
        data=zones,
        alpha=0.10,
        size=0,
        tooltips="none",
    )
    + scale_fill_identity()  # noqa: F405
    + geom_hline(yintercept=NEUTRAL_PH, color=INK_MUTED, size=0.5, linetype="dotted")  # noqa: F405
    + geom_text(  # noqa: F405
        aes(x="x", y="y", label="label", color="color"),  # noqa: F405
        data=zone_labels,
        size=5,
        fontface="bold",
        tooltips="none",
    )
    + scale_color_identity()  # noqa: F405
    # Equivalence point: dashed vertical line through the steepest part of the curve
    + geom_vline(  # noqa: F405
        xintercept=equiv_row[VOLUME], color=COLOR_ACID, size=0.8, linetype="dashed", alpha=0.7, tooltips="none"
    )
    # pH curve
    + geom_line(  # noqa: F405
        aes(x=VOLUME, y=PH),  # noqa: F405
        data=df,
        color=BRAND,
        size=2.0,
        tooltips=layer_tooltips()  # noqa: F405
        .title("pH curve")
        .line(f"Volume: @{{{VOLUME}}} mL")
        .line(f"pH: @{{{PH}}}"),
    )
    + geom_point(  # noqa: F405
        aes(x=VOLUME, y=PH),  # noqa: F405
        data=equiv_point,
        color=COLOR_ACID,
        size=8,
        shape=18,
        tooltips="none",
    )
    + geom_label(  # noqa: F405
        aes(x=VOLUME, y=PH, label="label"),  # noqa: F405
        data=equiv_point,
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        label_padding=0.5,
        label_r=0.15,
        fontface="bold",
        nudge_x=0.2 * x_span,
        nudge_y=-1.8,
        tooltips="none",
    )
    + scale_x_continuous(  # noqa: F405
        limits=[x_min, x_max], breaks=list(np.arange(x_min, x_max + 1, 5)), expand=[0, 0]
    )
    + scale_y_continuous(limits=list(PH_SCALE), breaks=list(range(PH_SCALE[0], PH_SCALE[1] + 1, 2)), expand=[0, 0])  # noqa: F405
    + labs(  # noqa: F405
        x=VOLUME,
        y=PH,
        title="titration-curve · python · letsplot · anyplot.ai",
        subtitle="Strong acid–base titration: HCl titrated with NaOH",
    )
    + anyplot_theme
    + ggsize(800, 450)  # noqa: F405
)

# Save — PNG (scale=4 → 3200×1800) and HTML (interactive)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
