"""anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgb


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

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
        "hatch.linewidth": 0.8,
    },
)

# Imprint sequential ramp for continuous data (single-polarity), stops for colored cells filling the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants


def age_to_age(triangle):
    """Volume-weighted age-to-age factors of a wide triangle (NaN = not yet observed)."""
    factors = []
    for j in range(1, triangle.shape[1]):
        seen = triangle.iloc[:, j].notna()
        factors.append(triangle.iloc[:, j][seen].sum() / triangle.iloc[:, j - 1][seen].sum())
    return np.array(factors)


# Columns: set these to your table's column names
YEAR = "Accident Year"  # role: accident_year
PERIOD = "Development Period (Years)"  # role: development_period
AMOUNT = "Cumulative Claims ($K)"  # role: cumulative_amount
PROJECTED = "Projected"  # role: is_projected

# Data: replace this block with your own table, for example df = pd.read_csv("loss_triangle.csv")
rng = np.random.default_rng(42)
years = np.arange(2015, 2025)
periods = np.arange(1, 11)
base_claims = np.linspace(4200, 7000, len(years)).round(-2)
true_factors = [2.50, 1.45, 1.22, 1.12, 1.07, 1.04, 1.025, 1.015, 1.008]

# Observed upper-left triangle: the latest accident year has a single observed cell
observed = np.full((len(years), len(periods)), np.nan)
for i in range(len(years)):
    observed[i, 0] = base_claims[i] + rng.normal(0, 200)
    for j in range(1, len(periods) - i):
        observed[i, j] = observed[i, j - 1] * (true_factors[j - 1] + rng.normal(0, 0.004))
triangle = pd.DataFrame(observed, index=years, columns=periods)

# Chain-ladder projection of the lower-right triangle
chain_factors = age_to_age(triangle)
projected = triangle.isna()
for j in range(1, len(periods)):
    triangle.iloc[:, j] = triangle.iloc[:, j].fillna(triangle.iloc[:, j - 1] * chain_factors[j - 1])

df = (
    triangle.rename_axis(index=YEAR, columns=PERIOD)
    .stack()
    .rename(AMOUNT)
    .reset_index()
    .merge(projected.rename_axis(index=YEAR, columns=PERIOD).stack().rename(PROJECTED).reset_index())
)

# Plot
table = df.pivot(index=YEAR, columns=PERIOD, values=AMOUNT)
is_projected = df.pivot(index=YEAR, columns=PERIOD, values=PROJECTED).astype(bool)
n_years, n_periods = table.shape
annot = table.map(lambda v: f"{v:,.0f}")
vmin, vmax = table.min().min(), table.max().max()

# Square canvas for the symmetric heatmap (2400 x 2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)

# Actual cells: bold annotations
sns.heatmap(
    table,
    ax=ax,
    cmap=imprint_seq,
    vmin=vmin,
    vmax=vmax,
    mask=is_projected,
    annot=annot,
    fmt="",
    annot_kws={"fontsize": 7, "fontweight": "bold"},
    linewidths=1.0,
    linecolor=PAGE_BG,
    cbar_kws={"shrink": 0.8, "pad": 0.02},
)

# Projected cells: italic annotations, same colorbar
sns.heatmap(
    table,
    ax=ax,
    cmap=imprint_seq,
    vmin=vmin,
    vmax=vmax,
    mask=~is_projected,
    annot=annot,
    fmt="",
    annot_kws={"fontsize": 7, "fontweight": "normal", "fontstyle": "italic"},
    linewidths=1.0,
    linecolor=PAGE_BG,
    cbar=False,
)


def luminance(color):
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def cell_ink(value):
    """Whichever of the two inks contrasts more with the ramp color of an amount."""
    cell = imprint_seq((value - vmin) / (vmax - vmin))
    contrast = {
        ink: (max(luminance(cell), luminance(ink)) + 0.05) / (min(luminance(cell), luminance(ink)) + 0.05)
        for ink in ("#1A1A17", "#FAF8F1")
    }
    return max(contrast, key=contrast.get)


# Annotation color: the ink that contrasts most with the cell's own color
for text in ax.texts:
    x, y = text.get_position()
    text.set_color(cell_ink(table.iloc[int(y), int(x)]))

# Hatching over projected cells in the ink of the cell's number; the cell keeps its full ramp color
for i, j in np.argwhere(is_projected.to_numpy()):
    ax.add_patch(
        mpatches.Rectangle(
            (j, i),
            1,
            1,
            facecolor="none",
            edgecolor=(*to_rgb(cell_ink(table.iloc[i, j])), 0.28),
            hatch="///",
            linewidth=0,
        )
    )

# Step line along the latest evaluation diagonal (actual vs projected)
n_actual = (~is_projected).sum(axis=1).to_numpy()
step_x = np.repeat(n_actual, 2)
step_y = np.ravel([[i, i + 1] for i in range(n_years)])
ax.plot(step_x, step_y, color=INK, linewidth=2.5, zorder=5, solid_capstyle="butt")

# Colorbar styling
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, labelcolor=INK_SOFT)
cbar.set_label(AMOUNT, fontsize=10, color=INK)

# Age-to-age factors in a row above the triangle, each on the boundary between the periods it links
factors = age_to_age(table.where(~is_projected))
for j, factor in enumerate(factors, start=1):
    ax.text(
        j,
        1.012,
        f"{factor:.3f}",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="bottom",
        fontsize=7.5,
        color=INK_MUTED,
    )
ax.text(
    0.4,
    1.012,
    "Age-to-age\nfactor",
    transform=ax.get_xaxis_transform(),
    ha="right",
    va="bottom",
    fontsize=7.5,
    color=INK_SOFT,
    linespacing=1.1,
)

# Style
title = "heatmap-loss-triangle · python · seaborn · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=36)
ax.set_xlabel(PERIOD, fontsize=10, color=INK)
ax.set_ylabel(YEAR, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8)
ax.tick_params(axis="x", rotation=0)
ax.tick_params(axis="y", rotation=0)

# Legend for actual vs projected regions: same fill, hatching tells them apart
mid_color = imprint_seq(0.5)
actual_patch = mpatches.Patch(facecolor=mid_color, edgecolor=INK_SOFT, label="Actual")
mid_ink = cell_ink(vmin + 0.5 * (vmax - vmin))
projected_patch = mpatches.Patch(
    facecolor=mid_color, edgecolor=(*to_rgb(mid_ink), 0.28), hatch="///", linewidth=0, label="Projected (IBNR)"
)
ax.legend(
    handles=[actual_patch, projected_patch],
    loc="upper center",
    bbox_to_anchor=(0.5, -0.09),
    fontsize=8,
    framealpha=0.9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK,
    ncol=2,
)

# Save: figsize x dpi fixes the canvas at 2400 x 2400
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
