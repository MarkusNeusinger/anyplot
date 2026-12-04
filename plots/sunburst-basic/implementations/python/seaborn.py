""" anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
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
ax = fig.add_axes((0.055, 0.03, 0.89, 0.89), projection="polar")
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_axis_off()

hole = 0.75  # radial units; each ring is one unit wide
ax.set_rorigin(-hole)
ax.set_ylim(0, len(rings))
unit_pt = fig.get_figheight() * 72 * 0.89 / 2 / (hole + len(rings))

# Outer ring first: each ring is a seaborn histplot whose bin edges are the cumulative
# value shares of its nodes, so bar width is the angle; the bar height reaches the ring's outer edge
for level in reversed(range(len(rings))):
    names, values, colors, size = rings[level]
    edges = np.concatenate([[0], np.cumsum(values)]) / values.sum() * 2 * np.pi
    mids_theta = (edges[:-1] + edges[1:]) / 2
    ring_df = pd.DataFrame({"theta": mids_theta, "node": range(len(values)), "reach": float(level + 1)})
    sns.histplot(
        data=ring_df,
        x="theta",
        weights="reach",
        hue="node",
        palette=dict(enumerate(colors)),
        bins=edges.tolist(),
        multiple="layer",
        legend=False,
        edgecolor=PAGE_BG,
        linewidth=2,
        alpha=1,
        ax=ax,
    )
ax.set_ylim(0, len(rings))
ax.set_rorigin(-hole)

for level, (names, values, colors, size) in enumerate(rings):
    edges = np.concatenate([[0], np.cumsum(values)]) / values.sum() * 360
    r_mid = level + 0.5
    for lo, hi, name, color in zip(edges[:-1], edges[1:], names, colors, strict=True):
        ang = 90 - (lo + hi) / 2  # screen angle of the wedge middle, counter-clockwise from east
        arc_pt = np.radians(hi - lo) * (hole + r_mid) * unit_pt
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
            np.radians((lo + hi) / 2),
            r_mid,
            text,
            ha="center",
            va="center",
            rotation=rotation,
            rotation_mode="anchor",
            fontsize=size,
            fontweight="bold" if level == 0 else "normal",
            color=label_ink(color),
        )

ax.text(0, -hole, f"{df[VALUE].sum()} MB", ha="center", va="center", fontsize=13, fontweight="bold", color=INK)

fig.suptitle("sunburst-basic · python · seaborn · anyplot.ai", fontsize=14, fontweight="bold", y=0.965, color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
