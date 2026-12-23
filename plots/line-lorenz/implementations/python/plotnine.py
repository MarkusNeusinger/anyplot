"""anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from mizani.labels import percent_format
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: shares run from 0 to 1, so the diagonal's label sits at a fixed spot above it
EQUALITY_LABEL_X = 0.42
EQUALITY_LABEL_LIFT = 0.05

# Columns: set these to your table's column names
GALAXY = "Galaxy"  # role: group
PIXEL_SHARE = "Cumulative share of pixels, faintest first"  # role: population_share
FLUX_SHARE = "Cumulative share of total flux"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("lorenz.csv")
# Invented pixel fluxes of three galaxy images; a concentrated light profile
# (elliptical) puts most of the flux into few bright pixels, an irregular one spreads it out
np.random.seed(42)
n_pixels = 80
log_flux_spread = {"Elliptical NGX-114": 1.5, "Spiral NGX-207": 1.0, "Irregular NGX-391": 0.6}
frames = []
for galaxy, spread in log_flux_spread.items():
    flux = np.sort(np.random.lognormal(mean=0.0, sigma=spread, size=n_pixels))
    frames.append(
        pd.DataFrame(
            {
                GALAXY: galaxy,
                PIXEL_SHARE: np.arange(n_pixels + 1) / n_pixels,
                FLUX_SHARE: np.concatenate([[0.0], np.cumsum(flux) / flux.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
curves = df.dropna(subset=[PIXEL_SHARE, FLUX_SHARE]).sort_values([GALAXY, PIXEL_SHARE], kind="stable")
groups = df[GALAXY].dropna().unique().tolist()
gini = {g: 1 - 2 * np.trapezoid(part[FLUX_SHARE], part[PIXEL_SHARE]) for g, part in curves.groupby(GALAXY, sort=False)}
legend_labels = [f"{g}   G = {gini[g]:.2f}" for g in groups]

# Each curve's tint covers only the band from the curve up to the next curve above it (the diagonal
# for the topmost), so the translucent fills never overlap and mix into another hue
wide = curves.pivot(index=PIXEL_SHARE, columns=GALAXY, values=FLUX_SHARE)
diagonal = pd.Series(wide.index.to_numpy(), index=wide.index)
band_parts = []
for g in groups:
    above = wide.drop(columns=g).where(wide.drop(columns=g).ge(wide[g], axis=0))
    upper = above.min(axis=1).fillna(diagonal).clip(upper=diagonal)
    band_parts.append(
        pd.DataFrame(
            {GALAXY: g, PIXEL_SHARE: wide.index, "band_low": wide[g].to_numpy(), "band_high": upper.to_numpy()}
        )
    )
bands = pd.concat(band_parts, ignore_index=True)

title = "line-lorenz · python · plotnine · anyplot.ai"
title_size = round(12 * (67 / len(title) if len(title) > 67 else 1.0))

plot = (
    ggplot(curves, aes(x=PIXEL_SHARE, y=FLUX_SHARE, color=GALAXY, fill=GALAXY))
    + geom_ribbon(
        aes(x=PIXEL_SHARE, ymin="band_low", ymax="band_high", fill=GALAXY),
        data=bands,
        alpha=0.2,
        color="none",
        inherit_aes=False,
    )
    + annotate("segment", x=0, y=0, xend=1, yend=1, color=INK_SOFT, linetype="dashed", size=0.8)
    + annotate(
        "text",
        x=EQUALITY_LABEL_X,
        y=EQUALITY_LABEL_X + EQUALITY_LABEL_LIFT,
        label="Line of equality",
        angle=45,
        color=INK_SOFT,
        size=9,
        fontstyle="italic",
    )
    + geom_line(size=1.3)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups, labels=legend_labels)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups, labels=legend_labels)
    + scale_x_continuous(limits=(0, 1), breaks=np.linspace(0, 1, 6), labels=percent_format(), expand=(0.01, 0))
    + scale_y_continuous(limits=(0, 1), breaks=np.linspace(0, 1, 6), labels=percent_format(), expand=(0.01, 0))
    + coord_fixed(ratio=1)
    + guides(
        color=guide_legend(title="Galaxy · Gini coefficient"), fill=guide_legend(title="Galaxy · Gini coefficient")
    )
    + labs(title=title)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(size=title_size, color=INK),
        legend_position=(0.03, 0.97),
        legend_justification=(0, 1),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_box_margin=6,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
