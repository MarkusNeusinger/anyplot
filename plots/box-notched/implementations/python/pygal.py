""" anyplot.ai
box-notched: Notched Box Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NOTCH_FACTOR = 1.57  # notch half-height = 1.57 * IQR / sqrt(n), the 95% interval around the median
WHISKER_IQR = 1.5  # whiskers reach to the most extreme value within 1.5 * IQR

# Columns: set these to your table's column names
CONFIG = "Server Configuration"  # role: category
RESPONSE = "Response Time (ms)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
config_names = ["Baseline", "Config A", "Config B", "Config C", "Config D"]
config_params = [(120, 25), (95, 20), (115, 22), (85, 18), (110, 30)]
samples = [np.random.normal(mean, std, 80) for mean, std in config_params]
samples[0] = np.append(samples[0], [200, 210, 45])
samples[4] = np.append(samples[4], [190, 35])
df = pd.DataFrame({CONFIG: np.repeat(config_names, [len(s) for s in samples]), RESPONSE: np.concatenate(samples)})

# Plot: reads only df and the constants above
groups = list(df[CONFIG].unique())
rows = []
for group in groups:
    values = df.loc[df[CONFIG] == group, RESPONSE].dropna().to_numpy()
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    iqr = q3 - q1
    notch = NOTCH_FACTOR * iqr / np.sqrt(len(values))
    inside = values[(values >= q1 - WHISKER_IQR * iqr) & (values <= q3 + WHISKER_IQR * iqr)]
    rows.append(
        {
            "q1": q1,
            "median": median,
            "q3": q3,
            "notch_low": median - notch,
            "notch_high": median + notch,
            "whisker_low": inside.min(),
            "whisker_high": inside.max(),
            "outliers": values[(values < inside.min()) | (values > inside.max())],
        }
    )
stats = pd.DataFrame(rows, index=groups)

lo, hi = df[RESPONSE].min(), df[RESPONSE].max()
span = hi - lo
y_min = np.floor((lo - 0.05 * span) / 10) * 10
y_max = np.ceil((hi + 0.22 * span) / 10) * 10

half = 0.3  # half box width, in category units
indent = 0.09  # how far the notch pinches inward
cap = 0.09  # half whisker cap width

# pygal's XY joins every point of a series, so each separate stroke is its own series (box, median, two whiskers)
parts = []
for i, group in enumerate(groups):
    s = stats.loc[group]
    x = i + 1
    box = [
        (x - half, s["q3"]),
        (x + half, s["q3"]),
        (x + half, s["notch_high"]),
        (x + half - indent, s["median"]),
        (x + half, s["notch_low"]),
        (x + half, s["q1"]),
        (x - half, s["q1"]),
        (x - half, s["notch_low"]),
        (x - half + indent, s["median"]),
        (x - half, s["notch_high"]),
        (x - half, s["q3"]),
    ]
    median_line = [(x - half + indent, s["median"]), (x + half - indent, s["median"])]
    upper_whisker = [(x - cap, s["whisker_high"]), (x + cap, s["whisker_high"]), (x, s["whisker_high"]), (x, s["q3"])]
    lower_whisker = [(x - cap, s["whisker_low"]), (x + cap, s["whisker_low"]), (x, s["whisker_low"]), (x, s["q1"])]
    for part in (box, median_line, upper_whisker, lower_whisker):
        parts.append((group, part, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]))

# Significance brackets: neighbouring notches that share no range on the value axis
bracket_y = max(stats["whisker_high"].max(), df[RESPONSE].max()) + 0.07 * span
bracket_drop = 0.035 * span

for i, (a, b) in enumerate(zip(groups, groups[1:], strict=False)):
    sa, sb = stats.loc[a], stats.loc[b]
    if sa["notch_high"] < sb["notch_low"] or sb["notch_high"] < sa["notch_low"]:
        xa, xb = i + 1 + 0.12, i + 2 - 0.12
        bracket = [(xa, bracket_y - bracket_drop), (xa, bracket_y), (xb, bracket_y), (xb, bracket_y - bracket_drop)]
        parts.append(("Notches do not overlap", bracket, INK))


style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(color for _, _, color in parts) + (INK_MUTED,),
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="box-notched · python · pygal · anyplot.ai",
    x_title=CONFIG,
    y_title=RESPONSE,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=True,
    margin=50,
    range=(y_min, y_max),
    xrange=(0.4, len(groups) + 0.6),
    show_dots=False,
    no_data_text="",
)
chart.x_labels = [{"value": i + 1, "label": group} for i, group in enumerate(groups)]
chart.x_labels_major_every = 1
chart.show_minor_x_labels = True
for name, points, _ in parts:
    chart.add(name, points, stroke=True, show_dots=False)

# Outliers: individual points at their values, each in its box color
outliers = [
    {"value": (i + 1, float(y)), "color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "label": f"{group}: {y:.0f} ms"}
    for i, group in enumerate(groups)
    for y in stats.loc[group, "outliers"]
]
if outliers:
    chart.add("Outliers", outliers, stroke=False, show_dots=True, dots_size=12)

chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
