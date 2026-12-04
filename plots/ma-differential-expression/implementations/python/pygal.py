""" anyplot.ai
ma-differential-expression: MA Plot for Differential Expression
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import os
import sys


# Remove this file's directory from sys.path so `import pygal` resolves to the
# installed package, not this script (which shares the same name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402
from statsmodels.nonparametric.smoothers_lowess import lowess  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]  # semantic exception: upregulated = green (gain)
DOWN_COLOR = IMPRINT_PALETTE[4]  # semantic exception: downregulated = matte red (loss)

# Constants
P_THRESHOLD = 0.05  # significance cut-off on the adjusted p-value
FC_THRESHOLD = 1.0  # two-fold change on the log2 scale
N_TOP = 10  # genes with the smallest p-values that are drawn larger

# Columns: set these to your table's column names
GENE = "Gene"  # role: gene_name
MEAN_EXPRESSION = "Mean Expression (A)"  # role: mean_expression
LOG_FOLD_CHANGE = "Log₂ Fold Change (M)"  # role: log_fold_change
P_VALUE = "Adjusted p-value"  # role: extra
SIGNIFICANT = "Significant"  # role: significant

# Data: replace this block with your own table, for example df = pd.read_csv("deseq2_results.csv")
rng = np.random.default_rng(42)
n_genes = 15000
mean_expression = rng.exponential(scale=3, size=n_genes) + 1
log_fold_change = rng.normal(0, 0.3, n_genes)

# Truly differentially expressed genes: about 8% up, 7% down
up_idx = rng.choice(n_genes, 1200, replace=False)
down_idx = rng.choice(np.setdiff1d(np.arange(n_genes), up_idx), 1050, replace=False)
log_fold_change[up_idx] = rng.normal(2.5, 0.8, up_idx.size)
log_fold_change[down_idx] = rng.normal(-2.2, 0.7, down_idx.size)

# Small p-values for the DE genes, uniform noise for the rest
p_values = rng.uniform(0.01, 1.0, n_genes)
p_values[up_idx] = 10 ** (-rng.uniform(2, 10, up_idx.size))
p_values[down_idx] = 10 ** (-rng.uniform(2, 10, down_idx.size))

df = pd.DataFrame(
    {
        GENE: [f"Gene{i + 1:05d}" for i in range(n_genes)],
        MEAN_EXPRESSION: mean_expression,
        LOG_FOLD_CHANGE: log_fold_change,
        P_VALUE: p_values,
        SIGNIFICANT: p_values < P_THRESHOLD,
    }
)

# Plot: reads only df and the constants above
top = df.nsmallest(N_TOP, P_VALUE)
rest = df.drop(top.index)
nonsig = rest[~rest[SIGNIFICANT]]
up = rest[rest[SIGNIFICANT] & (rest[LOG_FOLD_CHANGE] > 0)]
down = rest[rest[SIGNIFICANT] & (rest[LOG_FOLD_CHANGE] <= 0)]


def to_points(genes, star=""):
    """pygal points with a hover label naming the gene and its statistics."""
    return [
        {"value": (round(float(a), 3), round(float(m), 3)), "label": f"{star}{g} | A={a:.1f}, M={m:.2f}, p={p:.2e}"}
        for g, a, m, p in zip(genes[GENE], genes[MEAN_EXPRESSION], genes[LOG_FOLD_CHANGE], genes[P_VALUE], strict=True)
    ]


# LOESS trend of M against A, evaluated on an even grid across the expression range
x_min = float(df[MEAN_EXPRESSION].min())
x_max = float(df[MEAN_EXPRESSION].max())
fit = lowess(df[LOG_FOLD_CHANGE], df[MEAN_EXPRESSION], frac=0.3, delta=0.005 * (x_max - x_min), return_sorted=True)
grid = np.linspace(x_min, x_max, 120)
trend = list(zip(grid.round(3).tolist(), np.interp(grid, fit[:, 0], fit[:, 1]).round(3).tolist(), strict=True))

# Style: the Imprint palette and theme-adaptive chrome
series_colors = [
    INK_MUTED,  # non-significant: muted background layer
    UP_COLOR,
    DOWN_COLOR,
    IMPRINT_PALETTE[2],  # top genes
    INK,  # M = 0 reference
    INK_SOFT,  # +threshold
    INK_SOFT,  # -threshold
    IMPRINT_PALETTE[1],  # LOESS
]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    dot_opacity="0.3",  # transparency on the points so dense bands read as density
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="ma-differential-expression · python · pygal · anyplot.ai",
    x_title=MEAN_EXPRESSION,
    y_title=LOG_FOLD_CHANGE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=24,
    dots_size=5,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    truncate_legend=-1,
    print_values=False,
    js=[],
    x_label_rotation=0,
    margin_bottom=110,
    xrange=(x_min, x_max),
    # the top genes keep full opacity; the other dots stay translucent
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.serie-3 .dot{fill-opacity:1 !important;stroke-opacity:1 !important}",
        "inline:.serie-4 .line{stroke-width:5px !important}",
        "inline:.serie-5 .line,.serie-6 .line{stroke-width:4px !important}",
        "inline:.serie-7 .line{stroke-width:8px !important}",
    ],
)

chart.add("Not significant", to_points(nonsig), dots_size=3)
chart.add(f"Upregulated (p<{P_THRESHOLD})", to_points(up), dots_size=10)
chart.add(f"Downregulated (p<{P_THRESHOLD})", to_points(down), dots_size=5)
chart.add(f"Top {N_TOP} DE genes", to_points(top, star="★ "), dots_size=14)
chart.add("M = 0", [(x_min, 0), (x_max, 0)], stroke=True, show_dots=False, stroke_style={"width": 5})
chart.add(
    f"+{FC_THRESHOLD:g} (2-fold)",
    [(x_min, FC_THRESHOLD), (x_max, FC_THRESHOLD)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 4, "dasharray": "14, 8"},
)
chart.add(
    f"−{FC_THRESHOLD:g} (2-fold)",
    [(x_min, -FC_THRESHOLD), (x_max, -FC_THRESHOLD)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 4, "dasharray": "14, 8"},
)
chart.add("LOESS trend", trend, stroke=True, show_dots=False, stroke_style={"width": 11})

# Save
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
chart.render_to_png(f"plot-{THEME}.png")
