""" anyplot.ai
polar-basic: Basic Polar Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series uses position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
THETA = "Angle (rad)"  # role: theta
RADIUS = "Traffic (visitors/hr)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("traffic.csv")
np.random.seed(42)
hours = np.arange(0, 24)
base_traffic = 100
morning_peak = 80 * np.exp(-0.5 * ((hours - 10) / 2) ** 2)
evening_peak = 100 * np.exp(-0.5 * ((hours - 20) / 2.5) ** 2)
noise = np.random.normal(0, 10, 24)
traffic = np.clip(base_traffic + morning_peak + evening_peak + noise, 20, None)
df = pd.DataFrame({THETA: hours * (2 * np.pi / 24), RADIUS: traffic})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Start at top (12 o'clock), clockwise direction: time-of-day convention
ax.set_theta_offset(np.pi / 2)
ax.set_theta_direction(-1)

# Connecting line closes back to the first observation
df_closed = pd.concat([df, df.iloc[:1]], ignore_index=True)
sns.lineplot(data=df_closed, x=THETA, y=RADIUS, color=BRAND, linewidth=2.5, sort=False, estimator=None, ax=ax, zorder=4)
ax.fill(df_closed[THETA], df_closed[RADIUS], color=BRAND, alpha=0.12, zorder=3)

# One point per observation at its own angle and radius
sns.scatterplot(
    data=df,
    x=THETA,
    y=RADIUS,
    color=BRAND,
    s=160,
    alpha=0.9,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    legend=False,
    ax=ax,
    zorder=5,
)
ax.set_xlabel("")
ax.set_ylabel("")

# Angular labels: 12 regular ticks, in the cycle's own units (hours)
tick_theta = np.linspace(0, 2 * np.pi, 12, endpoint=False)
ax.set_xticks(tick_theta)
ax.set_xticklabels([f"{int(round(t / (2 * np.pi) * 24)):02d}:00" for t in tick_theta], fontsize=10, color=INK_SOFT)

# Radial scale spreads the data over the full radius
rmax = df[RADIUS].max() * 1.15
ax.set_ylim(0, rmax)

# Radial tick labels and axis title sit in the quiet bottom-left wedge
rlabel_deg = 225
ax.set_rlabel_position(rlabel_deg)
ax.tick_params(axis="y", labelsize=9, colors=INK_SOFT)
fig.text(0.03, 0.03, RADIUS, fontsize=11, color=INK, ha="left", va="bottom")

# Subtle, theme-adaptive grid and frame
ax.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(1.0)

# Style
ax.set_title(
    "Website Traffic by Hour · polar-basic · python · seaborn · anyplot.ai",
    fontsize=11,
    fontweight="medium",
    color=INK,
    pad=28,
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
