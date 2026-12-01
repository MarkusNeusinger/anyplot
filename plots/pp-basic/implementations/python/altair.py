""" anyplot.ai
pp-basic: Probability-Probability (P-P) Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os
from statistics import NormalDist

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order, position 1 is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
OBSERVED = "Systolic blood pressure (mmHg)"  # role: observed
DISTRIBUTION = "Theoretical distribution"  # role: theoretical_distribution

# Data: replace this block with your own table, for example df = pd.read_csv("blood_pressure.csv")
np.random.seed(42)
observed = np.concatenate([np.random.normal(120, 15, 160), np.random.exponential(7.5, 40) + 127])
df = pd.DataFrame({OBSERVED: observed, DISTRIBUTION: "Normal"})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_TITLE = "Theoretical CDF (Normal)"
Y_TITLE = "Empirical CDF"

sample = np.sort(df[OBSERVED].dropna().to_numpy())
n = len(sample)
dist = NormalDist(float(sample.mean()), float(sample.std()))
pp = pd.DataFrame({X_TITLE: [dist.cdf(x) for x in sample], Y_TITLE: np.arange(1, n + 1) / (n + 1), OBSERVED: sample})

# Reference line of perfect fit and the Kolmogorov-Smirnov envelope (+-1.36/sqrt(n)) around it
ref_df = pd.DataFrame({"x": [0, 1], "y": [0, 1]})
ks_bound = 1.36 / np.sqrt(n)
band_x = np.linspace(0, 1, 50)
band_df = pd.DataFrame(
    {"x": band_x, "y_lo": np.clip(band_x - ks_bound, 0, 1), "y_hi": np.clip(band_x + ks_bound, 0, 1)}
)

hover = alt.selection_point(on="pointerover", nearest=True, empty=False)

band = alt.Chart(band_df).mark_area(opacity=0.12, color=INK_MUTED).encode(x="x:Q", y="y_lo:Q", y2="y_hi:Q")

reference_line = (
    alt.Chart(ref_df).mark_line(strokeDash=[8, 6], strokeWidth=2.5, color=INK_SOFT).encode(x="x:Q", y="y:Q")
)

x_scale = alt.Scale(domain=[0, 1], nice=False)
points = (
    alt.Chart(pp)
    .mark_circle(color=IMPRINT_PALETTE[0], stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=alt.X(X_TITLE.translate(ESCAPE), type="quantitative", scale=x_scale, title=X_TITLE),
        y=alt.Y(Y_TITLE.translate(ESCAPE), type="quantitative", scale=x_scale, title=Y_TITLE),
        size=alt.condition(hover, alt.value(220), alt.value(90)),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.75)),
        tooltip=[
            alt.Tooltip(OBSERVED.translate(ESCAPE), type="quantitative", format=".1f", title=OBSERVED),
            alt.Tooltip(X_TITLE.translate(ESCAPE), type="quantitative", format=".3f", title=X_TITLE),
            alt.Tooltip(Y_TITLE.translate(ESCAPE), type="quantitative", format=".3f", title=Y_TITLE),
        ],
    )
    .add_params(hover)
)

chart = (
    (band + reference_line + points)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "pp-basic · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle=f"{DISTRIBUTION}: {df[DISTRIBUTION].iloc[0]} fitted to {OBSERVED}",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        grid=True,
        gridOpacity=0.15,
        gridColor=INK,
        domain=False,
        ticks=False,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
