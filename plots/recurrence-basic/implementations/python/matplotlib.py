""" anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from scipy.integrate import solve_ivp
from scipy.spatial.distance import cdist


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 5  # embedding delay in samples
THRESHOLD_PERCENTILE = 15  # epsilon as a percentile of all pairwise distances

# Column names
TIME = "Time index"  # role: time
VALUE = "Lorenz x-component"  # role: value
THRESHOLD = "Threshold (epsilon)"  # role: threshold

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
sol = solve_ivp(
    lambda t, s: [10.0 * (s[1] - s[0]), s[0] * (28.0 - s[2]) - s[1], s[0] * s[1] - (8.0 / 3.0) * s[2]],
    [0, 50],
    [1.0, 1.0, 1.0],
    t_eval=np.linspace(0, 50, 5000),
    max_step=0.01,
)
df = pd.DataFrame({TIME: np.arange(500), VALUE: sol.y[0][::10]})

# Plot
# Time-delay embedding (Takens' theorem)
signal = df[VALUE].to_numpy()
n_embedded = len(signal) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.column_stack([signal[i * DELAY : i * DELAY + n_embedded] for i in range(EMBEDDING_DIM)])

# Euclidean distance matrix and binary threshold
distance_matrix = cdist(embedded, embedded, metric="euclidean")
epsilon = np.percentile(distance_matrix, THRESHOLD_PERCENTILE)
recurrence_matrix = (distance_matrix <= epsilon).astype(int)

# Square canvas for the symmetric matrix (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Binary colormap: PAGE_BG for non-recurrent, Imprint brand green for recurrent
cmap = ListedColormap([PAGE_BG, BRAND])
norm = BoundaryNorm([0, 0.5, 1], cmap.N)
ax.imshow(recurrence_matrix, cmap=cmap, norm=norm, origin="lower", interpolation="none", aspect="equal")

# Axis labels and ticks
ax.set_xlabel(TIME, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(TIME, fontsize=10, color=INK, labelpad=8)
ax.xaxis.set_major_locator(ticker.MultipleLocator(100))
ax.yaxis.set_major_locator(ticker.MultipleLocator(100))
ax.xaxis.set_minor_locator(ticker.MultipleLocator(50))
ax.yaxis.set_minor_locator(ticker.MultipleLocator(50))
ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{int(x)}"))
ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{int(x)}"))
ax.tick_params(axis="both", which="major", labelsize=8, length=5, width=1.0, colors=INK_SOFT)
ax.tick_params(axis="both", which="minor", length=3, width=0.6, colors=INK_SOFT)

for spine in ax.spines.values():
    spine.set_color(INK_SOFT)
    spine.set_linewidth(0.8)

# Titles — suptitle for mandatory format, subtitle for embedding context
fig.suptitle("recurrence-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.96)
ax.set_title(
    f"{VALUE}  |  dim={EMBEDDING_DIM}, τ={DELAY}, ε=percentile({THRESHOLD_PERCENTILE}%)",
    fontsize=9,
    color=INK_MUTED,
    style="italic",
    pad=10,
)

# Save — figsize=(6,6) dpi=400 → exact 2400×2400 px; no bbox_inches='tight'
fig.subplots_adjust(left=0.13, right=0.95, bottom=0.1, top=0.88)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
