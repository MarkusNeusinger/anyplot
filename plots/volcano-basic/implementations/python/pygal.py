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
GRID = "#E6E3D6" if THEME == "light" else "#34332E"  # pale solid grid, the same at every tick

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[4]  # matte red: up-regulated (semantic)
DOWN_COLOR = IMPRINT_PALETTE[2]  # blue: down-regulated (semantic)
REST_COLOR = INK_MUTED  # muted anchor: non-significant

# Constants
LEGEND_ALPHA = 0.65  # legend swatches stay clearly visible
POINT_ALPHA = {"Not significant": 0.25, "Up-regulated": 0.75, "Down-regulated": 0.75}  # gray paler than colored
FC_THRESHOLD = 1.0  # |log2 fold change| cutoff (2-fold)
P_THRESHOLD = 0.05  # significance cutoff on the raw p-value

# Columns: set these to your table's column names
LOG2_FC = "Log₂ fold change (fasted vs. fed)"  # role: log2_fold_change
NEG_LOG10_P = "-Log₁₀(p-value)"  # role: neg_log10_pvalue
SITE = "Phosphosite"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("phosphosites.csv")
rng = np.random.default_rng(11)
n_sites, n_up, n_down = 2400, 180, 130  # responsive sites; about 100 and 70 of them pass both cutoffs
n_flat = n_sites - n_up - n_down
fc_flat = rng.normal(0, 0.3, n_flat)
p_flat = rng.uniform(0, 1, n_flat)  # unchanged sites: p-values spread evenly
fc_arms, p_arms = [], []
for n, sign in ((n_up, 1), (n_down, -1)):
    size = 0.55 + rng.gamma(1.6, 0.42, n)  # effect size
    fc_arms.append(sign * size)
    p_arms.append(10 ** -(1.7 * size**1.6 * rng.lognormal(0, 0.15, n)))  # significance grows with the change
fold_change = np.concatenate([fc_flat, *fc_arms])
p_value = np.concatenate([p_flat, *p_arms])
codes = rng.permutation(n_sites) + 1000
df = pd.DataFrame({SITE: [f"PS-{c}" for c in codes], LOG2_FC: fold_change, NEG_LOG10_P: -np.log10(p_value)})

# Plot: reads only df and the constants above
neg_log10_cut = -np.log10(P_THRESHOLD)
is_sig = df[NEG_LOG10_P] > neg_log10_cut
groups = [
    ("Not significant", ~(is_sig & (df[LOG2_FC].abs() > FC_THRESHOLD)), REST_COLOR),
    ("Up-regulated", is_sig & (df[LOG2_FC] > FC_THRESHOLD), UP_COLOR),
    ("Down-regulated", is_sig & (df[LOG2_FC] < -FC_THRESHOLD), DOWN_COLOR),
]

x_lo = float(np.floor(df[LOG2_FC].min() * 1.1))
x_hi = float(np.ceil(df[LOG2_FC].max() * 1.1))
y_hi = float(np.ceil(df[NEG_LOG10_P].max() * 1.1))


def rgba(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


title = "Mouse Liver After Fasting · volcano-basic · python · pygal · anyplot.ai"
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
    colors=tuple(rgba(c, LEGEND_ALPHA) for _, _, c in groups) + (INK, INK, INK),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    tooltip_font_size=44,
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
    dots_size=7,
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
        f"inline:.axis .line {{ stroke: {GRID} !important; }}",  # no stronger line at zero change
        f"inline:.tooltip text {{ fill: {INK}; }}",
        f"inline:.tooltip rect {{ fill: {PAGE_BG}; stroke: {INK}; }}",
        # the three threshold lines are not part of the legend
        "inline:.legends .legend:nth-child(n+4) { display: none; }",
    ],
)

for name, mask, color in groups:
    sub = df[mask]
    points = [
        {
            "value": (float(fc), float(nl)),
            "label": f"{site}: log₂ FC {fc:.2f}, -log₁₀ p {nl:.2f}",
            "color": rgba(color, POINT_ALPHA[name]),
        }
        for site, fc, nl in zip(sub[SITE], sub[LOG2_FC], sub[NEG_LOG10_P], strict=True)
    ]
    chart.add(name, points, formatter=lambda p: "")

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
