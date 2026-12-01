"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Prevent self-import: this file is named after the library it imports.
# Strip the script directory so Python finds the installed package instead.
sys.path = [p for p in sys.path if p and os.path.abspath(p) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_line,
    geom_linerange,
    geom_point,
    geom_ribbon,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint palette — positions 1–8
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
TRANSIT_CENTER = 0.5  # orbital phase of mid-transit
TRANSIT_HALF_DUR = 0.04  # half of the total transit duration, in phase
INGRESS_HALF = 0.01  # half of the ingress/egress duration, in phase
TRANSIT_DEPTH = 0.012  # fractional flux drop at mid-transit
LIMB_U1, LIMB_U2 = 0.4, 0.1  # quadratic limb-darkening coefficients
BASELINE = 1.0  # normalized out-of-transit flux
BAND = 0.0012  # half-width of the model confidence band


def transit_flux(phase):
    """Quadratic limb-darkened transit with smooth ingress/egress (relative flux)."""
    dist = np.abs(phase - TRANSIT_CENTER)
    r = np.clip(dist / TRANSIT_HALF_DUR, 0, 1)
    mu = np.sqrt(np.maximum(1 - r**2, 0))
    limb = 1 - LIMB_U1 * (1 - mu) - LIMB_U2 * (1 - mu) ** 2
    full = dist < TRANSIT_HALF_DUR - INGRESS_HALF
    ing = (dist >= TRANSIT_HALF_DUR - INGRESS_HALF) & (dist < TRANSIT_HALF_DUR + INGRESS_HALF)
    frac = np.clip((TRANSIT_HALF_DUR + INGRESS_HALF - dist) / (2 * INGRESS_HALF), 0, 1)
    frac = 3 * frac**2 - 2 * frac**3
    flux = np.full(np.shape(phase), BASELINE)
    flux[full] = BASELINE - TRANSIT_DEPTH * limb[full]
    flux[ing] = BASELINE - TRANSIT_DEPTH * limb[ing] * frac[ing]
    return flux


# Columns: set these to your table's column names
TIME = "Time (days)"  # role: time
PERIOD = "Orbital Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux Uncertainty"  # role: flux_err
MODEL_FLUX = "Model Flux"  # role: model_flux
PHASE = "Orbital Phase"  # role: extra
SERIES = "Series"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 400
orbital_period = 3.2
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
model = transit_flux(phase)
flux_err = np.random.uniform(0.0008, 0.0025, n_points)
flux = model + np.random.normal(0, 1, n_points) * flux_err
df = pd.DataFrame(
    {
        TIME: phase * orbital_period + 10 * orbital_period,
        PERIOD: orbital_period,
        FLUX: flux,
        FLUX_ERR: flux_err,
        MODEL_FLUX: model,
    }
)

# Plot: reads only df and the constants above
obs = df.copy()
obs[PHASE] = (obs[TIME] % obs[PERIOD]) / obs[PERIOD]
obs[SERIES] = "Observations"
obs["lo"] = obs[FLUX] - obs[FLUX_ERR]
obs["hi"] = obs[FLUX] + obs[FLUX_ERR]
phase_min, phase_max = obs[PHASE].min(), obs[PHASE].max()
phase_fine = np.linspace(0.0, 1.0, 2000)
fine = pd.DataFrame({PHASE: phase_fine, FLUX: transit_flux(phase_fine), SERIES: "Transit Model"})
near_transit = np.abs(phase_fine - TRANSIT_CENTER) < TRANSIT_HALF_DUR + INGRESS_HALF + 0.02
ribbon = fine[near_transit].assign(lower=lambda t: t[FLUX] - BAND, upper=lambda t: t[FLUX] + BAND)

min_model = df[MODEL_FLUX].min()
depth_pct = (BASELINE - min_model) * 100
span = phase_max - phase_min

plot = (
    ggplot()
    + geom_hline(yintercept=BASELINE, color=INK_MUTED, size=0.4, linetype="dotted", alpha=0.7)
    + geom_ribbon(aes(x=PHASE, ymin="lower", ymax="upper"), data=ribbon, fill=IMPRINT_PALETTE[1], alpha=0.18)
    + geom_linerange(aes(x=PHASE, ymin="lo", ymax="hi"), data=obs, color=IMPRINT_PALETTE[0], alpha=0.30, size=0.25)
    + geom_point(aes(x=PHASE, y=FLUX, color=SERIES), data=obs, alpha=0.65, size=1.5, stroke=0)
    + geom_line(aes(x=PHASE, y=FLUX, color=SERIES), data=fine, size=1.2)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=["Observations", "Transit Model"])
    + guides(
        color=guide_legend(
            title=None,
            override_aes={"linetype": ["None", "solid"], "alpha": [1, 1], "size": [3, 1.2], "shape": ["o", " "]},
        )
    )
    + annotate(
        "text",
        x=TRANSIT_CENTER + 0.13,
        y=min_model - 0.0008,
        label=f"Depth: {depth_pct:.2f}%",
        size=9,
        color=INK_MUTED,
        fontstyle="italic",
    )
    + annotate(
        "segment",
        x=TRANSIT_CENTER + TRANSIT_HALF_DUR,
        xend=TRANSIT_CENTER + TRANSIT_HALF_DUR,
        y=BASELINE,
        yend=min_model,
        color=INK_MUTED,
        size=0.5,
        linetype="dashed",
        alpha=0.7,
    )
    + annotate(
        "text",
        x=phase_min + 0.08 * span,
        y=df[FLUX].max() + 0.0015,
        label="Baseline",
        size=9,
        color=INK_MUTED,
        fontstyle="italic",
    )
    + labs(title="lightcurve-transit · python · plotnine · anyplot.ai")
    + scale_x_continuous(breaks=np.arange(0, 1.1, 0.1))
    + scale_y_continuous(labels=lambda lst: [f"{v:.3f}" for v in lst])
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", margin={"b": 6}, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        legend_position=(0.85, 0.95),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.25, alpha=0.12),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        axis_line=element_line(color=INK_SOFT, size=0.4),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
