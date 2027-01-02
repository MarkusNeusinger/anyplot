"""anyplot.ai
contour-decision-boundary: Decision Boundary Classifier Visualization
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.datasets import make_moons
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MESH_STEPS = 1000

# Columns
X1 = "Vibration (mm/s)"  # role: X1
X2 = "Bearing temperature (°C)"  # role: X2
CLASS = "True condition"  # role: y
OUTCOME = "Prediction"  # role: extra

# Data: bearing sensor readings, two measurements per machine inspection
CONDITIONS = ["Healthy", "Worn"]
features, labels = make_moons(n_samples=200, noise=0.25, random_state=42)
df = pd.DataFrame(
    {X1: 4.0 + 2.5 * features[:, 0], X2: 67.0 - 15.0 * (features[:, 1] - 0.25), CLASS: [CONDITIONS[c] for c in labels]}
)

# Plot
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
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

class_codes, class_names = pd.factorize(df[CLASS], sort=True)
observed = df[[X1, X2]].notna().all(axis=1).to_numpy()
points = df.loc[observed, [X1, X2]].to_numpy()
classifier = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0, gamma="scale")).fit(points, class_codes[observed])
is_correct = np.zeros(len(df), dtype=bool)
is_correct[observed] = classifier.predict(points) == class_codes[observed]
df[OUTCOME] = np.where(is_correct, "Correct", "Misclassified")

n_classes = len(class_names)
palette = IMPRINT_PALETTE[:n_classes]

pad = 0.12
x_pad = pad * (df[X1].max() - df[X1].min())
y_pad = pad * (df[X2].max() - df[X2].min())
xx, yy = np.meshgrid(
    np.linspace(df[X1].min() - x_pad, df[X1].max() + x_pad, MESH_STEPS),
    np.linspace(df[X2].min() - y_pad, df[X2].max() + y_pad, MESH_STEPS),
)
regions = classifier.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)

ax.contourf(xx, yy, regions, levels=np.arange(n_classes + 1) - 0.5, colors=palette, alpha=0.28)
ax.contour(xx, yy, regions, levels=np.arange(n_classes - 1) + 0.5, colors=[INK_SOFT], linewidths=1.2)

sns.scatterplot(
    data=df,
    x=X1,
    y=X2,
    hue=CLASS,
    hue_order=list(class_names),
    palette=palette,
    style=OUTCOME,
    style_order=["Correct", "Misclassified"],
    markers={"Correct": "o", "Misclassified": "X"},
    s=45,
    edgecolor=INK,
    linewidth=0.6,
    ax=ax,
)

accuracy = is_correct[observed].mean() * 100
ax.text(
    0.02,
    0.03,
    f"SVM training accuracy: {accuracy:.1f}%",
    transform=ax.transAxes,
    fontsize=9,
    fontweight="bold",
    va="bottom",
    color=INK,
    bbox={"boxstyle": "round", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT},
)

ax.set_title("contour-decision-boundary · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(X1, fontsize=10)
ax.set_ylabel(X2, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.legend(fontsize=8, title_fontsize=8, loc="lower right")
sns.despine(ax=ax)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
