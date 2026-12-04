"""anyplot.ai
density-basic: Basic Density Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from matplotlib.collections import EventCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (fields stops): the filled area under the curve is a colored field
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.DataFrame({RESPONSE_TIME: ...})
np.random.seed(42)
cached_responses = np.random.normal(45, 12, 350)  # fast cache-hit requests
db_responses = np.random.normal(140, 25, 150)  # slower database-query requests
response_times = np.concatenate([cached_responses, db_responses])
df = pd.DataFrame({RESPONSE_TIME: response_times[response_times > 0]})

# Plot
values = df[RESPONSE_TIME].dropna().to_numpy()

# KDE with Silverman bandwidth selection
kde = stats.gaussian_kde(values, bw_method="silverman")
x_range = np.linspace(0, values.max() * 1.14, 600)
density = kde(x_range)
top = density.max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# imprint_seq gradient fill clipped to the density curve via a PathPatch
gradient = np.linspace(0, 1, 256).reshape(-1, 1)
ax.imshow(
    gradient,
    extent=[x_range[0], x_range[-1], 0, top],
    aspect="auto",
    cmap=imprint_seq,
    alpha=0.45,
    origin="lower",
    zorder=1,
)
verts = np.column_stack([np.concatenate([x_range, [x_range[-1], x_range[0]]]), np.concatenate([density, [0, 0]])])
codes = [Path.MOVETO] + [Path.LINETO] * (len(verts) - 1)
clip_path = PathPatch(Path(verts, codes), transform=ax.transData, facecolor="none", edgecolor="none")
ax.add_patch(clip_path)
for artist in ax.get_images():
    artist.set_clip_path(clip_path)

# Density curve
ax.plot(x_range, density, linewidth=2.5, color=IMPRINT_PALETTE[0], zorder=3)

# Rug of individual observations, in a band below the zero line
rug = EventCollection(
    values,
    lineoffset=-0.044 * top,
    linelength=0.096 * top,
    linewidth=1.1,
    color=IMPRINT_PALETTE[0],
    alpha=0.55,
    zorder=2,
)
ax.add_collection(rug)

# Style
title = "density-basic · python · matplotlib · anyplot.ai"
title_n = len(title)
title_fontsize = max(8, round(12 * 67 / title_n)) if title_n > 67 else 12

ax.set_xlabel(RESPONSE_TIME, fontsize=10, color=INK)
ax.set_ylabel("Density", fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.xaxis.set_major_formatter(ticker.FormatStrFormatter("%g"))

# Grid and spines
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Axis limits: the bottom margin holds the rug band, so density ticks start at zero
ax.set_xlim(x_range[0], x_range[-1])
ax.set_ylim(bottom=-0.148 * top)
ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins="auto", min_n_ticks=3))
y_low, y_high = ax.get_ylim()
ax.set_yticks([t for t in ax.get_yticks() if 0 <= t <= y_high])
ax.set_ylim(y_low, y_high)

plt.tight_layout()

# Save: no bbox_inches="tight", to keep the exact 3200x1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
