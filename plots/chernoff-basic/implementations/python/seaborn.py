"""anyplot.ai
chernoff-basic: Chernoff Faces for Multivariate Data
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb
from sklearn.datasets import load_wine


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Library setup
sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "axes.labelcolor": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
FACES_PER_ROW = 5  # faces side by side in one grid row
FEATURES = [
    "Face width",
    "Face height",
    "Eye size",
    "Mouth curve",
    "Brow slant",
    "Nose length",
]  # facial feature driven by each variable, in order

# Columns: set these to your table's column names
OBSERVATION = "Wine"  # role: observation_id
WINE_CLASS = "Wine class"  # role: extra
VARIABLES = ["Alcohol", "Flavanoids", "Color intensity", "Proline", "Total phenols", "Malic acid"]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("wines.csv")
wine = load_wine()
np.random.seed(42)
picked = np.concatenate([np.random.choice(np.where(wine.target == cls)[0], size=5, replace=False) for cls in range(3)])
source_columns = [
    wine.feature_names.index(name)
    for name in ["alcohol", "flavanoids", "color_intensity", "proline", "total_phenols", "malic_acid"]
]
df = pd.DataFrame(wine.data[picked][:, source_columns], columns=VARIABLES)
df[WINE_CLASS] = [f"Class {cls + 1}" for cls in wine.target[picked]]
df[OBSERVATION] = [f"{cls} #{i % 5 + 1}" for i, cls in enumerate(df[WINE_CLASS])]

# Plot: reads only df and the constants above
classes = list(df[WINE_CLASS].unique())
class_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(classes)}

# One common 0-1 scale over all observations, so faces differ between and within classes
spans = (df[VARIABLES].max() - df[VARIABLES].min()).replace(0, 1)
scaled = (df[VARIABLES] - df[VARIABLES].min()) / spans

n_faces = len(df)
n_cols = min(FACES_PER_ROW, n_faces)
n_rows = int(np.ceil(n_faces / n_cols))

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
grid = fig.add_gridspec(n_rows, n_cols, left=0.03, right=0.97, top=0.88, bottom=0.17, hspace=0.12, wspace=0.05)

for i, (_, row) in enumerate(df.iterrows()):
    ax = fig.add_subplot(grid[i // n_cols, i % n_cols])
    width_f, height_f, eye_f, mouth_f, brow_f, nose_f = scaled.iloc[i].fillna(0.5).to_numpy()
    color = class_colors[row[WINE_CLASS]]

    face_w = 0.8 + 0.5 * width_f
    face_h = 0.8 + 0.4 * height_f
    eye_w = 0.1 + 0.12 * eye_f
    eye_h = eye_w * 0.7
    eye_dx = 0.2 * face_w
    eye_y = 0.14 * face_h
    brow_slant = (brow_f - 0.5) * 0.1  # positive: inner ends lower (stern), negative: raised
    curve = -1 + 2 * mouth_f

    ax.add_patch(mpatches.Ellipse((0, 0), face_w, face_h, facecolor=color, edgecolor=INK, linewidth=1.4))
    for side in (-1, 1):
        ax.add_patch(
            mpatches.Ellipse(
                (side * eye_dx, eye_y), eye_w, eye_h, facecolor=ELEVATED_BG, edgecolor=INK, linewidth=1.0, zorder=3
            )
        )
        ax.add_patch(mpatches.Circle((side * eye_dx, eye_y), eye_h * 0.28, facecolor=INK, zorder=4))
        brow_y = eye_y + eye_h * 0.5 + 0.05
        sns.lineplot(
            x=[side * eye_dx - 0.06, side * eye_dx + 0.06],
            y=[brow_y - side * brow_slant, brow_y + side * brow_slant],
            color=INK,
            linewidth=1.8,
            solid_capstyle="round",
            zorder=3,
            ax=ax,
        )

    nose_w = 0.05
    nose_bottom = -(0.06 + 0.12 * nose_f) * face_h
    nose_color = tuple(c * 0.7 for c in to_rgb(color))
    ax.add_patch(
        mpatches.Polygon(
            [[0, -0.02 * face_h], [-nose_w, nose_bottom], [nose_w, nose_bottom]],
            facecolor=nose_color,
            edgecolor=INK,
            linewidth=0.8,
            zorder=3,
        )
    )

    mouth_half = 0.14 * face_w
    mouth_x = np.linspace(-mouth_half, mouth_half, 25)
    mouth_y = -0.28 * face_h + curve * 0.09 * (mouth_x / mouth_half) ** 2
    sns.lineplot(x=mouth_x, y=mouth_y, color=INK, linewidth=1.8, solid_capstyle="round", zorder=3, ax=ax)

    ax.text(0, -0.68, row[OBSERVATION], ha="center", va="top", fontsize=7.5, fontweight="bold", color=INK)
    ax.set_xlim(-0.7, 0.7)
    ax.set_ylim(-0.9, 0.68)
    ax.set_aspect("equal")
    ax.axis("off")

# Style
fig.suptitle("chernoff-basic · python · seaborn · anyplot.ai", fontsize=14, fontweight="medium", y=0.965, color=INK)

legend_handles = [mpatches.Patch(facecolor=class_colors[c], edgecolor=INK, linewidth=1.0, label=c) for c in classes]
fig.legend(
    handles=legend_handles,
    title=WINE_CLASS,
    loc="lower right",
    bbox_to_anchor=(0.97, 0.01),
    ncol=len(classes),
    fontsize=8,
    title_fontsize=8,
    frameon=True,
)

key_lines = [f"{feature} ← {VARIABLES[i]}" for i, feature in enumerate(FEATURES)]
fig.text(
    0.03,
    0.02,
    "Key\n"
    + "   |   ".join(key_lines[: len(key_lines) // 2])
    + "\n"
    + "   |   ".join(key_lines[len(key_lines) // 2 :]),
    ha="left",
    va="bottom",
    fontsize=8,
    color=INK_SOFT,
    linespacing=1.4,
)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
