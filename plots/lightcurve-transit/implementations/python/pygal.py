""" anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: pygal 3.1.3 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-06
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.interpolate import Akima1DInterpolator


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
TRANSIT_EDGE = 0.01  # in transit: the model dips by more than this share of its depth

# Columns: set these to your table's column names
TIME = "Time (phase)"  # role: time
PERIOD = "Period"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux error"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# Simulated exoplanet transit (phase-folded, Kepler-style): exposures at a fixed cadence over one orbit,
# so time is already the phase and the period is 1
np.random.seed(42)

n_points = 600
phase = (np.arange(n_points) + 0.5) / n_points  # a fixed exposure step of 1/600 of the orbit

transit_center = 0.5
transit_duration = 0.08  # first to fourth contact, in phase
k = 0.094  # planet radius over star radius: a transit about 1 % deep
impact = 0.5  # closest approach of the planet to the star's centre, in stellar radii
u1, u2 = 0.40, 0.26  # quadratic limb-darkening coefficients of a Sun-like star

# Limb-darkened transit model (quadratic law, small-planet approximation): z is the planet's distance from
# the star's centre in stellar radii; the dip is the share of the stellar disc the planet covers, weighted by
# the limb-darkened brightness behind it against the disc's mean brightness
z = np.hypot((phase - transit_center) * np.sqrt((1 + k) ** 2 - impact**2) / (transit_duration / 2), impact)
kappa0 = np.arccos(np.clip((k**2 + z**2 - 1) / (2 * k * z), -1.0, 1.0))
kappa1 = np.arccos(np.clip((1 - k**2 + z**2) / (2 * z), -1.0, 1.0))
lens = (k**2 * kappa0 + kappa1 - 0.5 * np.sqrt(np.clip(4 * z**2 - (1 + z**2 - k**2) ** 2, 0.0, None))) / np.pi
covered = np.where(z <= 1 - k, k**2, np.where(z >= 1 + k, 0.0, lens))
mu = np.sqrt(1 - np.minimum(z, 1) ** 2)
brightness = (1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2) / (1 - u1 / 3 - u2 / 6)

model_flux = 1 - covered * brightness
flux_err = np.random.uniform(0.0015, 0.003, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err

df = pd.DataFrame({TIME: phase, PERIOD: 1.0, FLUX: flux, FLUX_ERR: flux_err, MODEL_FLUX: model_flux})

# Plot: fold time to orbital phase; reads only df and the constants above
obs = df.copy()
obs[TIME] = (obs[TIME] / obs[PERIOD]) % 1.0
obs = obs.dropna(subset=[TIME, FLUX]).sort_values(TIME)
dip = obs[MODEL_FLUX].max() - obs[MODEL_FLUX]
in_transit = (dip > TRANSIT_EDGE * dip.max()).to_numpy()
phases = obs[TIME].to_numpy(dtype=float)
fluxes = obs[FLUX].to_numpy(dtype=float)
errors = obs[FLUX_ERR].to_numpy(dtype=float)

# Scatter data points split by transit status
out_transit_points = []
in_transit_points = []
for i in range(len(obs)):
    pt = {
        "value": (round(float(phases[i]), 5), round(float(fluxes[i]), 6)),
        "label": f"φ={phases[i]:.3f}  F={fluxes[i]:.4f}±{errors[i]:.4f}",
    }
    if in_transit[i]:
        in_transit_points.append(pt)
    else:
        out_transit_points.append(pt)

# Error bars: one vertical ±1σ segment per observation, separated by None breaks
error_bar_points = []
for i in range(len(obs)):
    x = round(float(phases[i]), 5)
    label = f"φ={phases[i]:.3f}  σ={errors[i]:.4f}"
    error_bar_points.append({"value": (x, round(float(fluxes[i] - errors[i]), 6)), "label": label})
    error_bar_points.append({"value": (x, round(float(fluxes[i] + errors[i]), 6)), "label": label})
    error_bar_points.append(None)

# Model curve: a modified Akima interpolation of the model values onto a dense phase grid. Each piece follows
# the slopes of its own neighbourhood, so the curve stays on the flat baseline next to ingress and egress, where
# a cubic spline would ring above it, and it rounds the bottom of the dip instead of holding a flat slope at the
# lowest sample, as a shape-preserving interpolation does
model = obs.dropna(subset=[MODEL_FLUX]).drop_duplicates(subset=TIME)
model_curve = Akima1DInterpolator(
    model[TIME].to_numpy(dtype=float), model[MODEL_FLUX].to_numpy(dtype=float), method="makima"
)
model_grid = np.linspace(model[TIME].min(), model[TIME].max(), 1000)
model_points = [
    (round(float(p), 5), round(float(m), 6)) for p, m in zip(model_grid, model_curve(model_grid), strict=True)
]

# Style — Imprint palette, canonical order; error bars use INK_SOFT (secondary anchor)
title_str = "lightcurve-transit · python · pygal · anyplot.ai"
n = len(title_str)
default_title_fs = 66
title_fs = max(44, round(default_title_fs * 67 / n)) if n > 67 else default_title_fs

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=("#009E73", "#C475FD", INK_SOFT, "#4467A3"),
    title_font_size=title_fs,
    label_font_size=56,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

# Chart: the flux axis spans the observations with a little headroom
flux_min = float(np.nanmin(fluxes)) - 0.003
flux_max = float(np.nanmax(fluxes)) + 0.003

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title_str,
    x_title="Orbital Phase",
    y_title=FLUX,
    show_x_guides=False,
    show_y_guides=True,
    dots_size=5,
    range=(flux_min, flux_max),
    xrange=(0.0, 1.0),
    margin_right=60,
    margin_left=60,
    margin_top=40,
    margin_bottom=80,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    tooltip_border_radius=8,
    x_value_formatter=lambda x: f"{x:.2f}",
    y_value_formatter=lambda y: f"{y:.4f}",
    # The Style's .reactive stroke width outranks per-series stroke_style, so the bar and model widths go in as CSS
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.serie-2 .line{stroke-width:2px !important;stroke-opacity:.5 !important}"
        ".serie-3 .line{stroke-width:9px !important;stroke-opacity:1 !important}",
    ],
)

# Out-of-transit observations — Imprint position 1 (#009E73)
chart.add("Out-of-Transit", out_transit_points, stroke=False, dots_size=5)

# In-transit observations — Imprint position 2 (#C475FD), larger for emphasis
chart.add("In-Transit (dip)", in_transit_points, stroke=False, dots_size=8)

# Measurement error bars (±1σ) — thin INK_SOFT strokes, broken between observations
chart.add("Measurement Error (±1σ)", error_bar_points, stroke=True, show_dots=False, allow_interruptions=True)

# Best-fit transit model — Imprint position 3 (#4467A3), drawn last so it sits over the scatter
chart.add("Transit Model", model_points, stroke=True, show_dots=False)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
