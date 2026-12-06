""" anyplot.ai
bar-permutation-importance: Permutation Feature Importance Plot
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize
from sklearn.datasets import load_diabetes
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, marks stops: the bars sit on the page, so every step keeps 3:1 against it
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
        "grid.alpha": 0.15,
    },
)

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature
IMPORTANCE_MEAN = "Mean decrease in R² score (held-out data)"  # role: importance_mean
IMPORTANCE_STD = "Standard deviation of the decrease"  # role: importance_std

# Data: replace this block with your own table, for example df = pd.read_csv("importance.csv")
# A random forest predicts one-year disease progression of 442 diabetes patients; each feature
# is shuffled 10 times on the 30 % held-out split and the drop in R² is recorded.
diabetes = load_diabetes()
X_train, X_test, y_train, y_test = train_test_split(diabetes.data, diabetes.target, test_size=0.3, random_state=42)
forest = RandomForestRegressor(n_estimators=200, random_state=42).fit(X_train, y_train)
result = permutation_importance(forest, X_test, y_test, n_repeats=10, random_state=42)
feature_names = {
    "age": "Age",
    "sex": "Sex",
    "bmi": "Body mass index",
    "bp": "Average blood pressure",
    "s1": "Total serum cholesterol",
    "s2": "Low-density lipoproteins",
    "s3": "High-density lipoproteins",
    "s4": "Total cholesterol / HDL",
    "s5": "Log serum triglycerides",
    "s6": "Blood sugar level",
}
df = pd.DataFrame(
    {
        FEATURE: [feature_names[name] for name in diabetes.feature_names],
        IMPORTANCE_MEAN: result.importances_mean,
        IMPORTANCE_STD: result.importances_std,
    }
)

# Plot: reads only df and the constants above
ranked = df.sort_values(IMPORTANCE_MEAN, ascending=False)
positions = np.arange(len(ranked))

# Color follows the importance value itself, so equal means get equal colors
norm = Normalize(vmin=ranked[IMPORTANCE_MEAN].min(), vmax=ranked[IMPORTANCE_MEAN].max())
bar_colors = dict(zip(ranked[FEATURE], imprint_seq(norm(ranked[IMPORTANCE_MEAN].to_numpy())), strict=True))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.barplot(
    data=ranked,
    x=IMPORTANCE_MEAN,
    y=FEATURE,
    hue=FEATURE,
    order=ranked[FEATURE],
    palette=bar_colors,
    legend=False,
    orient="h",
    width=0.68,
    edgecolor=PAGE_BG,
    linewidth=0.6,
    ax=ax,
)

# Whiskers in ink with a page-colored halo stay visible over the darkest and the palest bar
errorbars = ax.errorbar(
    ranked[IMPORTANCE_MEAN],
    positions,
    xerr=ranked[IMPORTANCE_STD],
    fmt="none",
    ecolor=INK,
    elinewidth=1.2,
    capsize=3,
    capthick=1.2,
    zorder=4,
)
halo = [pe.withStroke(linewidth=3.2, foreground=PAGE_BG)]
for artist in (*errorbars.lines[1], *errorbars.lines[2]):
    artist.set_path_effects(halo)

ax.axvline(0, color=INK_SOFT, linewidth=1.1, zorder=3)

# Style
ax.set_title("bar-permutation-importance · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(IMPORTANCE_MEAN, fontsize=10, color=INK)
ax.set_ylabel(FEATURE, fontsize=10, color=INK)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="y", labelsize=9, colors=INK_SOFT, length=0)
ax.xaxis.grid(True, linewidth=0.6)
ax.set_axisbelow(True)
# The zero line is the bars' baseline, so the left spine would only repeat it off to the side
sns.despine(ax=ax, left=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
