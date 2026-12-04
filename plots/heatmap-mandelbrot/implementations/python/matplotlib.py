"""anyplot.ai
heatmap-mandelbrot: Mandelbrot Set Fractal Visualization
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, PowerNorm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential colormap for fields (single-polarity, theme-specific stops)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
cmap = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
# interior of the set: one solid color, apart from the exterior and from the dark fringe on each theme
cmap.set_bad(color=INK_MUTED if THEME == "light" else "#000000")

# Data — compute Mandelbrot escape iterations on the complex plane
x_min, x_max = -2.5, 1.0
y_min, y_max = -1.25, 1.25
width_px, height_px = 1200, 860
max_iterations = 200
bailout = 256  # large escape radius keeps the smooth count continuous across the exterior

real = np.linspace(x_min, x_max, width_px)
imag = np.linspace(y_min, y_max, height_px)
real_grid, imag_grid = np.meshgrid(real, imag)
c = real_grid + 1j * imag_grid

z = np.zeros_like(c)
iterations = np.zeros(c.shape, dtype=float)
mask = np.ones(c.shape, dtype=bool)

for i in range(max_iterations):
    z[mask] = z[mask] ** 2 + c[mask]
    escaped = mask & (np.abs(z) > bailout)
    # Smooth coloring: fractional escape count eliminates discrete banding
    iterations[escaped] = i + 1 - np.log2(np.log(np.abs(z[escaped])) / np.log(bailout))
    mask[escaped] = False

# Points inside the set get NaN so cmap.set_bad() renders them dark
iterations[mask] = np.nan

# Plot — landscape canvas fits the 3.5 x 2.5 complex-plane window
# PowerNorm(gamma=0.4) spreads the low end, revealing more boundary detail
norm = PowerNorm(gamma=0.4, vmin=np.nanmin(iterations), vmax=np.nanmax(iterations))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

img = ax.imshow(
    iterations,
    extent=[x_min, x_max, y_min, y_max],
    origin="lower",
    cmap=cmap,
    norm=norm,
    aspect="equal",
    interpolation="bilinear",
)

# Subtle contour lines at escape boundaries add depth without cluttering the fractal
iterations_clean = np.where(np.isnan(iterations), 0, iterations)
ax.contour(
    iterations_clean,
    levels=np.nanmax(iterations) * np.array([0.03, 0.08, 0.18, 0.35, 0.6]),
    extent=[x_min, x_max, y_min, y_max],
    colors=INK_SOFT,
    linewidths=0.3,
    alpha=0.15,
    origin="lower",
)

# Colorbar
cbar = fig.colorbar(img, ax=ax, fraction=0.035, pad=0.02)
cbar.set_ticks([t for t in (5, 10, 25, 50, 100, 150, 200) if norm.vmin <= t <= norm.vmax])
cbar.set_label("Escape Iterations", fontsize=10, color=INK_SOFT)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Style — simplified axis labels remove redundancy (Re(c) not "Real Part Re(c)")
title = "heatmap-mandelbrot · python · matplotlib · anyplot.ai"
ax.set_xlabel(r"$\mathrm{Re}(c)$", fontsize=10, color=INK)
ax.set_ylabel(r"$\mathrm{Im}(c)$", fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

for spine in ax.spines.values():
    spine.set_visible(False)

fig.subplots_adjust(left=0.1, right=0.84, top=0.9, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
