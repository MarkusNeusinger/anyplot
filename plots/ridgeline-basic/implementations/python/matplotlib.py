""" anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (full list, canonical order); ordered months use the sequential ramp below
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (stops per theme)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
OVERLAP = 0.6  # share of each ridge's baseline spacing covered by the next ridge
DENSITY_SCALE = 2.5

MONTH = "Month"  # role: group
TEMPERATURE = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
rng = np.random.default_rng(42)
month_names = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
mean_temps = [2, 4, 8, 14, 18, 22, 25, 24, 20, 14, 8, 4]
spreads = [4 if i in [3, 4, 9, 10] else 3 for i in range(len(month_names))]
df = pd.DataFrame(
    {
        MONTH: np.repeat(month_names, 150),
        TEMPERATURE: np.concatenate([rng.normal(m, s, 150) for m, s in zip(mean_temps, spreads, strict=True)]),
    }
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

groups = list(df.groupby(MONTH, sort=False))
n_groups = len(groups)
x_min, x_max = df[TEMPERATURE].min() - 2, df[TEMPERATURE].max() + 2
x_range = np.linspace(x_min, x_max, 500)

# Ordered months run through the Imprint marks ramp, first month at the low end
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
colors = imprint_seq(np.linspace(0, 1, n_groups))

# Draw the last month first so each earlier (higher) ridge sits in front of the one behind it
for i, (_, rows) in enumerate(reversed(groups)):
    y_offset = i * (1 - OVERLAP)
    density = stats.gaussian_kde(rows[TEMPERATURE].dropna())(x_range) * DENSITY_SCALE

    ax.fill_between(
        x_range,
        y_offset,
        y_offset + density,
        alpha=0.8,
        color=colors[n_groups - 1 - i],
        edgecolor=PAGE_BG,
        linewidth=1.5,
    )
    ax.plot(x_range, np.full_like(x_range, y_offset), color=INK_SOFT, linewidth=0.5, alpha=0.3)

# Group labels at each ridge baseline
ax.set_yticks([(n_groups - 1 - i) * (1 - OVERLAP) for i in range(n_groups)])
ax.set_yticklabels([month for month, _ in groups], fontsize=8, color=INK_SOFT)

# Style
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_title("ridgeline-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.set_xlim(x_min, x_max)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

ax.grid(True, axis="x", alpha=0.15, color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
