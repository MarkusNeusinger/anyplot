"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: brand green for the patient, blue (boys convention) for the bands
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Band tones lerped from the page toward Imprint blue: outer bands dark, inner bands light
if THEME == "light":
    BAND_TONES = ["#7F96BB", "#A9B8D0", "#CDD5E2"]  # outer, middle, inner
    MEDIAN = "#1F3558"
else:
    BAND_TONES = ["#46659A", "#38517C", "#2C3E5E"]
    MEDIAN = "#9DB6E3"

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
WEIGHT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_WEIGHT = "Patient weight (kg)"  # role: patient_value

# Data: WHO-like weight-for-age reference for boys, 0-36 months, plus one patient's visits
# (replace with your own table, e.g. df = pd.read_csv("growth.csv"); patient columns are NaN between visits)
age_months = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 18, 21, 24, 27, 30, 33, 36])
median_kg = np.array(
    [3.3, 4.5, 5.6, 6.4, 7.0, 7.5, 7.9, 8.3, 8.6, 8.9, 9.2, 9.4, 9.6, 10.3, 10.9, 11.5, 12.2, 12.7, 13.3, 13.8, 14.3]
)
spread_outer = np.linspace(1.1, 3.2, len(age_months))  # P3 and P97 distance from the median
spread_mid = np.linspace(0.85, 2.5, len(age_months))  # P10 and P90
spread_inner = np.linspace(0.55, 1.5, len(age_months))  # P25 and P75
visit_weights = {
    0: 3.2,
    1: 4.3,
    2: 5.3,
    4: 6.7,
    6: 7.5,
    9: 8.5,
    12: 9.3,
    15: 10.0,
    18: 10.5,
    24: 11.8,
    30: 12.8,
    36: 13.7,
}
is_visit = np.isin(age_months, list(visit_weights))
df = pd.DataFrame(
    {
        AGE: age_months,
        PERCENTILES[0]: median_kg - spread_outer,
        PERCENTILES[1]: median_kg - spread_mid,
        PERCENTILES[2]: median_kg - spread_inner,
        PERCENTILES[3]: median_kg,
        PERCENTILES[4]: median_kg + spread_inner,
        PERCENTILES[5]: median_kg + spread_mid,
        PERCENTILES[6]: median_kg + spread_outer,
        PATIENT_AGE: np.where(is_visit, age_months, np.nan),
        PATIENT_WEIGHT: [visit_weights.get(int(a), np.nan) for a in age_months],
    }
)

# Plot
TITLE = "WHO Weight-for-Age · line-growth-percentile · python · pygal · anyplot.ai"
title_fs = max(44, round(66 * (67 / len(TITLE) if len(TITLE) > 67 else 1.0)))

n_bands = len(PERCENTILES) - 1
mid = len(PERCENTILES) // 2  # index of the median column
band_colors = [BAND_TONES[min(i, n_bands - 1 - i)] for i in range(n_bands)]  # darkest at the edges
x_max = float(df[AGE].max())
x_label_at = x_max + 2.2  # percentile labels sit just right of the curve ends
y_top = float(np.ceil(df[PERCENTILES[-1]].max() / 2) * 2)
label_lift = (
    0.036 * y_top
)  # pygal draws value text a little below its anchor point; the invisible anchors sit this much higher
y_ticks = list(range(0, int(y_top) + 1, 2))
x_ticks = list(range(0, int(x_max) + 1, 6))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*band_colors, MEDIAN, BRAND, INK),  # bands, median, patient, label series
    opacity=".9",
    opacity_hover=".95",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    title_font_size=title_fs,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=48,
    value_colors=(),
    font_family='Helvetica, Arial, "DejaVu Sans", sans-serif',
)

# print_values is chart-wide, so every series' value text is hidden except the label series;
# pygal's `.reactive{stroke-width:1}` beats per-series stroke widths, so the median and patient lines get theirs here;
# the label series' own legend entry is hidden because it draws nothing a reader needs explained
series_css = (
    f".series.color-{n_bands} .line{{stroke-width:14px !important}}"
    f".series.color-{n_bands + 1} .line{{stroke-width:10px !important}}"
    f".series.color-{n_bands + 1} .dot{{stroke-width:5px !important;stroke:{PAGE_BG} !important}}"
    ".series text{display:none}"
    f".series.color-{n_bands + 2} text{{display:block;fill:{INK} !important}}"
    f".legends .legend:nth-child({n_bands + 3}){{display:none}}"
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    explicit_size=True,
    title=TITLE,
    x_title=AGE,
    y_title=WEIGHT,
    show_dots=True,
    show_x_guides=False,
    show_y_guides=True,
    fill=True,
    stroke=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=28,
    truncate_legend=-1,
    range=(0, y_top),
    xrange=(0, x_max + 4.4),
    x_labels=x_ticks,
    x_labels_major=x_ticks,
    y_labels=y_ticks,
    y_labels_major=y_ticks,
    show_minor_x_labels=True,
    show_minor_y_labels=True,
    x_value_formatter=lambda x: f"{x:.0f}",
    value_formatter=lambda y: f"{y:.0f}",
    print_values=True,
    print_values_position="top",
    margin_top=30,
    margin_bottom=40,
    margin_left=30,
    margin_right=40,
    css=["file://style.css", "file://graph.css", f"inline:{series_css}"],
    js=[],
)

# Filled bands between adjacent percentile curves: upper edge forward, lower edge reversed
ages = df[AGE].tolist()
for lower_col, upper_col in zip(PERCENTILES[:-1], PERCENTILES[1:], strict=True):
    upper = df[upper_col].tolist()
    lower = df[lower_col].tolist()
    polygon = list(zip(ages, upper, strict=True)) + list(zip(reversed(ages), reversed(lower), strict=True))
    chart.add(f"{lower_col}–{upper_col}", polygon, stroke_style={"width": 0.3, "opacity": 0.1}, dots_size=0)

chart.add(
    f"{PERCENTILES[mid]} (median)",
    list(zip(df[AGE], df[PERCENTILES[mid]], strict=True)),
    fill=False,
    stroke=True,
    dots_size=0,
    stroke_style={"width": 14, "linecap": "round"},
)

visits = df.dropna(subset=[PATIENT_AGE, PATIENT_WEIGHT])
chart.add(
    "Patient (boy)",
    list(zip(visits[PATIENT_AGE], visits[PATIENT_WEIGHT], strict=True)),
    fill=False,
    stroke=True,
    dots_size=20,
    stroke_style={"width": 10, "linecap": "round", "linejoin": "round"},
)

# Percentile labels: an invisible series with one point per curve end, its value text is the label
chart.add(
    "Percentile labels",
    [
        {
            "value": (x_label_at, float(df[col].iloc[-1]) + label_lift),
            "formatter": lambda _, name=col: name,
            "node": {"r": 0},
        }
        for col in PERCENTILES
    ],
    stroke=False,
    fill=False,
    dots_size=0,
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
