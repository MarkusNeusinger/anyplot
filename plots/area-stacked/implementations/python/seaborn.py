"""anyplot.ai
area-stacked: Stacked Area Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import seaborn.objects as so
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SECTORS = ["Industrial", "Residential", "Commercial", "Transport", "Agriculture"]  # role: y
CONSUMPTION = "Consumption (GWh)"  # axis title for the stacked values
SECTOR = "Sector"  # role: category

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)
sns.set_palette(IMPRINT_PALETTE)

# Data: replace this block with your own table, for example df = pd.read_csv("energy.csv")
# Monthly energy consumption by sector over two years, with seasonality
np.random.seed(42)
months = pd.date_range("2024-01", periods=24, freq="MS")

# Industrial is baseload-driven, so its seasonal swing stays flat; residential
# is weather-driven, so its winter/summer peaks are cut sharper via a cubed wave.
industrial_base = 48 + np.sin(np.linspace(0, 4 * np.pi, 24)) * 2.5
residential_wave = np.sin(np.linspace(np.pi, 5 * np.pi, 24))
residential_base = 34 + np.sign(residential_wave) * np.abs(residential_wave) ** 0.6 * 10
commercial_base = 26 + np.sin(np.linspace(0.6, 4.6 * np.pi, 24)) * 5
transport_base = 16 + np.sin(np.linspace(1.2, 5.2 * np.pi, 24)) * 3
agriculture_base = 9 + np.sin(np.linspace(1.8, 5.8 * np.pi, 24)) * 2

growth = np.linspace(1.0, 1.18, 24)
industrial = (industrial_base * growth + np.random.randn(24) * 1.5).clip(30)
residential = (residential_base * growth + np.random.randn(24) * 1.5).clip(15)
commercial = (commercial_base * growth + np.random.randn(24) * 1.2).clip(12)
transport = (transport_base * growth + np.random.randn(24) * 0.8).clip(8)
agriculture = (agriculture_base * growth + np.random.randn(24) * 0.5).clip(4)

# Ordered by size (largest first) so so.Stack() lays Industrial at the baseline, per spec.
df = pd.DataFrame(
    dict(zip([MONTH, *SECTORS], [months, industrial, residential, commercial, transport, agriculture], strict=True))
)

# Plot — see default-style-guide.md "Visual Sizing Defaults" for canvas + sizing
long_df = df.melt(id_vars=MONTH, value_vars=SECTORS, var_name=SECTOR, value_name=CONSUMPTION)
sector_colors = dict(zip(SECTORS, IMPRINT_PALETTE, strict=False))
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Stacked bands via the seaborn.objects interface (so.Area + so.Stack) — the
# genuinely seaborn-native way to build a stacked area chart, rather than
# reaching for matplotlib's ax.stackplot(). Rendered onto our own pre-sized
# Axes so the Step-0 canvas contract still holds.
(
    so.Plot(long_df, x=MONTH, y=CONSUMPTION, color=SECTOR)
    .add(so.Area(alpha=0.85, edgewidth=0.6, edgecolor=PAGE_BG), so.Stack())
    .scale(color=sector_colors)
    .on(ax)
    .plot()
)
# so.Plot always attaches its own legend to the *figure*; hide it and build an
# axes-level legend instead so sns.move_legend (an Axes/Figure-only helper)
# and the outside-right docking below behave exactly as on other libraries.
fig.legends[0].set_visible(False)

# A crisp ink-colored line traces the cumulative total for emphasis, drawn via
# seaborn's own lineplot (not raw ax.plot) so the overlay is genuinely seaborn.
total = pd.DataFrame({MONTH: df[MONTH], CONSUMPTION: df[SECTORS].sum(axis=1)})
total_line = (0, (1, 1.5))
sns.lineplot(data=total, x=MONTH, y=CONSUMPTION, ax=ax, color=INK, linewidth=1.2, alpha=0.6, linestyle=total_line)

ax.set_xlabel(MONTH, fontsize=12, color=INK)
ax.set_ylabel(CONSUMPTION, fontsize=12, color=INK)
ax.set_title("area-stacked · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=10, colors=INK_SOFT)

ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
plt.setp(ax.xaxis.get_majorticklabels(), rotation=40, ha="right")

# Legend sits outside the stacked area (fully filled top-to-bottom, no clear
# gap to dock a legend inside) so it never occludes data. Handles are rebuilt
# as swatches drawn at the layers' own 0.85 alpha, so each swatch matches its
# layer on the page, and positioned with seaborn's
# move_legend — a seaborn-only convenience for repositioning/restyling a
# legend in one call — kept borderless for a lighter visual treatment.
legend_handles = [mpatches.Patch(facecolor=sector_colors[sector], alpha=0.85, label=sector) for sector in SECTORS]
legend_handles.append(Line2D([], [], color=INK, linewidth=1.2, alpha=0.6, linestyle=total_line, label="Total"))
ax.legend(handles=legend_handles, title=SECTOR)
sns.move_legend(
    ax, "upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=9, title_fontsize=10, labelcolor=INK
)
ax.get_legend().get_title().set_color(INK)

# Subtle y-axis grid only, per style guide
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

# L-shaped frame
sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.set_ylim(0, total[CONSUMPTION].max() * 1.17)
ax.margins(x=0)

# Callout highlighting the key trend: total consumption growth over the
# window. Anchored close to the final data point (short, local arrow) rather
# than sweeping across the whole width, so it can't be mistaken for a second
# trend line following a path the data doesn't actually take.
first_total, last_total = total[CONSUMPTION].iloc[0], total[CONSUMPTION].iloc[-1]
growth_pct = (last_total - first_total) / first_total * 100
last_month = total[MONTH].iloc[-1]
ax.text(
    1.0,
    0.95,
    f"+{growth_pct:.0f}% growth over two years",
    transform=ax.transAxes,
    fontsize=9,
    color=INK,
    ha="right",
    va="bottom",
)
ax.annotate(
    "",
    xy=(last_month, last_total),
    xytext=(last_month, ax.get_ylim()[1] * 0.94),
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "alpha": 0.7, "shrinkA": 0, "shrinkB": 3},
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
