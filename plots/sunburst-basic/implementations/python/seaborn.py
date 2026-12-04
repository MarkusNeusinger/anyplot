"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import os

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    context="notebook",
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
LEVEL_1 = "Directory"  # role: level_1
LEVEL_2 = "Subdirectory"  # role: level_2
LEVEL_3 = "Folder"  # role: level_3
VALUE = "Size (MB)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("disk_usage.csv")
# A repository's disk usage: level 1 top-level directories, level 2 subdirectories, level 3 leaf folders
tree = {
    "src/": {
        "components/": {"widgets/": 42, "forms/": 28},
        "services/": {"api-client/": 35, "auth/": 18},
        "utils/": {"helpers/": 15, "validators/": 10},
    },
    "assets/": {"images/": {"icons/": 22, "photos/": 48}, "fonts/": {"sans/": 8, "serif/": 6}},
    "tests/": {"integration/": {"api/": 24, "e2e/": 30}, "unit/": {"components/": 20, "services/": 16}},
    "docs/": {"guides/": {"getting-started/": 5, "tutorials/": 9}, "reference/": {"api/": 12, "changelog/": 3}},
}
df = pd.DataFrame(
    [
        {LEVEL_1: top, LEVEL_2: sub, LEVEL_3: leaf, VALUE: size}
        for top, subs in tree.items()
        for sub, leaves in subs.items()
        for leaf, size in leaves.items()
    ]
)

# Plot: reads only df and the constants above
RING_WIDTH_PT = 50.0  # approximate ring thickness in points, used by the fits-in-wedge test


def label_ink(fill):
    r, g, b = mcolors.to_rgb(fill)
    return "#1A1A17" if 0.299 * r + 0.587 * g + 0.114 * b > 0.5 else "#F0EFE8"


tops = df.groupby(LEVEL_1, sort=False)[VALUE].sum()
mids = df.groupby([LEVEL_1, LEVEL_2], sort=False)[VALUE].sum()
leaves = df.groupby([LEVEL_1, LEVEL_2, LEVEL_3], sort=False)[VALUE].sum()

top_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(tops))]
tints = dict(zip(tops.index, [sns.light_palette(c, n_colors=6) for c in top_colors], strict=True))
mid_pos = mids.groupby(level=0).cumcount().to_numpy()
leaf_pos = leaves.groupby(level=[0, 1]).cumcount().to_numpy()
mid_colors = [tints[k[0]][3 + j % 2] for k, j in zip(mids.index, mid_pos, strict=True)]
leaf_colors = [tints[k[0]][4 + j % 2] for k, j in zip(leaves.index, leaf_pos, strict=True)]

rings = [  # innermost first: (names, values, colors, label fontsize)
    (list(tops.index), tops.to_numpy(), top_colors, 14),
    ([k[1] for k in mids.index], mids.to_numpy(), mid_colors, 11),
    ([k[2] for k in leaves.index], leaves.to_numpy(), leaf_colors, 10),
]

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0.02, 0.02, 0.96, 0.89))
hole = 0.24
ring_width = (1 - hole) / len(rings)
unit_pt = RING_WIDTH_PT / ring_width

for level, (names, values, colors, size) in enumerate(rings):
    outer = hole + (level + 1) * ring_width
    wedges, _ = ax.pie(
        values,
        radius=outer,
        colors=colors,
        startangle=90,
        counterclock=False,
        wedgeprops={"width": ring_width, "edgecolor": PAGE_BG, "linewidth": 2},
    )
    r_mid = outer - ring_width / 2
    for wedge, name, color in zip(wedges, names, colors, strict=True):
        ang = (wedge.theta1 + wedge.theta2) / 2
        arc_pt = np.radians(wedge.theta2 - wedge.theta1) * r_mid * unit_pt
        text = name.rstrip("/")
        text_pt = 0.62 * size * len(text)  # bold text width estimate
        # Tangential if the word fits along the arc, radial if it fits across the ring, else no label
        if text_pt <= arc_pt * 0.9 and size * 1.3 <= RING_WIDTH_PT:
            rotation = ang - 90 if np.sin(np.radians(ang)) > 0 else ang + 90
        elif text_pt <= RING_WIDTH_PT * 0.9 and size * 1.3 <= arc_pt:
            rotation = ang if np.cos(np.radians(ang)) > 0 else ang + 180
        else:
            continue
        ax.text(
            r_mid * np.cos(np.radians(ang)),
            r_mid * np.sin(np.radians(ang)),
            text,
            ha="center",
            va="center",
            rotation=rotation,
            rotation_mode="anchor",
            fontsize=size,
            fontweight="bold" if level == 0 else "normal",
            color=label_ink(color),
        )

ax.text(0, 0, f"{df[VALUE].sum()} MB", ha="center", va="center", fontsize=13, fontweight="bold", color=INK)
ax.set_aspect("equal")
ax.set_xlim(-1.02, 1.02)
ax.set_ylim(-1.02, 1.02)

fig.suptitle("sunburst-basic · python · seaborn · anyplot.ai", fontsize=14, fontweight="bold", y=0.965, color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
