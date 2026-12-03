"""anyplot.ai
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
from sklearn.datasets import load_breast_cancer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (bars on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Theme-adaptive setup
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
    },
)

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature
IMPORTANCE_MEAN = "Mean importance (decrease in accuracy)"  # role: importance_mean
IMPORTANCE_STD = "Std. dev. across shuffles"  # role: importance_std

# Data: replace this block with your own table, for example df = pd.read_csv("importance.csv")
bunch = load_breast_cancer()
X_train, X_test, y_train, y_test = train_test_split(
    bunch.data, bunch.target, test_size=0.3, stratify=bunch.target, random_state=42
)
clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(X_train, y_train)
perm = permutation_importance(clf, X_test, y_test, n_repeats=10, random_state=42)
df = pd.DataFrame(
    {FEATURE: bunch.feature_names, IMPORTANCE_MEAN: perm.importances_mean, IMPORTANCE_STD: perm.importances_std}
)

# Plot: reads only df and the constants above
table = df.sort_values(IMPORTANCE_MEAN, ascending=False).reset_index(drop=True)
norm = Normalize(table[IMPORTANCE_MEAN].min(), table[IMPORTANCE_MEAN].max())
bar_colors = {
    name: imprint_seq(norm(value)) for name, value in zip(table[FEATURE], table[IMPORTANCE_MEAN], strict=True)
}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
sns.barplot(
    data=table,
    x=IMPORTANCE_MEAN,
    y=FEATURE,
    hue=FEATURE,
    palette=bar_colors,
    orient="h",
    legend=False,
    saturation=1,
    ax=ax,
)

# Error bars centered on each bar end, with a page-colored halo so they read on any bar fill
bars = ax.errorbar(
    table[IMPORTANCE_MEAN],
    np.arange(len(table)),
    xerr=table[IMPORTANCE_STD],
    fmt="none",
    ecolor=INK,
    elinewidth=1.0,
    capsize=2.5,
    capthick=1.0,
)
for artist in [*bars.lines[1], *bars.lines[2]]:
    artist.set_path_effects([pe.withStroke(linewidth=1.8, foreground=PAGE_BG)])

# Zero reference line
ax.axvline(0, color=INK_SOFT, linewidth=1.0, alpha=0.9)

# Style
ax.set_title("bar-permutation-importance · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(IMPORTANCE_MEAN, fontsize=10)
ax.set_ylabel(FEATURE, fontsize=10)
ax.tick_params(axis="x", labelsize=8)
ax.tick_params(axis="y", labelsize=6.5, length=2)
ax.yaxis.grid(False)
ax.xaxis.grid(True, linewidth=0.5)
ax.set_axisbelow(True)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
