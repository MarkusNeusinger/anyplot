"""anyplot.ai
pdp-basic: Partial Dependence Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import partial_dependence


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BAND_COLOR = "#66E2B2" if THEME == "light" else "#6F7E20"  # lighter/softer Imprint green than the PD line

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BAND_SD = 1.0  # band half-width in standard deviations of the predictions across houses

# Columns: set these to your table's column names
FEATURE = "Living area (m²)"  # role: feature_values
PD = "Average predicted price (k$)"  # role: partial_dependence
CI_LOWER = "Band lower"  # role: ci_lower
CI_UPPER = "Band upper"  # role: ci_upper

# Data: replace this block with your own table, for example df = pd.read_csv("pdp.csv")
rng = np.random.default_rng(42)
n_houses = 600
houses = pd.DataFrame(
    {
        FEATURE: rng.uniform(40, 260, n_houses),
        "Rooms": rng.integers(2, 8, n_houses),
        "Age (years)": rng.uniform(0, 80, n_houses),
        "Distance to center (km)": rng.uniform(0.5, 30, n_houses),
    }
)
price = (
    2.2 * houses[FEATURE]
    + 25 * np.sqrt(houses[FEATURE]) * (houses[FEATURE] > 120)
    + 12 * houses["Rooms"]
    - 1.1 * houses["Age (years)"]
    - 6 * houses["Distance to center (km)"]
    + 150
    + rng.normal(0, 30, n_houses)
)
model = GradientBoostingRegressor(n_estimators=60, max_depth=3, random_state=42).fit(houses, price)
partial = partial_dependence(model, houses, features=[FEATURE], kind="both", grid_resolution=80)
average = partial["average"][0]
spread = np.std(partial["individual"][0], axis=0)
df = pd.DataFrame(
    {
        FEATURE: partial["grid_values"][0],
        PD: average,
        CI_LOWER: average - BAND_SD * spread,
        CI_UPPER: average + BAND_SD * spread,
    }
)

# Plot
title = "pdp-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], BAND_COLOR),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=6,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=FEATURE,
    y_title=PD,
    show_legend=True,
    legend_at_bottom=True,
    show_dots=True,
    show_x_guides=True,
    show_y_guides=True,
    margin_bottom=60,
)

x_values = df[FEATURE].tolist()
chart.add(PD, list(zip(x_values, df[PD].tolist(), strict=True)), stroke_style={"width": 8}, show_dots=False)
# One band element: the outline of the band (upper bound forward, lower bound back, closed), one lighter colour, one legend entry
upper = list(zip(x_values, df[CI_UPPER].tolist(), strict=True))
lower = list(zip(x_values, df[CI_LOWER].tolist(), strict=True))
band = [*upper, *reversed(lower), upper[0]]
chart.add(
    f"Band: mean ± {BAND_SD:g} SD across houses", band, stroke_style={"width": 4, "dasharray": "14,8"}, show_dots=False
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
