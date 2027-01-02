""" anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os
import sys


# Remove script's own directory from sys.path so 'import pygal' resolves the
# installed package rather than this file.
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import math

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND = IMPRINT_PALETTE[0]  # position 1, always the first series

# Constants
CAP_HALF_WIDTH = 0.16  # one cap width for every error bar, in x units

DOSE = "Dose"  # role: x
RESPONSE = "Tumor growth inhibition (%)"  # role: y
ERROR_LOW = "Lower error (%)"  # role: error
ERROR_HIGH = "Upper error (%)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("inhibition.csv")
# Dose-response study: inhibition is measured against the vehicle control, so it sits near 0 %;
# 10 and 30 mg/kg have asymmetric errors
df = pd.DataFrame(
    {
        DOSE: ["Vehicle", "1 mg/kg", "3 mg/kg", "10 mg/kg", "30 mg/kg", "100 mg/kg"],
        RESPONSE: [0.4, 6.0, 17.0, 34.0, 52.0, 47.0],
        ERROR_LOW: [2.1, 2.5, 3.0, 6.2, 4.8, 3.4],
        ERROR_HIGH: [2.1, 2.5, 3.0, 2.8, 2.2, 3.4],
    }
)

# Plot
n = len(df)
low = df[RESPONSE] - df[ERROR_LOW]
high = df[RESPONSE] + df[ERROR_HIGH]

# Value axis spans every error bar in full, with breathing room
pad = (high.max() - low.min()) * 0.1
y_min = low.min() - pad
y_max = high.max() + pad
tick_start = math.ceil(y_min / 5) * 5
tick_end = math.floor(y_max / 5) * 5

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BRAND,) * (3 * n + 1),  # one color: every error bar and the means
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=5,
    opacity=1.0,
    opacity_hover=0.85,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    dots_size=28,
    title="errorbar-basic · python · pygal · anyplot.ai",
    x_title=DOSE,
    y_title=RESPONSE,
    show_legend=False,
    range=(y_min, y_max),
    xrange=(0.5, n + 0.5),
    show_x_guides=False,
    show_y_guides=True,
    truncate_label=-1,
    margin=40,
    margin_right=80,
)

chart.x_labels = [{"label": dose, "value": i + 1} for i, dose in enumerate(df[DOSE])]
chart.x_labels_major = chart.x_labels
chart.y_labels = list(range(tick_start, tick_end + 1, 5))

# Error bars first (stem + two caps per point), so the markers are drawn on top
for i in range(n):
    x = i + 1
    chart.add(None, [(x, low[i]), (x, high[i])], stroke=True, show_dots=False)
    chart.add(None, [(x - CAP_HALF_WIDTH, low[i]), (x + CAP_HALF_WIDTH, low[i])], stroke=True, show_dots=False)
    chart.add(None, [(x - CAP_HALF_WIDTH, high[i]), (x + CAP_HALF_WIDTH, high[i])], stroke=True, show_dots=False)

mean_points = [
    {
        "value": (i + 1, row[RESPONSE]),
        "label": f"{row[DOSE]}: {row[RESPONSE]:.1f} (−{row[ERROR_LOW]:.1f}/+{row[ERROR_HIGH]:.1f})",
    }
    for i, row in df.iterrows()
]
chart.add("Mean ± error", mean_points, stroke=False, dots_size=28)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
