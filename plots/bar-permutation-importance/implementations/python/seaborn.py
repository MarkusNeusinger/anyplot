"""anyplot.ai
bar-permutation-importance: Permutation Feature Importance Plot
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import train_test_split


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the single-series brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp, marks stops (bars sit on the page)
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
IMPORTANCE = "Mean importance (decrease in accuracy)"  # role: importance_mean
IMPORTANCE_STD = "Std across shuffles"  # role: importance_std

# Data: replace this block with your own table, for example df = pd.read_csv("importance.csv")
bunch = load_breast_cancer()
X_train, X_test, y_train, y_test = train_test_split(bunch.data, bunch.target, test_size=0.3, random_state=42)
clf = RandomForestClassifier(n_estimators=100, random_state=42).fit(X_train, y_train)
result = permutation_importance(clf, X_test, y_test, n_repeats=10, random_state=42)
df = pd.DataFrame(
    {FEATURE: bunch.feature_names, IMPORTANCE: result.importances_mean, IMPORTANCE_STD: result.importances_std}
)

# Plot: reads only df and the constants above
table = df.sort_values(IMPORTANCE, ascending=False).reset_index(drop=True)
norm = Normalize(vmin=table[IMPORTANCE].min(), vmax=table[IMPORTANCE].max())
bar_colors = {name: imprint_seq(norm(value)) for name, value in zip(table[FEATURE], table[IMPORTANCE], strict=True)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.barplot(
    data=table, x=IMPORTANCE, y=FEATURE, hue=FEATURE, palette=bar_colors, orient="h", legend=False, ax=ax, linewidth=0
)
ax.errorbar(
    table[IMPORTANCE],
    np.arange(len(table)),
    xerr=table[IMPORTANCE_STD],
    fmt="none",
    ecolor=INK,
    elinewidth=0.9,
    capsize=2,
    capthick=0.9,
)
ax.axvline(0, color=INK_SOFT, linewidth=1.0, alpha=0.9)

# Style
ax.set_title("bar-permutation-importance · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(IMPORTANCE, fontsize=10)
ax.set_ylabel(FEATURE, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.xaxis.grid(True, linewidth=0.6)
ax.yaxis.grid(False)
ax.set_axisbelow(True)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
