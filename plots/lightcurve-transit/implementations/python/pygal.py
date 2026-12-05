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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
IN_TRANSIT_SHARE = 0.011  # model within this share of the dip depth of the baseline counts as out of transit

# Columns: set these to your table's column names
PHASE = "Orbital Phase"  # role: time
PERIOD = "Orbital period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Transit model"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
# Simulated exoplanet transit (phase-folded, Kepler-style, ~1 % depth)
np.random.seed(42)
n_points = 200
transit_center = 0.5
transit_duration = 0.08
transit_depth = 0.01
transit_sigma = transit_duration / 3.5

phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
model = 1.0 - transit_depth * np.exp(-0.5 * ((phase - transit_center) / transit_sigma) ** 2)
flux_err = np.random.uniform(0.0015, 0.003, n_points)
df = pd.DataFrame(
    {PHASE: phase, FLUX: model + np.random.normal(0, 1, n_points) * flux_err, FLUX_ERR: flux_err, MODEL_FLUX: model}
)

# Plot
df = df.dropna(subset=[PHASE, FLUX, FLUX_ERR, MODEL_FLUX]).sort_values(PHASE)  # pygal cannot draw a missing point
baseline = df[MODEL_FLUX].max()
depth = baseline - df[MODEL_FLUX].min()
in_transit = df[MODEL_FLUX] < baseline - IN_TRANSIT_SHARE * depth


def point(row):
    """Scatter point with a tooltip label for the interactive HTML."""
    return {
        "value": (round(row[PHASE], 5), round(row[FLUX], 6)),
        "label": f"φ={row[PHASE]:.3f}  F={row[FLUX]:.4f}±{row[FLUX_ERR]:.4f}",
    }


out_transit_points = [point(row) for _, row in df[~in_transit].iterrows()]
in_transit_points = [point(row) for _, row in df[in_transit].iterrows()]

# One ±1σ segment per observation; None breaks the polyline between segments
error_segments = []
for _, row in df.iterrows():
    x = round(row[PHASE], 5)
    error_segments += [(x, round(row[FLUX] - row[FLUX_ERR], 6)), (x, round(row[FLUX] + row[FLUX_ERR], 6)), None]

model_points = list(zip(df[PHASE].round(5), df[MODEL_FLUX].round(6), strict=True))

title_str = "lightcurve-transit · python · pygal · anyplot.ai"
n = len(title_str)
default_title_fs = 66
title_fs = max(44, round(default_title_fs * 67 / n)) if n > 67 else default_title_fs

# Error bars take the muted ink and come first, so the points and the model draw over them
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
    x_title=PHASE,
    y_title=FLUX,
    show_x_guides=False,
    show_y_guides=True,
    dots_size=5,
    range=(float((df[FLUX] - df[FLUX_ERR]).min()) - pad, float((df[FLUX] + df[FLUX_ERR]).max()) + pad),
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

chart.add(
    "Measurement Error (±1σ)",
    error_segments,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 3, "opacity": "0.55"},
)
chart.add("Out-of-Transit", out_transit_points, stroke=False, dots_size=5)
chart.add("In-Transit (dip)", in_transit_points, stroke=False, dots_size=8)
chart.add("Transit Model", model_points, show_dots=False, interpolate="cubic", stroke_style={"width": 7})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
