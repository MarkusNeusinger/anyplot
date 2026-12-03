"""anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys


# Prevent this file from shadowing the installed seaborn package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not (p and os.path.abspath(p) == _this_dir)]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize
from sklearn.ensemble import GradientBoostingRegressor


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 2 draws the partial dependence line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks stops: colored lines sit on the page)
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

# Columns: set these to your table's column names
FEATURE = "Square Footage (sq ft)"  # role: feature_value
PREDICTION = "Predicted House Price ($K)"  # role: prediction
OBSERVATION = "House"  # role: observation_id
BEDROOMS = "Bedrooms"  # role: extra
OBSERVED = "Observed square footage (sq ft)"  # role: extra

# Data: replace this block with your own table, one row per house and grid point
np.random.seed(42)
n_obs = 100
n_grid = 60
sqft = np.random.uniform(800, 3500, n_obs)
bedrooms = np.random.randint(2, 6, n_obs).astype(float)
age = np.random.uniform(0, 50, n_obs)
distance = np.random.uniform(1, 25, n_obs)
price = 0.15 * sqft + 25.0 * bedrooms - 0.5 * age - 2.5 * distance + np.random.normal(0, 30, n_obs)

X = np.column_stack([sqft, bedrooms, age, distance])
model = GradientBoostingRegressor(n_estimators=150, max_depth=4, random_state=42)
model.fit(X, price)

grid = np.linspace(800, 3500, n_grid)
ice_matrix = np.zeros((n_obs, n_grid))
for j, val in enumerate(grid):
    X_tmp = X.copy()
    X_tmp[:, 0] = val
    ice_matrix[:, j] = model.predict(X_tmp)

df = pd.DataFrame(
    {
        OBSERVATION: np.repeat(np.arange(n_obs), n_grid),
        FEATURE: np.tile(grid, n_obs),
        PREDICTION: ice_matrix.ravel(),
        BEDROOMS: np.repeat(bedrooms, n_grid),
        OBSERVED: np.repeat(sqft, n_grid),
    }
)

# Plot: reads only df and the constants above
pdp = df.groupby(FEATURE)[PREDICTION].mean()
per_house = df.drop_duplicates(OBSERVATION)
bed_levels = np.sort(df[BEDROOMS].dropna().unique())

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Opacity falls from 1 at the low end of the ramp to 0.35 at the high end
level_pos = (bed_levels - bed_levels.min()) / (bed_levels.max() - bed_levels.min())
line_colors = {level: (*imprint_seq(pos)[:3], 1 - 0.65 * pos) for level, pos in zip(bed_levels, level_pos, strict=True)}

# ICE lines: one per house via units, colored by bedrooms (a second feature)
sns.lineplot(
    data=df,
    x=FEATURE,
    y=PREDICTION,
    units=OBSERVATION,
    hue=BEDROOMS,
    estimator=None,
    palette=line_colors,
    linewidth=0.6,
    legend=False,
    ax=ax,
)

# PDP: bold average of all ICE curves
sns.lineplot(
    x=pdp.index,
    y=pdp.to_numpy(),
    color=IMPRINT_PALETTE[1],
    linewidth=3,
    ax=ax,
    zorder=5,
    label="Partial Dependence (PDP)",
)

# Rug: observed feature values
sns.rugplot(x=per_house[OBSERVED], color=INK_SOFT, alpha=0.75, height=0.045, expand_margins=False, ax=ax)

# Colorbar: decodes the bedrooms color of the ICE lines
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=Normalize(vmin=bed_levels.min(), vmax=bed_levels.max()))
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, pad=0.02, fraction=0.035, ticks=bed_levels)
cbar.set_label(f"{BEDROOMS} (ICE line color)", color=INK, fontsize=10)
cbar.ax.tick_params(colors=INK_SOFT, labelsize=8)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
ax.set_xlabel(FEATURE, fontsize=10, color=INK)
ax.set_ylabel(PREDICTION, fontsize=10, color=INK)
ax.set_title("ice-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)

legend = ax.legend(
    loc="upper left",
    fontsize=8,
    framealpha=0.92,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    fancybox=True,
    borderpad=0.6,
)
legend.get_frame().set_linewidth(0.6)
for text in legend.get_texts():
    text.set_color(INK)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
