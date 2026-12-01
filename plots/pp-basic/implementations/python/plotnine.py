""" anyplot.ai
pp-basic: Probability-Probability (P-P) Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme-adaptive chrome (Imprint palette + tokens)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (brand green is the single series here)
BRAND = "#009E73"

# Constants
KS_FACTOR = 1.36  # 95% Kolmogorov-Smirnov critical value factor

# Column constants
OBSERVED = "Tensile strength (MPa)"  # role: observed
DISTRIBUTION = "Reference distribution"  # role: theoretical_distribution
THEORETICAL = "Theoretical cumulative probability (Normal CDF)"  # role: extra
EMPIRICAL = "Empirical cumulative probability"  # role: extra
LOWER = "Envelope lower"  # role: extra
UPPER = "Envelope upper"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("rods.csv")
# Quality control: tensile strength of steel rods (MPa). A mixture reflects a
# manufacturing process with occasional batch variation, which produces a clear
# S-shaped departure from the normal reference.
np.random.seed(42)
main_batch = np.random.normal(loc=520, scale=35, size=160)
variant_batch = np.random.normal(loc=580, scale=20, size=40)
df = pd.DataFrame({OBSERVED: np.concatenate([main_batch, variant_batch]), DISTRIBUTION: "normal"})

# Plot
n = len(df)
sorted_data = np.sort(df[OBSERVED].to_numpy())
mu, sigma = sorted_data.mean(), sorted_data.std()
pp = pd.DataFrame(
    {
        THEORETICAL: stats.norm.cdf(sorted_data, loc=mu, scale=sigma),
        EMPIRICAL: np.arange(1, n + 1) / (n + 1),  # plotting position i/(n+1)
    }
)

# Approximate 95% pointwise envelope around the diagonal (Kolmogorov-Smirnov)
ks_band = KS_FACTOR / np.sqrt(n)
grid = np.linspace(0, 1, 300)
envelope = pd.DataFrame(
    {THEORETICAL: grid, UPPER: np.minimum(grid + ks_band, 1.0), LOWER: np.maximum(grid - ks_band, 0.0)}
)

plot = (
    ggplot()
    + geom_ribbon(aes(x=THEORETICAL, ymin=LOWER, ymax=UPPER), data=envelope, fill=INK_MUTED, alpha=0.12)
    + geom_line(aes(x=THEORETICAL, y=THEORETICAL), data=envelope, color=INK_MUTED, size=0.8, linetype="dashed")
    + geom_point(aes(x=THEORETICAL, y=EMPIRICAL), data=pp, color=BRAND, size=2.8, alpha=0.85, stroke=0)
    + labs(
        x="Theoretical Cumulative Probability (Normal CDF)",
        y="Empirical Cumulative Probability",
        title="pp-basic · python · plotnine · anyplot.ai",
    )
    + scale_x_continuous(limits=(0, 1), breaks=np.arange(0, 1.1, 0.2))
    + scale_y_continuous(limits=(0, 1), breaks=np.arange(0, 1.1, 0.2))
    + coord_fixed(ratio=1)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=7),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save (square 2400x2400 — preserves the diagonal's visual meaning)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
