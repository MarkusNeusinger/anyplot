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


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME = "Orbital Phase"  # role: time
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux Uncertainty"  # role: flux_err
MODEL_FLUX = "Transit Model Flux"  # role: model_flux
PERIOD = "Orbital Period (days)"  # role: period

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# Simulated exoplanet transit, phase-folded, Kepler-style, ~1% depth
np.random.seed(42)
n_points = 200
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
sigma = 0.08 / 3.5
model = 1.0 - 0.01 * np.exp(-0.5 * ((phase - 0.5) / sigma) ** 2)
flux_err = np.random.uniform(0.0015, 0.003, n_points)
df = pd.DataFrame(
    {TIME: phase, FLUX: model + np.random.normal(0, 1, n_points) * flux_err, FLUX_ERR: flux_err, MODEL_FLUX: model}
)

# Plot
df = df.sort_values(TIME)
depth = 1.0 - df[MODEL_FLUX].min()
model_curve = df.dropna(subset=[MODEL_FLUX])
df = df.dropna(subset=[TIME, FLUX, FLUX_ERR])  # a missing measurement draws nothing
in_transit = (df[MODEL_FLUX] < 1.0 - 0.011 * depth).to_numpy()


def tip(row):
    return f"φ={row[TIME]:.3f}  F={row[FLUX]:.4f}±{row[FLUX_ERR]:.4f}"


def points(frame):
    return [{"value": (float(r[TIME]), float(r[FLUX])), "label": tip(r)} for _, r in frame.iterrows()]


# One vertical ±1σ segment per observation; None lifts the pen between bars
error_bars = []
for _, r in df.iterrows():
    error_bars += [
        {"value": (float(r[TIME]), float(r[FLUX] - r[FLUX_ERR])), "label": tip(r)},
        {"value": (float(r[TIME]), float(r[FLUX] + r[FLUX_ERR])), "label": tip(r)},
        None,
    ]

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
    colors=(INK_SOFT, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], IMPRINT_PALETTE[2]),
    title_font_size=title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

pad = 0.003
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
    range=(float((df[FLUX] - df[FLUX_ERR]).min() - pad), float((df[FLUX] + df[FLUX_ERR]).max() + pad)),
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
)

# Measurement error (±1σ) — thin vertical bars drawn first, beneath the points
chart.add("Measurement Error (±1σ)", error_bars, stroke=True, show_dots=False, stroke_width=2, allow_interruptions=True)

# Out-of-transit observations — Imprint position 1 (#009E73)
chart.add("Out-of-Transit", points(df[~in_transit]), stroke=False, dots_size=5)

# In-transit observations — Imprint position 2 (#C475FD), larger for emphasis
chart.add("In-Transit (dip)", points(df[in_transit]), stroke=False, dots_size=8)

# Best-fit transit model — Imprint position 3 (#4467A3), smoothed line
model_points = list(zip(model_curve[TIME].astype(float), model_curve[MODEL_FLUX].astype(float), strict=True))
chart.add("Transit Model", model_points, stroke=True, show_dots=False, stroke_width=5, interpolate="cubic")

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
