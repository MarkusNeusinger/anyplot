""" anyplot.ai
andrews-curves: Andrews Curves for Multivariate Data
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_line,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    theme,
    theme_minimal,
)
from sklearn.datasets import load_iris
from sklearn.preprocessing import StandardScaler


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_SAMPLES = 100  # points per curve along t
T_RANGE = (-np.pi, np.pi)  # one full period of the Fourier basis

# Columns: set these to your table's column names
VARIABLES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: variable_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=VARIABLES)
df[SPECIES] = iris.target_names[iris.target]

# Plot: reads only df and the constants above
T = "t (radians)"
VALUE = "Andrews curve value"
OBSERVATION = "Observation"

# Normalize so no single variable dominates, then evaluate the Fourier series for every row
X = StandardScaler().fit_transform(df[VARIABLES])
t = np.linspace(*T_RANGE, N_SAMPLES)
curves = np.tile(X[:, [0]] / np.sqrt(2), (1, N_SAMPLES))
for i in range(1, X.shape[1]):
    # x2*sin(t) + x3*cos(t) + x4*sin(2t) + x5*cos(2t) + ...
    harmonic = i // 2 + 1 if i % 2 == 1 else i // 2
    basis = np.sin(harmonic * t) if i % 2 == 1 else np.cos(harmonic * t)
    curves = curves + X[:, [i]] * basis

curve_df = pd.DataFrame(
    {
        T: np.tile(t, len(df)),
        VALUE: curves.ravel(),
        SPECIES: np.repeat(df[SPECIES].to_numpy(), N_SAMPLES),
        OBSERVATION: np.repeat(np.arange(len(df)), N_SAMPLES),
    }
)
groups = df[SPECIES].unique().tolist()

# Theme-adaptive styling
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(size=12, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
)

plot = (
    ggplot(curve_df, aes(x=T, y=VALUE, color=SPECIES, group=OBSERVATION))
    + geom_line(alpha=0.4, size=0.5)
    + labs(title="andrews-curves · python · plotnine · anyplot.ai")
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + guides(color=guide_legend(override_aes={"alpha": 1, "size": 1.2}))
    + theme_minimal()
    + anyplot_theme
    + theme(figure_size=(8, 4.5))
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
