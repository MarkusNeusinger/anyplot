"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import os

import matplotlib.colors as mcolors
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per top-level branch, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Segment label colors follow each wedge's own fill (a data color, independent of the theme)
WEDGE_LABEL_LIGHT = "#F0EFE8"
WEDGE_LABEL_DARK = "#1A1A17"

sns.set_theme(style="white", context="notebook", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG})

# Columns: set these to your table's column names
LEVEL_1 = "Directory"  # role: level_1
LEVEL_2 = "Subdirectory"  # role: level_2
LEVEL_3 = "Folder"  # role: level_3
SIZE = "Size (MB)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("disk_usage.csv")
# A repository's disk usage: top-level directories, subdirectories and leaf folders, in MB
tree = {
    "src": {
        "components": {"widgets": 42, "forms": 28},
        "services": {"api-client": 35, "auth": 18},
        "utils": {"helpers": 15, "validators": 10},
    },
    "assets": {"images": {"icons": 22, "photos": 48}, "fonts": {"sans": 8, "serif": 6}},
    "tests": {"integration": {"api": 24, "e2e": 30}, "unit": {"components": 20, "services": 16}},
    "docs": {"guides": {"getting-started": 5, "tutorials": 9}, "reference": {"api": 12, "changelog": 3}},
}
df = pd.DataFrame(
    [
        {LEVEL_1: top, LEVEL_2: mid, LEVEL_3: leaf, SIZE: size}
        for top, subdirs in tree.items()
        for mid, leaves in subdirs.items()
        for leaf, size in leaves.items()
    ]
)

# Plot: reads only df and the constants above
branches = list(dict.fromkeys(df[LEVEL_1]))
level1 = df.groupby(LEVEL_1, sort=False)[SIZE].sum()
level2 = df.groupby([LEVEL_1, LEVEL_2], sort=False)[SIZE].sum()

# Branch hue per top-level directory; the rings lighten monotonically moving outward
level1_colors, level2_colors, level3_colors = [], [], []
for branch in branches:
    tints = sns.light_palette(IMPRINT_PALETTE[branches.index(branch) % len(IMPRINT_PALETTE)], n_colors=6)
    level1_colors.append(tints[-1])
    level2_colors += [tints[4]] * (level2[branch].shape[0])
    level3_colors += [tints[3]] * int((df[LEVEL_1] == branch).sum())

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

hole = 0.2
widths = [0.28, 0.4, 0.4]
radii = [hole + widths[0], hole + widths[0] + widths[1], hole + sum(widths)]
ring_kwargs = {"startangle": 90, "counterclock": False}
edge = {"edgecolor": PAGE_BG, "linewidth": 2}

rings = [
    (level1.to_numpy(), level1_colors, list(level1.index)),
    (level2.to_numpy(), level2_colors, [name for _, name in level2.index]),
    (df[SIZE].to_numpy(), level3_colors, list(df[LEVEL_3])),
]
wedge_sets = []
for (values, colors, _), radius, width in zip(rings, radii, widths, strict=True):
    wedges, _ = ax.pie(values, radius=radius, colors=colors, wedgeprops={"width": width, **edge}, **ring_kwargs)
    wedge_sets.append(wedges)

ax.set_aspect("equal")
limit = radii[-1] * 1.04
ax.set_xlim(-limit, limit)
ax.set_ylim(-limit, limit)
ax.set_title("sunburst-basic · python · seaborn · anyplot.ai", fontsize=15, fontweight="bold", color=INK, pad=14)
plt.tight_layout()

# Radial labels, drawn only where the text fits inside its own wedge
fontsizes = [13, 10, 10]
pt_per_unit = (ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]) * 72 / fig.dpi
for (_, colors, names), wedges, radius, width, fontsize in zip(
    rings, wedge_sets, radii, widths, fontsizes, strict=True
):
    r_mid = radius - width / 2
    for wedge, color, name in zip(wedges, colors, names, strict=True):
        angle = (wedge.theta1 + wedge.theta2) / 2
        arc_pt = r_mid * np.radians(wedge.theta2 - wedge.theta1) * pt_per_unit
        text_pt = 0.58 * fontsize * len(name)
        if arc_pt < 1.25 * fontsize or text_pt > 0.95 * width * pt_per_unit:
            continue
        luminance = np.dot(mcolors.to_rgb(color), [0.299, 0.587, 0.114])
        fill = WEDGE_LABEL_DARK if luminance > 0.5 else WEDGE_LABEL_LIGHT
        halo = WEDGE_LABEL_LIGHT if fill == WEDGE_LABEL_DARK else WEDGE_LABEL_DARK
        ax.text(
            r_mid * np.cos(np.radians(angle)),
            r_mid * np.sin(np.radians(angle)),
            name,
            ha="center",
            va="center",
            rotation=angle if np.cos(np.radians(angle)) >= 0 else angle + 180,
            rotation_mode="anchor",
            fontsize=fontsize,
            fontweight="bold" if fontsize > 11 else "normal",
            color=fill,
            path_effects=[path_effects.withStroke(linewidth=2, foreground=halo)],
        )

# Center total
ax.text(0, 0, f"{df[SIZE].sum():g}\nMB", ha="center", va="center", fontsize=16, fontweight="bold", color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
