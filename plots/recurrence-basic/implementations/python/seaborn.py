""" anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import ListedColormap
from scipy.integrate import solve_ivp
from scipy.spatial.distance import cdist


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
    },
)

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 5  # embedding delay in samples
# epsilon as a share of the largest pairwise distance
THRESHOLD = "threshold"  # role: threshold

TIME = "time"  # role: time
VALUE = "value"  # role: value

# Data — Lorenz attractor x-component (sigma=10, rho=28, beta=8/3), 500 regular samples
sol = solve_ivp(
    lambda t, s: [10.0 * (s[1] - s[0]), s[0] * (28.0 - s[2]) - s[1], s[0] * s[1] - 8.0 / 3.0 * s[2]],
    [0, 50],
    [1.0, 1.0, 1.0],
    max_step=0.05,
    dense_output=True,
)
t_eval = np.linspace(5, 50, 500)
df = pd.DataFrame({TIME: t_eval, VALUE: sol.sol(t_eval)[0], THRESHOLD: 0.15})

# Plot: time-delay embedding, Euclidean distances, binary threshold
series = df[VALUE].to_numpy()
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.column_stack([series[i * DELAY : i * DELAY + n_embedded] for i in range(EMBEDDING_DIM)])
distances = cdist(embedded, embedded, metric="euclidean")
recurrent = distances <= df[THRESHOLD].iloc[0] * distances.max()

# Square canvas for the symmetric recurrence matrix
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)

# Recurrent pairs in brand green; non-recurrent cells stay on the page
sns.heatmap(
    recurrent.astype(float),
    mask=~recurrent,
    cmap=ListedColormap([IMPRINT_PALETTE[0]]),
    cbar=False,
    square=True,
    xticklabels=False,
    yticklabels=False,
    linewidths=0,
    ax=ax,
    vmin=0,
    vmax=1,
)
ax.invert_yaxis()  # time runs upward, main diagonal rises from the origin

tick_pos = np.linspace(0, n_embedded, 6)
tick_lab = [f"{int(v)}" for v in np.linspace(0, n_embedded - 1, 6)]
ax.set_xticks(tick_pos)
ax.set_xticklabels(tick_lab, fontsize=9, color=INK_SOFT)
ax.set_yticks(tick_pos)
ax.set_yticklabels(tick_lab, fontsize=9, color=INK_SOFT, rotation=0)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(True)
ax.spines["bottom"].set_visible(True)

ax.set_xlabel("Time index (embedding steps)", fontsize=11, color=INK)
ax.set_ylabel("Time index (embedding steps)", fontsize=11, color=INK)
ax.set_title(
    "Lorenz Attractor · recurrence-basic · python · seaborn · anyplot.ai", fontsize=11, fontweight="medium", color=INK
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
