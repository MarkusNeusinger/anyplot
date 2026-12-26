"""anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[4]  # matte red: up-regulated (semantic)
DOWN_COLOR = IMPRINT_PALETTE[2]  # blue: down-regulated (semantic)
REST_COLOR = "#6B6A63"  # muted gray anchor: non-significant, the same in both themes

# Constants
GRAY_ALPHA = 0.22  # non-significant mass: pale, so the dense base reads as density
COLOR_ALPHA = 0.85  # status colors: a single colored point outranks a gray one
FC_THRESHOLD = 1.0  # |log2 fold change| cutoff (2-fold)
P_THRESHOLD = 0.05  # significance cutoff on the raw p-value
FONT_TICK = 44  # px; tick labels and the hover text share it

# Columns: set these to your table's column names
LOG2_FC = "Log₂ fold change (fasted vs. fed)"  # role: log2_fold_change
NEG_LOG10_P = "-Log₁₀(p-value)"  # role: neg_log10_pvalue
SITE = "Site"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("phospho_sites.csv")
rng = np.random.default_rng(7)
n_sites = 2400
fold_change = rng.normal(0, 0.3, n_sites)
p_value = rng.uniform(0, 1, n_sites)  # unchanged sites: p spread evenly over 0 to 1
n_up, n_down = 101, 75
for sign, start, count in ((1, 0, n_up), (-1, n_up, n_down)):
    effect = 0.7 + rng.gamma(1.6, 0.75, count)  # |log2 FC| of the responding sites
    stop = start + count
    fold_change[start:stop] = sign * effect
    neg_log = 0.4 + 1.5 * effect + rng.gamma(2.0, 0.4, count) * (0.5 + 0.3 * effect)
    p_value[start:stop] = 10.0**-neg_log
order = rng.permutation(n_sites)
fold_change, p_value = fold_change[order], p_value[order]
codes = [f"PS-{1000 + i}" for i in rng.permutation(n_sites)]
df = pd.DataFrame({SITE: codes, LOG2_FC: fold_change, NEG_LOG10_P: -np.log10(p_value)})

# Plot: reads only df and the constants above
neg_log10_cut = -np.log10(P_THRESHOLD)
is_sig = df[NEG_LOG10_P] > neg_log10_cut
groups = [
    ("Not significant", ~(is_sig & (df[LOG2_FC].abs() > FC_THRESHOLD)), REST_COLOR, GRAY_ALPHA),
    ("Up-regulated", is_sig & (df[LOG2_FC] > FC_THRESHOLD), UP_COLOR, COLOR_ALPHA),
    ("Down-regulated", is_sig & (df[LOG2_FC] < -FC_THRESHOLD), DOWN_COLOR, COLOR_ALPHA),
]

x_lo = float(np.floor(df[LOG2_FC].min() * 1.1))
x_hi = float(np.ceil(df[LOG2_FC].max() * 1.1))
y_hi = float(np.ceil(df[NEG_LOG10_P].max() * 1.03))


def rgba(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


title = "Mouse Liver After Fasting · volcano-basic · python · pygal · anyplot.ai"
GRID = rgba(INK_MUTED, 0.25)  # pale solid grid, the same at zero change
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
    colors=tuple(rgba(color, alpha) for _, _, color, alpha in groups) + (INK, INK, INK),
    title_font_size=66,
    label_font_size=FONT_TICK,
    major_label_font_size=FONT_TICK,
    legend_font_size=FONT_TICK,
    value_font_size=36,
    stroke_width=4,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=LOG2_FC,
    y_title=NEG_LOG10_P,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=36,
    dots_size=9,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    x_label_rotation=0,
    include_x_axis=True,
    include_y_axis=True,
    explicit_size=True,
    truncate_legend=-1,
    margin=30,
    range=(0, y_hi),
    xrange=(x_lo, x_hi),
    css=[
        "file://style.css",
        "file://graph.css",
        # hover text: the title's color, as large as the tick labels
        f"inline:.tooltip text {{ fill: {INK}; font-size: {FONT_TICK}px; }}",
        f"inline:.tooltip .value, .tooltip .label, .tooltip .legend {{ fill: {INK}; font-size: {FONT_TICK}px; }}",
        f"inline:.axis.line {{ stroke: {GRID} !important; }}",
        f"inline:.axis.major.line {{ stroke: {GRID} !important; }}",
        # the three threshold lines stay out of the legend
        "inline:.legends .legend:nth-of-type(n+4) { display: none; }",
    ],
)

for name, mask, _color, _alpha in groups:
    sub = df[mask]
    points = [
        {"value": (float(fc), float(nl)), "label": site}
        for site, fc, nl in zip(sub[SITE], sub[LOG2_FC], sub[NEG_LOG10_P], strict=True)
    ]
    chart.add(name, points, formatter=lambda p: f"log₂ FC {p[0]:.2f}, -log₁₀ p {p[1]:.1f}")

# Threshold lines: dashed, drawn in the ink color so they read through the points
line_style = {"width": 4, "dasharray": "14, 10"}
chart.add(
    f"p = {P_THRESHOLD}",
    [(x_lo, neg_log10_cut), (x_hi, neg_log10_cut)],
    stroke=True,
    show_dots=False,
    stroke_style=line_style,
)
chart.add(
    f"log₂ FC = -{FC_THRESHOLD:g}",
    [(-FC_THRESHOLD, 0.0), (-FC_THRESHOLD, y_hi)],
    stroke=True,
    show_dots=False,
    stroke_style=line_style,
)
chart.add(
    f"log₂ FC = +{FC_THRESHOLD:g}",
    [(FC_THRESHOLD, 0.0), (FC_THRESHOLD, y_hi)],
    stroke=True,
    show_dots=False,
    stroke_style=line_style,
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
