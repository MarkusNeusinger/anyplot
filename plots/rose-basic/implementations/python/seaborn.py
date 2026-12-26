"""anyplot.ai
rose-basic: Basic Rose Chart
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Apply seaborn theme with full adaptive chrome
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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
DAY = "Weekday"  # role: category
VISITS = "Visits"  # role: value

# Data: visits to an invented museum over one week, closed on Mondays; replace with your own
# table, for example df = pd.read_csv("visits.csv")
df = pd.DataFrame(
    {DAY: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], VISITS: [0, 620, 700, 760, 1010, 1490, 1420]}
)

# Plot: reads only df and the constants above
days = df[DAY].tolist()
visits = df[VISITS].to_numpy()

# One wedge per row, the first centered at 12 o'clock, running clockwise
n_categories = len(days)
width = 2 * np.pi / n_categories
angles = np.arange(n_categories) * width

# Create figure with polar projection — canonical square canvas (2400x2400 @ dpi=400)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"})
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Imprint sequential marks ramp with the theme's stops; color depth follows visits
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
bar_colors = imprint_seq(Normalize(vmin=visits.min(), vmax=visits.max())(visits))

# Radial scale from zero; rings every 400 visits, the outermost just inside the limit
ring_step = 400
ring_values = np.arange(ring_step, visits.max() + 1, ring_step)
if visits.max() - ring_values[-1] > ring_step * 0.6:
    ring_values = np.append(ring_values, ring_values[-1] + ring_step)
r_max = ring_values[-1] * 1.04
ax.set_ylim(0, r_max)

# Faint solid rings behind the wedges, no spokes
ax.set_axisbelow(True)
ax.set_yticks(ring_values)
ax.set_yticklabels([])
ax.grid(True, axis="y", alpha=0.2, linestyle="-", linewidth=1.2, color=INK_SOFT)
ax.grid(False, axis="x")
ax.spines["polar"].set_visible(False)

# Wedges: radius proportional to visits; a closed day (zero) has no wedge to draw
open_days = visits > 0
ax.bar(
    angles[open_days],
    visits[open_days],
    width=width,
    bottom=0,
    color=bar_colors[open_days],
    edgecolor=PAGE_BG,
    linewidth=1.5,
    zorder=2,
)

# Start at top (12 o'clock), clockwise; day names clear of the rose
ax.set_theta_offset(np.pi / 2)
ax.set_theta_direction(-1)
ax.set_xticks(angles)
ax.set_xticklabels(days, fontsize=12, fontweight="bold", color=INK)
ax.tick_params(axis="x", pad=14)

# Ring numbers centered on their rings in the empty Monday sector, behind the wedges' reach
for ring in ring_values:
    ax.text(
        0,
        ring,
        f"{ring:,}",
        ha="center",
        va="center",
        fontsize=9,
        color=INK_SOFT,
        zorder=1.5,
        path_effects=[patheffects.withStroke(linewidth=4, foreground=PAGE_BG)],
    )


def luminance(rgb):
    """WCAG relative luminance of an sRGB color."""
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def label_color(rgba):
    """Pick the page ink that contrasts more with a wedge color."""
    lum = luminance(rgba[:3])
    dark, light = luminance(to_rgb("#1A1A17")), luminance(to_rgb("#FAF8F1"))
    return "#1A1A17" if (lum + 0.05) / (dark + 0.05) >= (light + 0.05) / (lum + 0.05) else "#FAF8F1"


# Value labels: whole inside the wedge's end, or just beyond a wedge too short for them
inside_min = r_max * 0.3
for angle, value, color in zip(angles[open_days], visits[open_days], bar_colors[open_days], strict=True):
    if value >= inside_min:
        ax.text(
            angle,
            value - r_max * (0.07 + 0.1 * abs(np.sin(angle))),
            f"{value:,}",
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color=label_color(color),
            zorder=4,
        )
    else:
        ax.text(
            angle,
            value + r_max * 0.06,
            f"{value:,}",
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color=INK,
            zorder=4,
        )

# Title and subtitle
fig.text(
    0.5, 0.975, "rose-basic · python · seaborn · anyplot.ai", ha="center", va="top", fontsize=13, fontweight="bold"
)
fig.text(
    0.5,
    0.935,
    "Museum visits per weekday in one week, closed on Mondays",
    ha="center",
    va="top",
    fontsize=10.5,
    color=INK_SOFT,
)

plt.tight_layout(rect=(0, 0, 1, 0.93))
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
