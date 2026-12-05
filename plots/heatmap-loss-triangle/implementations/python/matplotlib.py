"""anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, Rectangle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp (fields stops) — single-polarity cumulative claim amounts fill the cells
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Cell text on the ramp: light or dark ink, chosen per cell by its luminance
TEXT_LIGHT = "#FAF8F1"
TEXT_DARK = "#1A1A17"

# Columns: set these to your table's column names
YEAR = "Accident Year"  # role: accident_year
PERIOD = "Development Period (Years)"  # role: development_period
AMOUNT = "Cumulative Claims ($)"  # role: cumulative_amount
PROJECTED = "Projected"  # role: is_projected
FACTOR = "Age-to-Age Dev. Factors (LDF)"  # role: development_factor

# Data: replace this block with your own table, for example df = pd.read_csv("claims.csv")
np.random.seed(42)
accident_years = list(range(2015, 2025))
development_periods = list(range(1, 11))
# Age-to-age development factors (decreasing as claims mature); entry j links period j to j + 1
dev_factors = [2.50, 1.60, 1.30, 1.15, 1.08, 1.05, 1.03, 1.02, 1.01]
initial_claims = [4200, 4500, 4800, 5100, 5400, 5700, 6000, 6300, 6600, 7000]

rows = []
for i, year in enumerate(accident_years):
    n_actual = len(development_periods) - i
    cumulative = float(initial_claims[i])
    for j, period in enumerate(development_periods):
        if j > 0:
            step = dev_factors[j - 1]
            # Observed cells carry noise; the lower-right triangle follows the chain-ladder factors
            cumulative *= step * (1 + np.random.uniform(-0.03, 0.03) if j < n_actual else step)
        rows.append(
            {
                YEAR: year,
                PERIOD: period,
                AMOUNT: cumulative,
                PROJECTED: j >= n_actual,
                FACTOR: dev_factors[j - 1] if j > 0 else np.nan,
            }
        )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
amounts = df.pivot_table(index=YEAR, columns=PERIOD, values=AMOUNT, sort=False)
projected = df.pivot_table(index=YEAR, columns=PERIOD, values=PROJECTED, aggfunc="max", sort=False)
factors = df.groupby(PERIOD, sort=False)[FACTOR].first()
triangle = amounts.to_numpy()
is_projected = projected.to_numpy().astype(bool)
n_years, n_periods = triangle.shape
vmin, vmax = np.nanmin(triangle), np.nanmax(triangle)


def ink_on(rgba):
    """Light ink on dark cells, dark ink on light cells."""
    luminance = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
    return TEXT_LIGHT if luminance < 0.5 else TEXT_DARK


# Square canvas for the symmetric grid (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
plt.rcParams["hatch.linewidth"] = 0.6

# Heatmap with the Imprint sequential ramp
im = ax.imshow(triangle, cmap=imprint_seq, vmin=vmin, vmax=vmax, aspect="auto")

# Colorbar — created before the twin axis so the layout is established first
cbar = fig.colorbar(im, ax=ax, pad=0.02, shrink=0.80)
cbar.set_label(AMOUNT, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
cbar.outline.set_edgecolor(INK_SOFT)

# Cell borders
for i in range(n_years + 1):
    ax.axhline(i - 0.5, color=PAGE_BG, linewidth=1.0)
for j in range(n_periods + 1):
    ax.axvline(j - 0.5, color=PAGE_BG, linewidth=1.0)

# Hatching on projected cells and annotations; ink contrasts with each cell's own color
for i in range(n_years):
    for j in range(n_periods):
        val = triangle[i, j]
        if np.isnan(val):
            continue
        cell_ink = ink_on(imprint_seq((val - vmin) / (vmax - vmin)))
        if is_projected[i, j]:
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, hatch="///", edgecolor=cell_ink, linewidth=0))
        ax.text(
            j,
            i,
            f"{val:,.0f}",
            ha="center",
            va="center",
            fontsize=6.5,
            color=cell_ink,
            fontstyle="italic" if is_projected[i, j] else "normal",
            fontweight="medium",
            zorder=6,
            bbox={"facecolor": imprint_seq((val - vmin) / (vmax - vmin)), "edgecolor": "none", "pad": 0.8}
            if is_projected[i, j]
            else None,
        )

# Staircase boundary between observed (upper-left) and projected (lower-right) cells
n_observed = (~is_projected).sum(axis=1)
diag_xs = [n_periods - 0.5]
diag_ys = [0.5]
for i in range(1, n_years):
    diag_xs.extend([n_observed[i] - 0.5] * 2)
    diag_ys.extend([i - 0.5, i + 0.5])
ax.plot(diag_xs, diag_ys, color=INK_SOFT, linewidth=2.5, zorder=5, alpha=0.8, solid_capstyle="butt")

# Axes styling
title = "heatmap-loss-triangle · python · matplotlib · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

ax.set_xticks(range(n_periods), amounts.columns, fontsize=8, color=INK_SOFT)
ax.set_yticks(range(n_years), amounts.index, fontsize=8, color=INK_SOFT)
ax.set_xlabel(PERIOD, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(YEAR, fontsize=10, color=INK, labelpad=6)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=24)
ax.tick_params(axis="both", length=0, colors=INK_SOFT)
for spine in ax.spines.values():
    spine.set_visible(False)

# Age-to-age factors on a twin x-axis at the top, each above the period it leads into
ax_top = ax.twiny()
ax_top.set_xlim(ax.get_xlim())
has_factor = factors.notna().to_numpy()
ax_top.set_xticks(np.flatnonzero(has_factor), [f"{f:.2f}" for f in factors[has_factor]], fontsize=7, color=INK_MUTED)
ax_top.set_xlabel(FACTOR, fontsize=8, color=INK_MUTED, labelpad=6)
ax_top.tick_params(length=0, colors=INK_MUTED, labelcolor=INK_MUTED)
for spine in ax_top.spines.values():
    spine.set_visible(False)

# Legend below the heatmap
swatch = imprint_seq(0.55)
legend_elements = [
    Patch(facecolor=swatch, edgecolor=PAGE_BG, label="Actual (Observed)"),
    Patch(facecolor=swatch, edgecolor=ink_on(swatch), hatch="///", label="Projected (IBNR)"),
]
leg = ax.legend(
    handles=legend_elements,
    loc="upper left",
    fontsize=7,
    frameon=True,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    bbox_to_anchor=(0.0, -0.10),
    bbox_transform=ax.transAxes,
)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.10, bottom=0.14, top=0.90)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
