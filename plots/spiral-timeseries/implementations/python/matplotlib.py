"""anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: matplotlib 3.11.1 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
"""

import calendar
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging ramp for marks: the midpoint is the grey that keeps 3:1 against the page.
# Temperature has a strong domain convention (cold -> blue, hot -> red), so the poles are
# oriented blue -> neutral -> red rather than the ramp's default red -> neutral -> blue.
DIV_MARKS_MID = "#6B6A63" if THEME == "light" else "#686762"
imprint_div = LinearSegmentedColormap.from_list(
    "imprint_div", [(0.0, "#4467A3"), (0.5, DIV_MARKS_MID), (1.0, "#AE3030")]
)

# Constants
R0 = 1.2  # radius of the spiral's start, leaves a small hole in the center
SPACING = 1.4  # radial gap between two revolutions (constant: Archimedean spiral)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Daily temperature (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
# Daily average temperatures over 5 years (Berlin-like climate), one spiral revolution per year
np.random.seed(42)
n_days = 5 * 365
day_idx = np.arange(n_days)
seasonal = -11.0 * np.cos(2 * np.pi * (day_idx % 365) / 365)
warming_trend = 0.6 * day_idx / n_days
noise = np.random.normal(0, 3.5, n_days)
df = pd.DataFrame(
    {
        DATE: pd.date_range("2019-01-01", periods=n_days, freq="D"),
        TEMPERATURE: 10.0 + seasonal + warming_trend + noise,
        CYCLE: "year",
    }
)

# Plot: reads only df and the constants above
# Archimedean spiral: radius grows linearly with the cumulative angle; one revolution per year
year = df[DATE].dt.year
year0 = year.min()
n_years = year.nunique()
days_in_year = np.where(df[DATE].dt.is_leap_year, 366, 365)
cycles = (year - year0).to_numpy() + (df[DATE].dt.day_of_year.to_numpy() - 1) / days_in_year
temperatures = df[TEMPERATURE].to_numpy()
r = R0 + SPACING * cycles
r_max = R0 + SPACING * n_years

# Clockwise rotation, January starts at 12 o'clock
theta = np.pi / 2 - 2 * np.pi * cycles
x = r * np.cos(theta)
y = r * np.sin(theta)

# Square canvas suits the radially symmetric spiral (see default-style-guide.md)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")

# The midpoint sits at the mean temperature so the seasonal spread around it fills the ramp
norm = TwoSlopeNorm(vcenter=np.nanmean(temperatures), vmin=np.nanmin(temperatures), vmax=np.nanmax(temperatures))

points = np.column_stack([x, y]).reshape(-1, 1, 2)
segments = np.concatenate([points[:-1], points[1:]], axis=1)
lc = LineCollection(segments, cmap=imprint_div, norm=norm, linewidth=2.5, alpha=0.95)
lc.set_array(temperatures[:-1])
ax.add_collection(lc)

# Month radial grid lines and outer labels
for m, month_name in enumerate(calendar.month_abbr[1:]):
    m_angle = np.pi / 2 - 2 * np.pi * m / 12
    ax.plot([0, r_max * np.cos(m_angle)], [0, r_max * np.sin(m_angle)], color=INK_SOFT, alpha=0.22, linewidth=0.8)
    label_r = r_max + 0.62
    cos_a, sin_a = np.cos(m_angle), np.sin(m_angle)
    ha = "left" if cos_a > 0.1 else ("right" if cos_a < -0.1 else "center")
    va = "bottom" if sin_a > 0.1 else ("top" if sin_a < -0.1 else "center")
    ax.text(label_r * cos_a, label_r * sin_a, month_name, ha=ha, va=va, fontsize=12, color=INK_SOFT)

# Concentric year-boundary rings and year labels, placed at the Jan start of each
# revolution (12 o'clock, straight above the ring)
ring_theta = np.linspace(0, 2 * np.pi, 500)
for yi in range(n_years + 1):
    ring_r = R0 + SPACING * yi
    ax.plot(
        ring_r * np.cos(ring_theta),
        ring_r * np.sin(ring_theta),
        color=INK_SOFT,
        alpha=0.22,
        linewidth=0.8,
        linestyle="--",
    )
    if yi < n_years:
        ax.text(0, ring_r + 0.08, str(year0 + yi), ha="center", va="bottom", fontsize=12, fontweight="bold", color=INK)

# Colorbar
sm = plt.cm.ScalarMappable(cmap=imprint_div, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, fraction=0.030, pad=0.04, aspect=25)
cbar.set_label(TEMPERATURE, fontsize=11, color=INK)
cbar.ax.tick_params(labelsize=11, colors=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Axis bounds, title, and cleanup
margin = r_max + 1.6
ax.set_xlim(-margin, margin)
ax.set_ylim(-margin, margin)
ax.axis("off")

# Title fontsize scales with title length off the 67-char baseline (see
# prompts/plot-generator.md). The square canvas is narrower (2400px) than the
# landscape baseline (3200px) the 12pt default targets, so the effective
# baseline shrinks by the same 2400/3200 width ratio.
title = "spiral-timeseries · python · matplotlib · anyplot.ai"
square_baseline = round(12 * 2400 / 3200)
title_fontsize = max(8, round(square_baseline * 67 / len(title))) if len(title) > 67 else square_baseline
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=16)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
