""" anyplot.ai
scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
MARKER_CYCLE = ["D", "X", "o", "s", "^", "v", "P", "*"]  # one marker per category, in order
MARKER_AREA = 300  # marker area in points squared, the same for every point
DIAMOND = "D"  # the marker whose edge lies nearer than its corner
UNIT_TOLERANCE = 0.01  # a point within this of modulus 1 counts as lying on the unit circle
SUM_OF = (1, 6)  # the arbitrary points z_i whose sum replaces the root sum

# Columns: set these to your table's column names
REAL = "Re(z)"  # role: real
IMAGINARY = "Im(z)"  # role: imaginary
LABEL = "Label"  # role: label
CATEGORY = "Category"  # role: extra
MAGNITUDE = "Magnitude |z|"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("complex_numbers.csv")
roots_of_unity = [np.exp(2j * np.pi * k / 3) for k in range(3)]
arbitrary_points = [2.5 + 1.5j, -1.8 + 2.2j, 1.0 - 2.0j, -2.5 - 1.0j, 0.5 + 2.8j, -1.2 - 2.5j, 3.0 + 0.0j]
partial_sum = sum(arbitrary_points[i - 1] for i in SUM_OF)
all_points = roots_of_unity + [partial_sum] + arbitrary_points
sum_tex = "+".join(f"z_{{{i}}}" for i in SUM_OF)
sum_plain = "+".join(f"z{i}" for i in SUM_OF).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))

df = pd.DataFrame(
    {
        REAL: [z.real for z in all_points],
        IMAGINARY: [z.imag for z in all_points],
        LABEL: (
            [f"$\\omega_{k}$" for k in range(3)]
            + [f"${sum_tex}$"]
            + [f"$z_{{{i + 1}}}$" for i in range(len(arbitrary_points))]
        ),
        CATEGORY: ["Roots of Unity"] * 3 + [f"Sum {sum_plain}"] + ["Arbitrary Points"] * len(arbitrary_points),
        MAGNITUDE: [abs(z) for z in all_points],
    }
)

# Plot: reads only df and the constants above
categories = list(df[CATEGORY].unique())
colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(categories))]  # repeats past eight categories
cat_colors = dict(zip(categories, colors, strict=True))

# Square canvas (2400×2400 px): the complex plane alone, with equal units on both axes
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.subplots_adjust(left=0.095, right=0.955, bottom=0.085, top=0.945)

# Limits with room for the labels beyond the outermost points
limit = max(df[REAL].abs().max(), df[IMAGINARY].abs().max(), 1.0) * 1.3
ax.set_xlim(-limit, limit)
ax.set_ylim(-limit, limit)
ax.set_aspect("equal", adjustable="box")

# Vectors from the origin; each arrowhead ends at the edge of its marker
marker_radius_pt = 0.5 * np.sqrt(MARKER_AREA) + 0.75  # circle radius plus half the edge line
cat_markers = dict(zip(categories, MARKER_CYCLE, strict=False))
for _, row in df.iterrows():
    shrink_pt = marker_radius_pt
    if cat_markers.get(row[CATEGORY], "o") == DIAMOND:  # a diamond's edge is nearer than its corner, by direction
        shrink_pt = (
            0.707 * np.sqrt(MARKER_AREA) / (abs(row[REAL]) + abs(row[IMAGINARY])) * np.hypot(row[REAL], row[IMAGINARY])
        )
    ax.annotate(
        "",
        xy=(row[REAL], row[IMAGINARY]),
        xytext=(0, 0),
        arrowprops={
            "arrowstyle": "-|>,head_length=0.7,head_width=0.35",
            "color": cat_colors[row[CATEGORY]],
            "lw": 1.6,
            "shrinkA": 0,
            "shrinkB": shrink_pt,
            "mutation_scale": 16,
        },
        zorder=3,
    )

# Main scatter with hue and style encoding
sns.scatterplot(
    data=df,
    x=REAL,
    y=IMAGINARY,
    hue=CATEGORY,
    style=CATEGORY,
    s=MARKER_AREA,
    markers=[MARKER_CYCLE[i % len(MARKER_CYCLE)] for i in range(len(categories))],
    palette=colors,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    zorder=5,
    ax=ax,
    legend="full",
)

# Polygon through the points of unit modulus, ordered by angle
on_circle = df[(df[MAGNITUDE] - 1).abs() < UNIT_TOLERANCE]
ring = on_circle.iloc[:0]
if len(on_circle) >= 3:
    order = np.argsort(np.arctan2(on_circle[IMAGINARY], on_circle[REAL]))
    ring = on_circle.iloc[np.append(order, order[0])]
    ax.plot(ring[REAL], ring[IMAGINARY], ls="-", color=IMPRINT_PALETTE[0], lw=2.0, alpha=0.4, zorder=3)

# Unit circle — dashed reference at r=1
theta = np.linspace(0, 2 * np.pi, 200)
ax.plot(np.cos(theta), np.sin(theta), ls="--", color=INK_MUTED, lw=1.8, alpha=0.8, label="Unit Circle")

# Style
title = "scatter-complex-plane · python · seaborn · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * (67 / n if n > 67 else 1.0)))
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.975)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.axhline(0, color=INK_SOFT, lw=1.0, zorder=0)
ax.axvline(0, color=INK_SOFT, lw=1.0, zorder=0)

sns.despine(ax=ax, left=True, bottom=True)

ax.xaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

ax.set_xlabel(REAL, fontsize=10, labelpad=8, color=INK)
ax.set_ylabel(IMAGINARY, fontsize=10, labelpad=8, color=INK)

# Legend — keep category + unit circle entries
handles, leg_labels = ax.get_legend_handles_labels()
wanted = set(categories) | {"Unit Circle"}
keep = [(h, lbl) for h, lbl in zip(handles, leg_labels, strict=False) if lbl in wanted]
legend = ax.legend(
    [h for h, _ in keep],
    [lbl for _, lbl in keep],
    fontsize=8,
    markerscale=0.6,
    loc="lower right",
    framealpha=0.95,
    edgecolor=INK_SOFT,
    fancybox=True,
    labelcolor=INK,
)

# Labels with the rectangular form a+bi, each set right beside its own point: try positions around the
# point, nearest first, and take the first one clear of markers, vectors, axes, circle, legend and labels
labels = []
for _, row in df.iterrows():
    sign = "-" if row[IMAGINARY] < 0 else "+"
    rect_form = f"{row[REAL]:.1f}{sign}{abs(row[IMAGINARY]):.1f}i".replace("-0.0", "0.0").replace("+-", "-")
    labels.append(
        ax.annotate(
            f"{row[LABEL]}\n{rect_form}",
            xy=(row[REAL], row[IMAGINARY]),
            xytext=(0, 0),
            textcoords="figure pixels",
            multialignment="center",
            ha="center",
            va="center",
            fontsize=9,
            color=INK,
            fontweight="medium",
            bbox={
                "boxstyle": "round,pad=0.3",
                "facecolor": ELEVATED_BG,
                "edgecolor": INK_SOFT,
                "alpha": 0.9,
                "linewidth": 0.5,
            },
            zorder=6,
        )
    )
fig.canvas.draw()

px_per_pt = fig.dpi / 72
points_px = ax.transData.transform(df[[REAL, IMAGINARY]].to_numpy())
origin_px = ax.transData.transform((0, 0))
disc_px = 0.707 * np.sqrt(MARKER_AREA) * px_per_pt + 4  # reach of the widest marker, a diamond corner
frame = ax.get_window_extent()
leg_box = legend.get_window_extent()

# Everything a label must stay clear of, sampled as pixel points: vectors, axes, polygon and unit circle
ray = np.linspace(0, 1, 60)[:, None]
obstacles = [origin_px + ray * (p - origin_px) for p in points_px]
obstacles.append(np.column_stack([np.linspace(frame.x0, frame.x1, 300), np.full(300, origin_px[1])]))
obstacles.append(np.column_stack([np.full(300, origin_px[0]), np.linspace(frame.y0, frame.y1, 300)]))
obstacles.append(ax.transData.transform(np.column_stack([np.cos(theta), np.sin(theta)])))
if len(ring) > 1:
    corners = ax.transData.transform(ring[[REAL, IMAGINARY]].to_numpy())
    obstacles += [a + ray * (b - a) for a, b in zip(corners[:-1], corners[1:], strict=True)]
obstacles = np.vstack(obstacles)

angles = np.deg2rad(np.arange(0, 360, 15))
placed = []
for i, text in enumerate(labels):
    box = text.get_bbox_patch().get_window_extent()
    half_w, half_h = box.width / 2, box.height / 2
    outward = np.arctan2(*(points_px[i] - origin_px)[::-1])
    turn = np.abs((angles - outward + np.pi) % (2 * np.pi) - np.pi)
    best, best_cost = None, None
    for gap_pt in (3, 9, 16, 24):
        d = disc_px + gap_pt * px_per_pt
        for a in angles[np.argsort(turn, kind="stable")]:
            ux, uy = np.cos(a), np.sin(a)
            cx, cy = points_px[i, 0] + ux * (d + half_w * abs(ux)), points_px[i, 1] + uy * (d + half_h * abs(uy))
            x0, x1, y0, y1 = cx - half_w - 3, cx + half_w + 3, cy - half_h - 3, cy + half_h + 3
            hit = int(
                np.sum(
                    (obstacles[:, 0] > x0) & (obstacles[:, 0] < x1) & (obstacles[:, 1] > y0) & (obstacles[:, 1] < y1)
                )
            )
            gap_x = np.maximum(np.maximum(x0 - points_px[:, 0], points_px[:, 0] - x1), 0)
            gap_y = np.maximum(np.maximum(y0 - points_px[:, 1], points_px[:, 1] - y1), 0)
            hit += 1000 * int(np.sum(np.hypot(gap_x, gap_y) < disc_px))
            hit += 1000 * int(x0 < leg_box.x1 and x1 > leg_box.x0 and y0 < leg_box.y1 and y1 > leg_box.y0)
            hit += 1000 * sum(x0 < q[1] and x1 > q[0] and y0 < q[3] and y1 > q[2] for q in placed)
            hit += 1000 * int(x0 < frame.x0 or x1 > frame.x1 or y0 < frame.y0 or y1 > frame.y1)
            if best_cost is None or hit < best_cost:
                best, best_cost = (cx, cy, x0, x1, y0, y1), hit
            if hit == 0:
                break
        if best_cost == 0:
            break
    text.xyann = best[:2]
    placed.append((best[2], best[3], best[4], best[5]))

# Save — bbox_inches must stay default (None) to preserve exact 2400×2400 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
