"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.optimize import curve_fit


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
TIME = "Orbital Phase"  # role: time
PERIOD = "Orbital Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux Uncertainty"  # role: flux_err
MODEL_FLUX = "Model Flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# Simulated exoplanet transit (phase-folded, Kepler-style), ~1% depth, Gaussian-shaped dip
np.random.seed(42)
n_points = 200
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
transit_sigma = 0.08 / 3.5
model_flux = 1.0 - 0.01 * np.exp(-0.5 * ((phase - 0.5) / transit_sigma) ** 2)
flux_err = np.random.uniform(0.0015, 0.003, n_points)
df = pd.DataFrame(
    {
        TIME: phase,
        FLUX: model_flux + np.random.normal(0, 1, n_points) * flux_err,
        FLUX_ERR: flux_err,
        PERIOD: 3.52,
        MODEL_FLUX: model_flux,
    }
)

# Plot
# Smooth model curve: the model column is a Gaussian dip, so its centre and width come from the
# dip's weighted moments, refined by a least-squares Gaussian fit; drawn on a dense grid
t = df[TIME].to_numpy(float)
dip = (1.0 - df[MODEL_FLUX]).clip(lower=0).to_numpy(float)
known = np.isfinite(t) & np.isfinite(dip)
t, dip = t[known], dip[known]
weight = dip.sum() or 1.0
centre = (dip * t).sum() / weight
width = max(np.sqrt((dip * (t - centre) ** 2).sum() / weight), 1e-3)
start = (dip.max(), centre, width)
depth, centre, width = curve_fit(lambda x, d, c, w: d * np.exp(-0.5 * ((x - c) / w) ** 2), t, dip, p0=start)[0]
width = abs(width)
grid = np.linspace(np.nanmin(t), np.nanmax(t), 500)
curve = 1.0 - depth * np.exp(-0.5 * ((grid - centre) / width) ** 2)
model_points = list(zip(grid.round(5).tolist(), curve.round(6).tolist(), strict=True))

# Observations split by transit status, with the tooltip text of each point
in_transit = (df[TIME] - centre).abs() < 3 * width
observed = {
    flag: [
        {"value": (round(float(t), 5), round(float(f), 6)), "label": f"φ={t:.3f}  F={f:.4f}±{e:.4f}"}
        for t, f, e in zip(part[TIME], part[FLUX], part[FLUX_ERR], strict=True)
    ]
    for flag, part in df.groupby(in_transit)
}

# ±1σ error bar of every observation: one vertical segment each, separated by None
error_points = []
for t, f, e in zip(df[TIME], df[FLUX], df[FLUX_ERR], strict=True):
    label = f"φ={t:.3f}  σ={e:.4f}"
    error_points += [
        {"value": (round(float(t), 5), round(float(f - e), 6)), "label": label},
        {"value": (round(float(t), 5), round(float(f + e), 6)), "label": label},
        None,
    ]

# Style: error bars take the first color slot (muted ink, drawn beneath the points), then the Imprint order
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
    colors=(INK_MUTED, *IMPRINT_PALETTE),
    title_font_size=title_fs,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title_str,
    x_title=TIME,
    y_title=FLUX,
    show_x_guides=False,
    show_y_guides=True,
    dots_size=5,
    range=(df[FLUX].min() - df[FLUX_ERR].max(), df[FLUX].max() + df[FLUX_ERR].max()),
    xrange=(0.0, 1.0),
    allow_interruptions=True,
    margin_right=60,
    margin_left=60,
    margin_top=40,
    margin_bottom=80,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    tooltip_border_radius=8,
    x_value_formatter=lambda x: f"{x:.2f}",
    y_value_formatter=lambda y: f"{y:.4f}",
)

# Measurement error (±1σ) as thin vertical bars beneath the points
chart.add("Measurement Error (±1σ)", error_points, stroke=True, show_dots=False, stroke_style={"width": 2})

# Out-of-transit observations — Imprint position 1 (#009E73)
chart.add("Out-of-Transit", observed.get(False, []), stroke=False, dots_size=5)

# In-transit observations — Imprint position 2 (#C475FD), larger for emphasis
chart.add("In-Transit (dip)", observed.get(True, []), stroke=False, dots_size=8)

# Best-fit transit model — Imprint position 3 (#4467A3), smooth line
chart.add("Transit Model", model_points, stroke=True, show_dots=False, stroke_style={"width": 5})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
