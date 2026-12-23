""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from scipy.stats import gaussian_kde


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
NEUTRAL = INK  # Imprint neutral anchor: reference line

# Imprint sequential ramp, marks stops: colored points on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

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
        "grid.color": INK,
        "grid.alpha": 0.12,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
DENSITY = "Point density (KDE, share of peak)"

# Columns: set these to your table's column names
BOOKED_RATE = "Booked nightly rate (EUR)"  # role: x
PREDICTED_RATE = "Predicted nightly rate (EUR)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("hotel_rates.csv")
np.random.seed(42)
n_bookings = 4000
booked = np.random.lognormal(mean=np.log(115), sigma=0.42, size=n_bookings)
error = np.random.lognormal(mean=0.0, sigma=0.07, size=n_bookings)
fringe = np.random.rand(n_bookings) < 0.06  # mispriced bookings: events, last-minute deals
error[fringe] = np.random.lognormal(mean=0.0, sigma=0.38, size=fringe.sum())
df = pd.DataFrame({BOOKED_RATE: booked, PREDICTED_RATE: booked * error})

# Plot: reads only df and the constants above
points = df[[BOOKED_RATE, PREDICTED_RATE]].astype(float).dropna()
points[DENSITY] = gaussian_kde(points.to_numpy().T)(points.to_numpy().T)
points[DENSITY] = points[DENSITY] / points[DENSITY].max()
points = points.sort_values(DENSITY)  # densest points drawn last, on top

low = points[[BOOKED_RATE, PREDICTED_RATE]].min().min()
high = points[[BOOKED_RATE, PREDICTED_RATE]].max().max()
pad = (high - low) * 0.03
limits = (low - pad, high + pad)
norm = Normalize(vmin=0, vmax=1)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
ax.plot(limits, limits, color=NEUTRAL, linewidth=1.0, linestyle="--", alpha=0.7, label="1:1 line (perfect prediction)")
sns.scatterplot(
    data=points,
    x=BOOKED_RATE,
    y=PREDICTED_RATE,
    hue=DENSITY,
    palette=imprint_seq,
    hue_norm=norm,
    s=9,
    linewidth=0,
    legend=False,
    ax=ax,
)

cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=imprint_seq), ax=ax, fraction=0.046, pad=0.03)
cbar.set_label(DENSITY, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, length=0)
cbar.outline.set_visible(False)

# Style
ax.set_xlim(limits)
ax.set_ylim(limits)
ax.set_aspect("equal")
ax.set_title("scatter-density · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(BOOKED_RATE, fontsize=10)
ax.set_ylabel(PREDICTED_RATE, fontsize=10)
ax.tick_params(axis="both", labelsize=8, length=0)
ax.grid(True, linewidth=0.6)
sns.despine(ax=ax)
ax.legend(loc="lower right", fontsize=8, frameon=True)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
