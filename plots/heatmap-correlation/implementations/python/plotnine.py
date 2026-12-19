"""anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-19
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_gradient2,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
# Imprint diverging colormap (imprint_div) — matte-red <-> page background <-> blue
DIV_LOW = "#AE3030"
DIV_HIGH = "#4467A3"
DARK_TEXT = "#1A1A17"
LIGHT_TEXT = "#F0EFE8"


# Cell fill as the scale draws it, so the annotation ink can be judged against the real background
fill_cmap = LinearSegmentedColormap.from_list("imprint_div", [DIV_LOW, PAGE_BG, DIV_HIGH])


def text_color_for(background):
    """Dark ink on light fills, light ink on dark fills (switch at the luminance where both inks contrast equally)."""
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(background))
    return DARK_TEXT if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.18 else LIGHT_TEXT


# Columns: set these to your table's column names
VARIABLES = [
    "US Large Cap",
    "Intl Equity",
    "Small Cap",
    "Bonds",
    "Gold",
    "Real Estate",
    "Oil",
    "Tech Index",
]  # role: variable_
ASSET = "Portfolio Asset"  # role: extra

# Data: replace this block with your own table of observations (one column per variable), for example
# df = pd.read_csv("returns.csv")
# 250 daily returns per asset class, drawn so that equities move together, bonds move against them
# and gold stays close to independent.
rng = np.random.default_rng(42)
target = np.array(
    [
        [1.00, 0.85, 0.72, -0.35, -0.15, 0.42, 0.28, 0.91],
        [0.85, 1.00, 0.68, -0.28, -0.22, 0.38, 0.31, 0.82],
        [0.72, 0.68, 1.00, -0.18, -0.08, 0.52, 0.45, 0.75],
        [-0.35, -0.28, -0.18, 1.00, 0.45, 0.12, -0.25, -0.32],
        [-0.15, -0.22, -0.08, 0.45, 1.00, 0.08, 0.35, -0.18],
        [0.42, 0.38, 0.52, 0.12, 0.08, 1.00, 0.22, 0.48],
        [0.28, 0.31, 0.45, -0.25, 0.35, 0.22, 1.00, 0.32],
        [0.91, 0.82, 0.75, -0.32, -0.18, 0.48, 0.32, 1.00],
    ]
)
returns = rng.standard_normal((250, len(VARIABLES))) @ np.linalg.cholesky(target).T
df = pd.DataFrame(returns * 0.01, columns=VARIABLES)

# Plot: reads only df and the constants above
# Pearson correlation matrix of the observations, then long format, lower triangle only (incl. diagonal)
# to avoid redundancy. The diagonal is trivially 1.00 for every asset, so its fill is masked to a
# neutral tone (still annotated with the real value) — this keeps the two strong-color endpoints
# reserved for genuinely informative relationships.
corr = df.corr()
labels = corr.index.tolist()
rows = []
for i, var1 in enumerate(labels):
    for j, var2 in enumerate(corr.columns):
        if i >= j:
            value = corr.iloc[i, j]
            is_diagonal = i == j
            fill_hex = INK_MUTED if is_diagonal else fill_cmap((value + 1) / 2)
            rows.append(
                {
                    "Var1": var1,
                    "Var2": var2,
                    "Correlation": value,
                    "Correlation_fill": np.nan if is_diagonal else value,
                    "text_color": text_color_for(fill_hex),
                    "is_strong": (not is_diagonal) and abs(value) >= 0.7,
                }
            )

long_df = pd.DataFrame(rows)
long_df["Var1"] = pd.Categorical(long_df["Var1"], categories=labels, ordered=True)
long_df["Var2"] = pd.Categorical(long_df["Var2"], categories=corr.columns.tolist(), ordered=True)

# Strong relationships (|r| >= 0.7) get a bolder outline — a lightweight,
# distinctive cue that draws the eye to the correlations worth acting on.
strong_df = long_df[long_df["is_strong"]]

plot = (
    ggplot(long_df, aes(x="Var2", y="Var1"))
    + geom_tile(aes(fill="Correlation_fill"), color=INK_SOFT, size=0.5)
    + geom_tile(data=strong_df, mapping=aes(x="Var2", y="Var1"), fill=None, color=INK, size=1.6, width=1, height=1)
    + geom_text(aes(label="Correlation", color="text_color"), format_string="{:.2f}", size=8)
    + scale_fill_gradient2(
        low=DIV_LOW,
        mid=PAGE_BG,
        high=DIV_HIGH,
        midpoint=0,
        limits=(-1, 1),
        na_value=INK_MUTED,
        name="Correlation\nCoefficient",
    )
    + scale_color_identity()
    + coord_fixed(ratio=1)
    + labs(title="heatmap-correlation · python · plotnine · anyplot.ai", x=ASSET, y=ASSET)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),  # 6x6 at 400 DPI = 2400x2400 px
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        plot_title=element_text(size=13, color=INK, ha="center", weight="bold"),
        axis_title_x=element_text(size=11, color=INK),
        axis_title_y=element_text(size=11, color=INK),
        axis_text_x=element_text(size=9, color=INK_SOFT, rotation=45, ha="right"),
        axis_text_y=element_text(size=9, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        legend_background=element_rect(fill=PAGE_BG, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=9, color=INK_SOFT),
    )
)

# Save at 400 DPI for 2400x2400 pixel output
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
