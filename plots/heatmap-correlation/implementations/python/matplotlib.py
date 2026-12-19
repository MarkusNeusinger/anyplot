""" anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-19
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
EMPHASIS_POS = "#009E73"  # Imprint palette position 1 — strong positive correlation
EMPHASIS_NEG = "#AE3030"  # Imprint palette position 5 — strong negative correlation

# Constants
STRONG = 0.75  # |r| above this gets an outlined cell

# Columns: set these to your table's column names (one numeric column per variable)
VARIABLES = [
    "Temperature",
    "Humidity",
    "Wind Speed",
    "Precipitation",
    "Air Pressure",
    "Solar Radiation",
    "UV Index",
    "Cloud Cover",
]  # role: variable_

# Data: weather-station observations; replace with your own table, for example df = pd.read_csv("weather.csv")
rng = np.random.default_rng(42)
n_obs = 240
sun, front, high, wind = rng.normal(size=(4, n_obs))
noise = rng.normal(size=(len(VARIABLES), n_obs))
df = pd.DataFrame(
    {
        "Temperature": 0.9 * sun - 0.3 * high + 0.1 * front + 0.35 * noise[0],
        "Humidity": 0.55 * front - 0.7 * sun - 0.1 * high + 0.35 * noise[1],
        "Wind Speed": 0.8 * wind + 0.3 * front + 0.5 * noise[2],
        "Precipitation": 0.8 * front - 0.2 * sun - 0.3 * high + 0.2 * wind + 0.45 * noise[3],
        "Air Pressure": 0.7 * high - 0.35 * front - 0.2 * wind + 0.4 * noise[4],
        "Solar Radiation": 0.9 * sun - 0.3 * front + 0.3 * noise[5],
        "UV Index": 0.85 * sun - 0.2 * front + 0.1 * high + 0.4 * noise[6],
        "Cloud Cover": -0.5 * sun + 0.7 * front + 0.4 * noise[7],
    }
)

# Plot
corr = df[VARIABLES].corr()
variables = list(corr.columns)
n_vars = len(variables)
correlation_matrix = corr.to_numpy()

# Mask the upper triangle so each pair is shown once
mask = np.triu(np.ones_like(correlation_matrix, dtype=bool), k=1)
masked_corr = np.where(mask, np.nan, correlation_matrix)

# Imprint diverging colormap — matte-red (negative) through the theme midpoint to blue (positive)
midpoint = PAGE_BG
imprint_div = LinearSegmentedColormap.from_list("imprint_div", ["#AE3030", midpoint, "#4467A3"])

# Plot — square canvas for this symmetric matrix (see default-style-guide.md "Dimensions")
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG, layout="constrained")
ax.set_facecolor(PAGE_BG)

im = ax.imshow(masked_corr, cmap=imprint_div, vmin=-1, vmax=1, aspect="equal")

# Subtle cell-boundary grid
ax.set_xticks(np.arange(n_vars) - 0.5, minor=True)
ax.set_yticks(np.arange(n_vars) - 0.5, minor=True)
ax.grid(which="minor", color=INK_MUTED, linestyle="-", linewidth=0.6, alpha=0.25)
ax.tick_params(which="minor", bottom=False, left=False)

# Colorbar, fixed to the full correlation range
cbar = ax.figure.colorbar(im, ax=ax, shrink=0.74, pad=0.03)
cbar.ax.set_ylabel("Correlation Coefficient", fontsize=10, labelpad=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_visible(False)

# Ticks and axis labels
ax.set_xticks(np.arange(n_vars))
ax.set_yticks(np.arange(n_vars))
ax.set_xticklabels(variables, fontsize=9, rotation=45, ha="right", rotation_mode="anchor", color=INK_SOFT)
ax.set_yticklabels(variables, fontsize=9, color=INK_SOFT)
ax.tick_params(which="major", bottom=False, left=False)

ax.set_xlabel("Weather Variables", fontsize=10, labelpad=12, color=INK)
ax.set_ylabel("Weather Variables", fontsize=10, labelpad=12, color=INK)

# Emphasis borders on strong correlations — solid for positive, dashed for negative,
# so the sign reads even without checking the colorbar
for i in range(n_vars):
    for j in range(n_vars):
        if not mask[i, j] and i != j and abs(correlation_matrix[i, j]) > STRONG:
            positive = correlation_matrix[i, j] > 0
            if not positive:
                # Page-colored halo under the dashes so they separate from the red cell fill
                ax.add_patch(
                    Rectangle((j - 0.45, i - 0.45), 0.9, 0.9, linewidth=3.4, edgecolor=PAGE_BG, facecolor="none")
                )
            rect = Rectangle(
                (j - 0.45, i - 0.45),
                0.9,
                0.9,
                linewidth=1.8,
                edgecolor=EMPHASIS_POS if positive else EMPHASIS_NEG,
                facecolor="none",
                linestyle="-" if positive else "--",
                alpha=1.0 if not positive else 0.85,
            )
            ax.add_patch(rect)

# Cell annotations — text color follows the actual cell luminance so it stays
# legible against both saturated correlation colors and the near-neutral midpoint
for i in range(n_vars):
    for j in range(n_vars):
        if not mask[i, j]:
            value = correlation_matrix[i, j]
            r, g, b, _ = imprint_div((value + 1) / 2)
            luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
            text_color = "white" if luminance < 0.55 else INK_SOFT
            ax.text(j, i, f"{value:.2f}", ha="center", va="center", color=text_color, fontsize=9, fontweight="bold")

# Title on the full figure (not just the heatmap axes) so it stays centered over
# the colorbar too — the square canvas is narrower than the landscape default,
# so the mandated title needs a smaller fontsize than the 12pt landscape baseline
# to stay clear of the colorbar's top tick label.
fig.suptitle(
    "heatmap-correlation · python · matplotlib · anyplot.ai", fontsize=11, y=0.97, fontweight="medium", color=INK
)

# Caption explaining the outlined cells
fig.legend(
    handles=[
        Line2D([0], [0], color=EMPHASIS_POS, lw=1.8, label=f"Positive, r > {STRONG}"),
        Line2D([0], [0], color=EMPHASIS_NEG, lw=1.8, ls="--", label=f"Negative, r < -{STRONG}"),
    ],
    loc="outside lower center",
    ncol=2,
    fontsize=8,
    frameon=False,
    labelcolor=INK_SOFT,
)

for spine in ax.spines.values():
    spine.set_visible(False)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
