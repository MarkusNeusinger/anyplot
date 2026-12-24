""" anyplot.ai
line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per rider in order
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
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
WINDOW_X_SHARE = (0.80, 1.00)  # the magnified window on x, as shares of the x range: the final fifth
WINDOW_Y_PAD = 0.12  # room above and below the lines inside the window, as a share of their spread
INSET_BOUNDS = (0.47, 0.07, 0.44, 0.46)  # inset position in main-axes fractions: left, bottom, width, height

# Columns: set these to your table's column names
DISTANCE = "Distance ridden (km)"  # role: x
AVG_SPEED = "Average speed so far (km/h)"  # role: y
RIDER = "Rider"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("gran_fondo.csv")
np.random.seed(42)
km = np.arange(0.25, 100.01, 0.25)
grade = np.where((km > 30) & (km <= 42), 0.055, 0.0) - np.where((km > 42) & (km <= 50), 0.06, 0.0)
grade = grade + 0.012 * np.sin(km / 3.1)
riders = {
    # name: (flat speed km/h, climbing penalty per unit grade, late-race fade)
    "Lena Hartmann": (31.2, 7.0, 0.020),
    "Marco Bellini": (31.8, 9.5, 0.035),
    "Sofie Lindqvist": (30.6, 5.2, 0.000),
}
frames = []
for name, (flat, climb_cost, fade) in riders.items():
    fatigue = 1 - fade * np.clip((km - 60) / 40, 0, None)
    speed = flat * np.exp(-climb_cost * grade) * fatigue + np.random.normal(0, 1.4, km.size)
    hours = np.cumsum(0.25 / speed)
    frames.append(pd.DataFrame({DISTANCE: km, AVG_SPEED: km / hours, RIDER: name}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
riders_order = list(dict.fromkeys(df[RIDER]))
palette = IMPRINT_PALETTE[: len(riders_order)]
x_min, x_max = df[DISTANCE].min(), df[DISTANCE].max()
x_span = x_max - x_min
win_x = (x_min + WINDOW_X_SHARE[0] * x_span, x_min + WINDOW_X_SHARE[1] * x_span)
in_window = df[DISTANCE].between(*win_x)
y_lo_win, y_hi_win = df.loc[in_window, AVG_SPEED].min(), df.loc[in_window, AVG_SPEED].max()
y_pad = WINDOW_Y_PAD * (y_hi_win - y_lo_win)
win_y = (y_lo_win - y_pad, y_hi_win + y_pad)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.lineplot(data=df, x=DISTANCE, y=AVG_SPEED, hue=RIDER, hue_order=riders_order, palette=palette, linewidth=2.2, ax=ax)

# Extend the main y range downward so the inset sits in empty room below the lines
settled = df[df[DISTANCE] >= x_min + 0.1 * x_span]
y_data_lo, y_data_hi = settled[AVG_SPEED].min(), settled[AVG_SPEED].max()
y_data_span = y_data_hi - y_data_lo
inset_top = INSET_BOUNDS[1] + INSET_BOUNDS[3]
main_lo = y_data_lo - y_data_span * (inset_top + 0.06) / (1 - inset_top - 0.10)
main_hi = y_data_hi + 0.06 * y_data_span
ax.set_ylim(main_lo, main_hi)
ax.set_xlim(x_min - 0.01 * x_span, x_max + 0.04 * x_span)
ax.set_yticks([t for t in ax.get_yticks() if y_data_lo - 0.5 * y_data_span <= t <= main_hi])

# Inset: the same rows in the same colors, limited exactly to the window
axins = ax.inset_axes(INSET_BOUNDS)
sns.lineplot(
    data=df,
    x=DISTANCE,
    y=AVG_SPEED,
    hue=RIDER,
    hue_order=riders_order,
    palette=palette,
    linewidth=2.6,
    legend=False,
    ax=axins,
)
axins.set_xlim(*win_x)
axins.set_ylim(*win_y)
axins.set_facecolor(ELEVATED_BG)
axins.set_xlabel("")
axins.set_ylabel("")
axins.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=2)
axins.yaxis.set_major_formatter("{x:.1f}")
axins.grid(True, linewidth=0.5)
for spine in axins.spines.values():
    spine.set_color(INK_MUTED)
    spine.set_linewidth(1.2)

indicator = ax.indicate_inset_zoom(axins, edgecolor=INK_MUTED, alpha=1.0, linewidth=1.2)
# Connectors run lower-left, upper-left, lower-right, upper-right; the inset lies below and left of
# the frame, so upper-left and lower-right touch both rectangles only at their corners
for connector, visible in zip(indicator.connectors, (False, True, True, False), strict=True):
    connector.set_visible(visible)
    connector.set_linewidth(1.0)

# Style
ax.set_title("line-zoomed-inset · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(DISTANCE, fontsize=10)
ax.set_ylabel(AVG_SPEED, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, linewidth=0.8)
sns.despine(ax=ax)
sns.move_legend(ax, "lower left", bbox_to_anchor=(0.01, 0.02), fontsize=8, title_fontsize=8, frameon=True)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
