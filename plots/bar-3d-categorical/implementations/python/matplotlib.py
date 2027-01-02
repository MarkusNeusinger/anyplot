""" anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.path import Path
from mpl_toolkits.mplot3d import proj3d


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for the value (marks stops: coloured bars sit on the page)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
FIELD = "Field"  # role: x_category
FERTILIZER = "Fertilizer"  # role: y_category
YIELD = "Wheat yield (t/ha)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
fields = ["North Field", "River Field", "Hill Field", "Orchard Field"]
fertilizers = ["Control", "Nitrogen", "Phosphate", "Compost"]
yields = [[3.1, 6.4, 4.2, 5.1], [3.6, 5.8, 4.6, 5.7], [2.4, 4.5, 3.3, 4.1], [3.9, 7.2, 5.0, 6.3]]
df = pd.DataFrame(
    {
        FIELD: [f for f in fields for _ in fertilizers],
        FERTILIZER: fertilizers * len(fields),
        YIELD: [v for row in yields for v in row],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=FIELD, columns=FERTILIZER, values=YIELD, sort=False)
top = np.nanmax(table.to_numpy())
norm = Normalize(vmin=np.nanmin(table.to_numpy()), vmax=top)
bar_size = 0.55
label_size = 8

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="3d", computed_zorder=False)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.0, right=0.86, bottom=0.04, top=0.93)

for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
    pane.fill = False
    pane.set_edgecolor(INK_SOFT)
    pane.set_alpha(0.4)
ax.grid(True, alpha=0.15, linewidth=0.4, color=INK)

ax.view_init(elev=52, azim=-58)
ax.set_zlim(0, top * 1.2)
ax.set_xlim(-0.6, len(table.index) - 0.4)
ax.set_ylim(-0.6, len(table.columns) - 0.4)

# The camera looks from high x and low y, so a bar is nearer the higher its field index and the lower its
# fertilizer index. Drawing far to near (computed_zorder is off) lets every bar cover the ones behind it.
depth_order = [(i, j) for i in range(len(table.index)) for j in reversed(range(len(table.columns)))]
corner_offsets = np.array([(dx, dy, dz) for dx in (-1, 1) for dy in (-1, 1) for dz in (0, 1)])
faces = [(0, 2, 6, 4), (1, 3, 7, 5), (0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6)]
label_px = np.array([(dx, dy) for dx in (-38, -19, 0, 19, 38) for dy in (-20, -10, 0, 10, 20)])
spots = sorted(
    ((dx, dy) for dx in np.linspace(-0.25, 0.25, 11) for dy in np.linspace(-0.25, 0.25, 11)), key=lambda d: np.hypot(*d)
)
fig.canvas.draw()  # settles the axes box so the screen positions below match the saved picture
proj = ax.get_proj()


def screen(x, y, z):
    x2, y2, _ = proj3d.proj_transform(x, y, z, proj)
    return ax.transData.transform(np.column_stack([x2, y2]))


# A label is drawn only where no nearer bar covers its patch of the lid
for n, (i, j) in enumerate(depth_order):
    value = table.iloc[i, j]
    if np.isnan(value):
        continue
    color = imprint_seq(norm(value))
    ax.bar3d(
        i - bar_size / 2,
        j - bar_size / 2,
        0,
        bar_size,
        bar_size,
        value,
        color=color,
        alpha=1.0,
        shade=True,
        zorder=2 * n,
    )

    lid = Path(
        screen(
            i + np.array([-1, 1, 1, -1]) * bar_size / 2, j + np.array([-1, -1, 1, 1]) * bar_size / 2, np.full(4, value)
        )
    )
    nearer = []
    for i2, j2 in depth_order[n + 1 :]:
        v2 = table.iloc[i2, j2]
        if np.isnan(v2):
            continue
        corners = corner_offsets * [bar_size / 2, bar_size / 2, 1] + [i2, j2, 0]
        corners[:, 2] *= v2
        xy = screen(corners[:, 0], corners[:, 1], corners[:, 2])
        nearer += [Path(xy[list(face)]) for face in faces]
    label_at = None
    for dx, dy in spots:
        patch = screen(np.array([i + dx]), np.array([j + dy]), np.array([value]))[0] + label_px
        if lid.contains_points(patch).all() and not any(face.contains_points(patch).any() for face in nearer):
            label_at = (i + dx, j + dy)
            break
    if label_at is None:
        continue
    ax.text(
        *label_at,
        value,
        f"{value:.1f}",
        ha="center",
        va="center",
        fontsize=label_size,
        color=INK,
        bbox={"boxstyle": "round,pad=0.08", "facecolor": PAGE_BG, "edgecolor": "none"},
        zorder=2 * n + 1,
    )

ax.set_xticks(range(len(table.index)), table.index, fontsize=8, color=INK_SOFT)
ax.set_yticks(range(len(table.columns)), table.columns, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="z", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="x", pad=-3)
ax.tick_params(axis="y", pad=-3)
ax.set_xlabel(FIELD, fontsize=9, color=INK, labelpad=6)
ax.set_ylabel(FERTILIZER, fontsize=9, color=INK, labelpad=6)
ax.set_zlabel(YIELD, fontsize=9, color=INK, labelpad=2)

title = "Crop Yield by Field & Fertilizer · bar-3d-categorical · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=4)

# Colorbar in its own axes
cbar_ax = fig.add_axes([0.89, 0.2, 0.02, 0.6])
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, cax=cbar_ax)
cbar.set_label(YIELD, fontsize=9, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
