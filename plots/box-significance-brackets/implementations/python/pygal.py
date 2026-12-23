""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import numpy as np
import pandas as pd
import pygal
import statsmodels.api as sm
from pygal.style import Style
from scipy import stats


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
STAR_LEVELS = [(0.001, "***"), (0.01, "**"), (0.05, "*")]  # corrected P at or below the threshold
LABEL_SIZE = 46  # px of the star labels above the brackets

# Columns: set these to your table's column names
SERVICE_AREA = "Service area"  # role: group
RESPONSE_TIME = "Ambulance response time (min)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
areas = {"Old Town": (7.4, 0.22), "Riverside": (8.0, 0.20), "Hillcrest": (9.6, 0.24), "Harbour Park": (8.3, 0.26)}
df = pd.DataFrame(
    [
        {SERVICE_AREA: area, RESPONSE_TIME: round(float(minutes), 1)}
        for area, (median, spread) in areas.items()
        for minutes in np.random.lognormal(np.log(median), spread, size=22)
    ]
)

# Plot: pairwise t tests with the SD pooled over all groups, Holm correction over every tested pair
groups = df.groupby(SERVICE_AREA, sort=False)[RESPONSE_TIME]
names = list(groups.groups.keys())
samples = [groups.get_group(name).dropna().to_numpy(dtype=float) for name in names]
dof = sum(len(s) for s in samples) - len(samples)
pooled_var = sum(((s - s.mean()) ** 2).sum() for s in samples) / max(dof, 1)
pairs = list(combinations(range(len(samples)), 2))
raw_p = [
    2
    * stats.t.sf(
        abs(samples[i].mean() - samples[j].mean()) / np.sqrt(pooled_var * (1 / len(samples[i]) + 1 / len(samples[j]))),
        dof,
    )
    for i, j in pairs
]
adjusted_p = sm.stats.multipletests(raw_p, method="holm")[1] if pairs else []

# Bracket levels: each one clears every mark it spans and every bracket below it that shares a group
lo = df[RESPONSE_TIME].min()
hi = df[RESPONSE_TIME].max()
span = hi - lo
gap, step = 0.06 * span, 0.09 * span
brackets = []
for (i, j), p in sorted(zip(pairs, adjusted_p, strict=True), key=lambda item: (item[0][1] - item[0][0], item[0][0])):
    level = max(s.max() for s in samples[i : j + 1]) + gap
    for bi, bj, by, _ in brackets:
        if bi <= j and i <= bj:
            level = max(level, by + step)
    stars = next((mark for threshold, mark in STAR_LEVELS if p <= threshold), "ns")
    brackets.append((i, j, level, stars))
top = max((level for _, _, level, _ in brackets), default=hi) + 0.6 * step

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK, INK, *IMPRINT_PALETTE),  # brackets and their labels first, then one Imprint hue per group
    value_colors=(INK, INK),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=38,
    value_font_size=LABEL_SIZE,
    value_label_font_size=LABEL_SIZE,
    tooltip_font_size=36,
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="box-significance-brackets · python · pygal · anyplot.ai",
    x_title=SERVICE_AREA,
    y_title=RESPONSE_TIME,
    xrange=(0.5, len(names) + 0.5),
    margin_bottom=50,
    spacing=28,
    range=(lo - gap, top),
    allow_interruptions=True,
    print_labels=True,
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(names) + 3,  # one row: only the bracket series has a legend entry
    truncate_legend=-1,
    legend_box_size=36,
    css=[
        "file://style.css",
        "file://graph.css",
        # pygal sets the group names so close to the axis line that it runs through their tops: lower them
        "inline:.axis.x .guides text { transform: translate(0px, 38px); }",
        # pygal prints a label one font size right of and below its point: center it just above the bracket line
        f"inline:.text-overlay text.label {{ text-anchor: middle;"
        f" transform: translate(-{LABEL_SIZE}px, -{round(LABEL_SIZE * 4 / 3 + 8)}px); }}",
    ],
)
chart.x_labels = [{"label": name, "value": i + 1} for i, name in enumerate(names)]

# Brackets: a line with short downward ticks over the two group centers (x = 1 … n), the stars centered above it
tick = 0.3 * step
bracket_lines = []
for i, j, level, _ in brackets:
    bracket_lines += [(i + 1, level - tick), (i + 1, level), (j + 1, level), (j + 1, level - tick), None]
chart.add(
    f"Pooled-SD t tests, Holm-corrected over all {len(pairs)} pairs"
    " · * P ≤ 0.05 · ** P ≤ 0.01 · *** P ≤ 0.001 · ns: not significant",
    bracket_lines,
    show_dots=False,
)
chart.add(
    None,
    [{"value": ((i + j) / 2 + 1, level), "label": stars} for i, j, level, stars in brackets],
    stroke=False,
    dots_size=0,
)

# Boxes: quartile box, median, whiskers to the most extreme value within 1.5 IQR, outliers as dots
half = 0.3
outliers = []
for x, s in enumerate(samples, start=1):
    q1, med, q3 = np.percentile(s, [25, 50, 75])
    reach = 1.5 * (q3 - q1)
    low, high = s[s >= q1 - reach].min(), s[s <= q3 + reach].max()
    chart.add(
        None,
        [
            *[(x - half, q1), (x + half, q1), (x + half, q3), (x - half, q3), (x - half, q1), None],
            *[(x - half, med), (x + half, med), None],
            *[(x, q1), (x, low), None, (x - half / 2, low), (x + half / 2, low), None],
            *[(x, q3), (x, high), None, (x - half / 2, high), (x + half / 2, high)],
        ],
        show_dots=False,
        stroke_style={"width": 6},
    )
    outliers += [{"value": (x, v), "color": IMPRINT_PALETTE[x - 1]} for v in s[(s < low) | (s > high)]]
chart.add(None, outliers, stroke=False, dots_size=14)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
