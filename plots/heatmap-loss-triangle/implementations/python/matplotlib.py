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

# Imprint sequential ramp (fields stops) — single-polarity cumulative claim amounts
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Text on dark cells is light, text on light cells is dark
TEXT_ON_DARK = "#FAF8F1" if THEME == "light" else INK
TEXT_ON_LIGHT = "#1A1A17"

# Columns: set these to your table's column names
ACCIDENT_YEAR = "Accident Year"  # role: accident_year
DEV_PERIOD = "Development Period (Years)"  # role: development_period
CUMULATIVE = "Cumulative Claims ($)"  # role: cumulative_amount
PROJECTED = "Projected"  # role: is_projected
DEV_FACTOR = "Age-to-Age Dev. Factors (LDF)"  # role: development_factor

# Data: replace this block with your own table, for example df = pd.read_csv("triangle.csv")
np.random.seed(42)
n_years = n_periods = 10
# Age-to-age development factors (decreasing as claims mature); entry j links period j+1 to j+2
factors = [2.50, 1.60, 1.30, 1.15, 1.08, 1.05, 1.03, 1.02, 1.01]
initial_claims = [4200, 4500, 4800, 5100, 5400, 5700, 6000, 6300, 6600, 7000]

rows = []
for i in range(n_years):
    amount = float(initial_claims[i])
    for j in range(n_periods):
        projected = j >= n_periods - i
        if j > 0:
            noise = 1.0 if projected else 1 + np.random.uniform(-0.03, 0.03)
            amount *= factors[j - 1] * noise
        rows.append(
            {
                ACCIDENT_YEAR: 2015 + i,
                DEV_PERIOD: j + 1,
                CUMULATIVE: amount,
                PROJECTED: projected,
                DEV_FACTOR: factors[j - 1] if j > 0 else np.nan,
            }
        )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
triangle = df.pivot_table(index=ACCIDENT_YEAR, columns=DEV_PERIOD, values=CUMULATIVE, sort=False)
is_projected = df.pivot_table(index=ACCIDENT_YEAR, columns=DEV_PERIOD, values=PROJECTED, sort=False).to_numpy() > 0
factor_by_period = df.groupby(DEV_PERIOD, sort=False)[DEV_FACTOR].first()
n_years, n_periods = triangle.shape
vmin, vmax = np.nanmin(triangle.to_numpy()), np.nanmax(triangle.to_numpy())

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Heatmap with Imprint sequential colormap
im = ax.imshow(triangle.to_numpy(), cmap=imprint_seq, vmin=vmin, vmax=vmax, aspect="auto")

# Colorbar — create before twin axis so layout is established correctly
cbar = fig.colorbar(im, ax=ax, pad=0.02, shrink=0.80)
cbar.set_label(CUMULATIVE, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
cbar.outline.set_edgecolor(INK_SOFT)

# Cell text and hatch color follow each cell's luminance so both read on the whole ramp
cell_rgba = imprint_seq((triangle.to_numpy() - vmin) / (vmax - vmin))
luminance = cell_rgba @ np.array([0.299, 0.587, 0.114, 0.0])
cell_ink = np.where(luminance < 0.5, TEXT_ON_DARK, TEXT_ON_LIGHT)

# Hatching overlay on projected cells
for i in range(n_years):
    for j in range(n_periods):
        if is_projected[i, j]:
            ax.add_patch(
                Rectangle(
                    (j - 0.5, i - 0.5), 1, 1, fill=False, hatch="///", edgecolor=cell_ink[i, j], linewidth=0, alpha=0.55
                )
            )

# Cell borders
for i in range(n_years + 1):
    ax.axhline(i - 0.5, color=PAGE_BG, linewidth=1.0)
for j in range(n_periods + 1):
    ax.axvline(j - 0.5, color=PAGE_BG, linewidth=1.0)

# Cell annotations — projected values in italics
for i in range(n_years):
    for j in range(n_periods):
        ax.text(
            j,
            i,
            f"{triangle.iat[i, j]:,.0f}",
            ha="center",
            va="center",
            fontsize=7,
            color=cell_ink[i, j],
            fontstyle="italic" if is_projected[i, j] else "normal",
            fontweight="medium",
            zorder=6,
        )

# Staircase diagonal — boundary between actual (upper-left) and projected (lower-right)
# Starts at (n_periods-0.5, 0.5) and steps down-left to (0.5, n_years-0.5)
diag_xs = [n_periods - 0.5]
diag_ys = [0.5]
for i in range(1, n_years):
    x_boundary = (n_periods - i) - 0.5
    diag_xs.extend([x_boundary, x_boundary])
    diag_ys.extend([i - 0.5, i + 0.5])
ax.plot(diag_xs, diag_ys, color=INK_SOFT, linewidth=2.5, zorder=5, alpha=0.8, solid_capstyle="butt")

# Axes styling
title = "heatmap-loss-triangle · python · matplotlib · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

ax.set_xticks(range(n_periods))
ax.set_xticklabels(triangle.columns, fontsize=8, color=INK_SOFT)
ax.set_yticks(range(n_years))
ax.set_yticklabels(triangle.index, fontsize=8, color=INK_SOFT)
ax.set_xlabel(DEV_PERIOD, fontsize=10, color=INK, labelpad=8)
ax.set_ylabel(ACCIDENT_YEAR, fontsize=10, color=INK, labelpad=6)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=20)
ax.tick_params(axis="both", length=0, colors=INK_SOFT)

for spine in ax.spines.values():
    spine.set_visible(False)

# Development factors on a twin x-axis at the top, above the column each factor leads into
factor_positions = [j for j, f in enumerate(factor_by_period.to_numpy()) if not np.isnan(f)]
ax_top = ax.twiny()
ax_top.set_xlim(ax.get_xlim())
ax_top.set_xticks(factor_positions)
ax_top.set_xticklabels([f"{factor_by_period.iat[j]:.2f}" for j in factor_positions], fontsize=7, color=INK_MUTED)
ax_top.set_xlabel(DEV_FACTOR, fontsize=8, color=INK_MUTED, labelpad=6)
ax_top.tick_params(length=0, colors=INK_MUTED, labelcolor=INK_MUTED)
for spine in ax_top.spines.values():
    spine.set_visible(False)

# Legend below the heatmap
legend_elements = [
    Patch(facecolor=imprint_seq(0.55), edgecolor=PAGE_BG, label="Actual (Observed)"),
    Patch(facecolor=imprint_seq(0.55), edgecolor=cell_ink[-1, -1], hatch="///", label="Projected (IBNR)"),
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

fig.subplots_adjust(left=0.10, bottom=0.17, top=0.92)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
