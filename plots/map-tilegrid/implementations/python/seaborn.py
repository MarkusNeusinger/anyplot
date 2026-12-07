""" anyplot.ai
map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-07
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (a sequential ramp is used here: tiles are filled cells)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
REGION = "Region"  # role: region
VALUE = "Renewable Energy Adoption (%)"  # role: value
ROW = "Grid row"  # role: row
COL = "Grid column"  # role: col

# Data: replace this block with your own table, for example df = pd.read_csv("regions.csv")
# US state tile grid positions: (row, col), row 0 = top
state_grid = {
    "ME": (0, 9),
    "VT": (1, 9),
    "NH": (1, 10),
    "WA": (2, 0),
    "ID": (2, 1),
    "MT": (2, 2),
    "ND": (2, 3),
    "MN": (2, 4),
    "WI": (2, 5),
    "MI": (2, 7),
    "NY": (2, 8),
    "MA": (2, 9),
    "RI": (2, 10),
    "OR": (3, 0),
    "WY": (3, 1),
    "SD": (3, 2),
    "IA": (3, 3),
    "IL": (3, 4),
    "IN": (3, 5),
    "OH": (3, 6),
    "PA": (3, 7),
    "NJ": (3, 8),
    "CT": (3, 9),
    "NV": (4, 0),
    "UT": (4, 1),
    "CO": (4, 2),
    "NE": (4, 3),
    "MO": (4, 4),
    "KY": (4, 5),
    "WV": (4, 6),
    "VA": (4, 7),
    "MD": (4, 8),
    "DE": (4, 9),
    "CA": (5, 0),
    "AZ": (5, 1),
    "NM": (5, 2),
    "KS": (5, 3),
    "TN": (5, 4),
    "NC": (5, 5),
    "SC": (5, 7),
    "OK": (6, 2),
    "AR": (6, 3),
    "MS": (6, 4),
    "AL": (6, 5),
    "GA": (6, 6),
    "TX": (7, 2),
    "LA": (7, 4),
    "FL": (7, 7),
    "AK": (8, 0),
    "HI": (8, 1),
}
# Renewable energy adoption (%): structured synthetic data by US state
regional_base = {
    "WA": 74,
    "OR": 66,
    "CA": 58,
    "ID": 54,
    "MT": 48,
    "WY": 28,
    "NV": 36,
    "UT": 30,
    "CO": 42,
    "AZ": 38,
    "NM": 37,
    "ND": 44,
    "SD": 50,
    "NE": 36,
    "KS": 40,
    "MN": 33,
    "IA": 40,
    "MO": 23,
    "IL": 21,
    "WI": 26,
    "MI": 24,
    "IN": 19,
    "OH": 20,
    "WV": 17,
    "KY": 21,
    "TN": 24,
    "NC": 33,
    "SC": 28,
    "GA": 30,
    "AL": 22,
    "MS": 21,
    "FL": 28,
    "TX": 33,
    "LA": 19,
    "AR": 26,
    "OK": 36,
    "NY": 30,
    "PA": 23,
    "NJ": 27,
    "CT": 28,
    "MA": 30,
    "VT": 53,
    "NH": 40,
    "ME": 56,
    "MD": 28,
    "DE": 26,
    "VA": 26,
    "RI": 18,
    "HI": 45,
    "AK": 32,
}
np.random.seed(42)
df = pd.DataFrame(
    {
        REGION: list(state_grid),
        VALUE: np.clip([regional_base[s] + np.random.normal(0, 2) for s in state_grid], 10, 80),
        ROW: [rc[0] for rc in state_grid.values()],
        COL: [rc[1] for rc in state_grid.values()],
    }
)

# Plot: reads only df and the constants above
n_rows = df[ROW].max() + 1
n_cols = df[COL].max() + 1
grid = df.pivot(index=ROW, columns=COL, values=VALUE).reindex(index=range(n_rows), columns=range(n_cols))
labels = df.pivot(index=ROW, columns=COL, values=REGION).reindex(index=range(n_rows), columns=range(n_cols))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.03, right=0.97, top=0.92, bottom=0.17)
cax = fig.add_axes([0.2, 0.09, 0.6, 0.025])
sns.heatmap(
    grid,
    mask=grid.isna(),
    annot=labels.fillna(""),
    fmt="",
    annot_kws={"fontsize": 8.5, "fontweight": "bold"},
    cmap=imprint_seq,
    vmin=np.floor(df[VALUE].min() / 10) * 10,
    vmax=np.ceil(df[VALUE].max() / 10) * 10,
    square=True,
    linewidths=2.5,
    linecolor=PAGE_BG,
    cbar_ax=cax,
    cbar_kws={"orientation": "horizontal"},
    ax=ax,
)
ax.axis("off")
# Label ink follows the tile's luminance, so every abbreviation clears 4.5:1
for text, face in zip(ax.texts, ax.collections[0].get_facecolors()[~grid.isna().to_numpy().ravel()], strict=True):
    lum = 0.2126 * face[0] ** 2.2 + 0.7152 * face[1] ** 2.2 + 0.0722 * face[2] ** 2.2
    text.set_color("#1A1A17" if lum > 0.18 else "#F0EFE8")

cax.tick_params(labelsize=8, colors=INK_SOFT, length=0)
cax.set_xlabel(VALUE, fontsize=9, color=INK, labelpad=5)
sns.despine(ax=cax, left=True, bottom=True)

ax.set_title(
    "Renewable Energy by State · map-tilegrid · python · seaborn · anyplot.ai",
    fontsize=9.5,
    fontweight="medium",
    color=INK,
    pad=8,
)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
