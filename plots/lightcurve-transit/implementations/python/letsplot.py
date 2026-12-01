"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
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
    geom_errorbar,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
# Grid: rgba(INK, 0.15) composited on PAGE_BG
GRID_COLOR = "#D8D7D0" if THEME == "light" else "#3A3A36"

# Imprint palette: first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MODEL_BAND = 0.0015  # half-width of the model's uncertainty envelope, in relative flux

# Columns: set these to your table's column names
TIME = "Observation time (days)"  # role: time
PERIOD = "Orbital period (days)"  # role: period
FLUX = "Relative flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# Rows with a missing flux are model-only grid points that keep the model curve smooth
np.random.seed(42)
n_points = 400
orbital_period = 3.2
phase_obs = np.sort(np.random.uniform(0.0, 1.0, n_points))
phase_grid = np.linspace(0.0, 1.0, 1000, endpoint=False)

transit_center = 0.5
transit_duration = 0.08
transit_depth = 0.01
ingress_duration = 0.015
half_dur = transit_duration / 2
half_ingress = ingress_duration / 2

# Limb-darkened transit model
phase_all = np.concatenate([phase_obs, phase_grid])
dist = np.abs(phase_all - transit_center)
model_all = np.ones_like(phase_all)
in_transit = dist < half_dur - half_ingress
r = dist[in_transit] / (half_dur - half_ingress)
model_all[in_transit] = 1.0 - transit_depth * (1 - 0.3 * (1 - np.sqrt(1 - r**2)))
in_ingress = (dist >= half_dur - half_ingress) & (dist < half_dur + half_ingress)
model_all[in_ingress] = 1.0 - 0.7 * transit_depth * (half_dur + half_ingress - dist[in_ingress]) / (2 * half_ingress)

err_obs = np.random.uniform(0.001, 0.003, n_points)
flux_obs = model_all[:n_points] + np.random.normal(0, 1, n_points) * err_obs
n_grid = len(phase_grid)

df = pd.DataFrame(
    {
        TIME: phase_all * orbital_period,
        PERIOD: orbital_period,
        FLUX: np.concatenate([flux_obs, np.full(n_grid, np.nan)]),
        FLUX_ERR: np.concatenate([err_obs, np.full(n_grid, np.nan)]),
        MODEL_FLUX: model_all,
    }
)

# Plot: reads only df and the constants above
phase = (df[TIME] % df[PERIOD]) / df[PERIOD]
obs = pd.DataFrame(
    {
        "phase": phase,
        "flux": df[FLUX],
        "flux_err": df[FLUX_ERR],
        "ymin": df[FLUX] - df[FLUX_ERR],
        "ymax": df[FLUX] + df[FLUX_ERR],
        "series": "Observations",
    }
).dropna(subset=["flux"])
model = (
    pd.DataFrame(
        {
            "phase": phase,
            "flux": df[MODEL_FLUX],
            "lower": df[MODEL_FLUX] - MODEL_BAND,
            "upper": df[MODEL_FLUX] + MODEL_BAND,
            "series": "Transit Model",
            "band": "Model ±1.5σ",
        }
    )
    .sort_values("phase")
    .reset_index(drop=True)
)

# Annotation: the model's minimum, placed just below the dip
bottom = model.loc[model["flux"].idxmin()]
depth = model["flux"].max() - bottom["flux"]
annot = pd.DataFrame(
    {"phase": [bottom["phase"]], "flux": [bottom["flux"] - 0.22 * depth], "label": ["Transit Minimum"]}
)

plot = (
    ggplot()
    + geom_ribbon(
        aes(x="phase", ymin="lower", ymax="upper", fill="band"),
        data=model,
        alpha=0.18,
        color=IMPRINT_PALETTE[1],
        size=0.0,
        tooltips=layer_tooltips()
        .line("Model flux|@flux")
        .line("Phase|@phase")
        .format("@flux", ".5f")
        .format("@phase", ".3f"),
    )
    + geom_errorbar(aes(x="phase", ymin="ymin", ymax="ymax"), data=obs, color=INK_MUTED, alpha=0.5, size=0.4, width=0.0)
    + geom_point(
        aes(x="phase", y="flux", color="series"),
        data=obs,
        size=2.5,
        alpha=0.5,
        tooltips=layer_tooltips()
        .line("Flux|@flux")
        .line("Phase|@phase")
        .line("Error|@flux_err")
        .format("@flux", ".5f")
        .format("@phase", ".3f")
        .format("@flux_err", ".4f"),
    )
    + geom_line(aes(x="phase", y="flux", color="series"), data=model, size=1.5, tooltips="none")
    + geom_text(aes(x="phase", y="flux", label="label"), data=annot, color=INK_SOFT, size=4, hjust=0.5, vjust=1)
    + scale_color_manual(values={"Observations": IMPRINT_PALETTE[0], "Transit Model": IMPRINT_PALETTE[1]}, name="")
    + scale_fill_manual(values={"Model ±1.5σ": IMPRINT_PALETTE[1]}, name="")
    + scale_x_continuous(name="Orbital Phase", breaks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    + scale_y_continuous(name=FLUX)
    + labs(
        title="lightcurve-transit · python · letsplot · anyplot.ai",
        subtitle="Phase-folded exoplanet transit  ·  Depth: ~1%  ·  Quadratic limb darkening model",
    )
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_subtitle=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="top",
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID_COLOR, size=0.4),
        axis_ticks=element_blank(),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
