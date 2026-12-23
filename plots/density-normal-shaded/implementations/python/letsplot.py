"""anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_line,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from scipy.stats import norm


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — the single shaded region

LetsPlot.setup_html()

# Constants
RANGE_SIGMAS = 2  # radiocarbon ages are reported with their 2σ range
AXIS_SIGMAS = 4  # the axis spans four standard deviations each side of the mean

# Columns: set these to your table's column names
AGE = "Conventional radiocarbon age (years BP)"  # role: x
DENSITY = "Probability density (per year)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("c14_curve.csv")
mean_age, sd_age = 3250, 40  # an invented charcoal sample from a hearth layer: 3250 ± 40 BP
ages = np.linspace(mean_age - 4 * sd_age, mean_age + 4 * sd_age, 320)
ages = np.sort(np.append(ages, [mean_age - 2 * sd_age, mean_age + 2 * sd_age]))
df = pd.DataFrame({AGE: ages, DENSITY: norm.pdf(ages, mean_age, sd_age)})

# Plot: reads only df and the constants above
curve = df[[AGE, DENSITY]].dropna().sort_values(AGE)
x = curve[AGE].to_numpy(dtype=float)
y = curve[DENSITY].to_numpy(dtype=float)

# The log of a normal density is a parabola: its vertex and curvature give the mean and the sd
a, b, _ = np.polyfit(x - x.mean(), np.log(y), 2)
sigma = np.sqrt(-1 / (2 * a))
mu = x.mean() + b * sigma**2
lower, upper = mu - RANGE_SIGMAS * sigma, mu + RANGE_SIGMAS * sigma
probability = norm.cdf(upper, mu, sigma) - norm.cdf(lower, mu, sigma)

# The fill starts exactly at each cut-off: the curve inside plus its value at both cut-offs
inside = curve[(curve[AGE] > lower) & (curve[AGE] < upper)]
cut_density = np.interp([lower, upper], x, y)
shaded = pd.concat(
    [
        pd.DataFrame({AGE: [lower], DENSITY: [cut_density[0]]}),
        inside,
        pd.DataFrame({AGE: [upper], DENSITY: [cut_density[1]]}),
    ]
)
cuts = pd.DataFrame({AGE: [lower, upper], DENSITY: cut_density})

steps = np.arange(-AXIS_SIGMAS, AXIS_SIGMAS + 1)
breaks = [float(v) for v in mu + steps * sigma]
step_names = ["μ" if k == 0 else f"{k:+d}σ".replace("-", "−") for k in steps]
tick_labels = [f"{age:.0f}\n{name}" for age, name in zip(breaks, step_names, strict=True)]
peak = float(np.nanmax(y))

label = (
    f"{probability:.2%} probability the\nconventional radiocarbon\nage lies within\n"
    f"{lower:.0f}–{upper:.0f} BP (±{RANGE_SIGMAS}σ)"
)
note = pd.DataFrame({AGE: [mu], DENSITY: [peak * 0.3]})

title = "density-normal-shaded · python · letsplot · anyplot.ai"
subtitle = f"Charcoal from a hearth layer, dated {mu:.0f} ± {sigma:.0f} BP: the {RANGE_SIGMAS}σ range is shaded"

plot = (
    ggplot(curve, aes(x=AGE, y=DENSITY))
    + geom_area(data=shaded, fill=BRAND, color=BRAND, alpha=0.55, size=0)
    + geom_segment(
        data=cuts, mapping=aes(x=AGE, xend=AGE, yend=DENSITY), y=0, color=INK_SOFT, size=0.9, linetype="dashed"
    )
    + geom_line(color=INK, size=1.6)
    + geom_text(data=note, mapping=aes(x=AGE, y=DENSITY), label=label, color=INK, size=6.5, fontface="bold")
    + scale_x_continuous(breaks=breaks, labels=tick_labels, limits=[x.min(), x.max()], expand=[0.03, 0])
    + scale_y_continuous(limits=[0, peak * 1.08], expand=[0, 0], format=".3f")
    + labs(title=title, subtitle=subtitle)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        axis_line_x=element_line(color=INK_SOFT, size=0.8),
        axis_line_y=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        plot_title=element_text(color=INK, size=16),
        plot_subtitle=element_text(color=INK_MUTED, size=11),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
