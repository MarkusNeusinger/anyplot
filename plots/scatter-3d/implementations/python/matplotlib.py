""" anyplot.ai
scatter-3d: 3D Scatter Plot
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mpl_toolkits.mplot3d.art3d import Line3DCollection


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: chloride takes position 1, sodium position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
X = "x (Å)"  # role: x
Y = "y (Å)"  # role: y
Z = "z (Å)"  # role: z
ION = "Ion"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("atoms.csv")
# Rock salt (NaCl) crystal: 5 x 5 x 5 ions, 2.82 Å apart; chloride and sodium alternate along every row
SPACING = 2.82
index = np.indices((5, 5, 5)).reshape(3, -1).T
df = pd.DataFrame(index * SPACING, columns=[X, Y, Z])
df[ION] = np.where(index.sum(axis=1) % 2 == 0, "Chloride (Cl⁻)", "Sodium (Na⁺)")

# Plot: reads only df and the constants above
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0, 0, 1, 1), projection="3d", computed_zorder=False)
ax.set_facecolor(PAGE_BG)
ax.set_proj_type("ortho")
ax.view_init(elev=23, azim=-70)

# One scale on all three axes, starting at zero
limit = round(np.nanmax(df[[X, Y, Z]].to_numpy()), 1)
ax.set_xlim(0, limit)
ax.set_ylim(0, limit)
ax.set_zlim(0, limit)
ax.set_box_aspect((1, 1, 1), zoom=0.96)

# Thin drop lines from every ion to the floor
elevated = df[df[Z] > 0]
drops = [[(x, y, z), (x, y, 0)] for x, y, z in zip(elevated[X], elevated[Y], elevated[Z], strict=True)]
ax.add_collection3d(Line3DCollection(drops, colors=INK_SOFT, linewidths=0.4, alpha=0.5, zorder=1))

# Ions: opaque, one color per species, drawn far to near by the 3D engine
for i, (ion, rows) in enumerate(df.groupby(ION, sort=False)):
    ax.scatter(
        rows[X],
        rows[Y],
        rows[Z],
        color=IMPRINT_PALETTE[i],
        s=60,
        alpha=1.0,
        edgecolors=PAGE_BG,
        linewidth=0.5,
        label=ion,
        depthshade=False,
        zorder=2,
    )

ax.set_xlabel(X, fontsize=11, labelpad=8, color=INK)
ax.set_ylabel(Y, fontsize=11, labelpad=14, color=INK)
ax.set_zlabel(Z, fontsize=11, labelpad=10, color=INK)
ax.set_xticks(np.linspace(0, limit, 3))
ax.set_yticks(np.linspace(0, limit, 3))
ax.set_zticks(np.linspace(0, limit, 3))
ax.tick_params(labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT, pad=0)
ax.tick_params(axis="x", pad=1)
ax.tick_params(axis="y", pad=9)
ax.tick_params(axis="z", pad=5)
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.set_major_formatter("{x:.1f}")

title = "Rock Salt Lattice · scatter-3d · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", color=INK, y=0.97)

# Panes: faint fills, readable axis lines, a grid fainter than the points
for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.pane.set_facecolor(INK_SOFT)
    axis.pane.set_alpha(0.05)
    axis.pane.set_edgecolor(INK_SOFT)
    axis.line.set_color(INK)
    axis.line.set_linewidth(1.2)
    axis._axinfo["grid"].update(color=INK_SOFT, linewidth=0.4, alpha=0.2)

legend = fig.legend(
    title=None,
    loc="upper left",
    bbox_to_anchor=(0.01, 0.91),
    fontsize=8,
    title_fontsize=10,
    frameon=True,
    markerscale=1.2,
)
legend.get_frame().set_facecolor(PAGE_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
for text in [legend.get_title(), *legend.get_texts()]:
    text.set_color(INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
