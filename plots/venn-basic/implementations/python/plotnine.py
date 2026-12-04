""" anyplot.ai
venn-basic: Venn Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def lens_area(r1, r2, d):
    """Area shared by two circles of radii r1, r2 whose centres are d apart."""
    d = np.clip(d, abs(r1 - r2), r1 + r2)
    a1 = np.clip((d**2 + r1**2 - r2**2) / (2 * d * r1), -1, 1)
    a2 = np.clip((d**2 + r2**2 - r1**2) / (2 * d * r2), -1, 1)
    kite = 0.5 * np.sqrt(np.clip((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2), 0, None))
    return r1**2 * np.arccos(a1) + r2**2 * np.arccos(a2) - kite


# Columns: set these to your table's column names
SET_A = "Python Developers"  # role: set_a
SET_B = "Data Scientists"  # role: set_b
SET_C = "ML Engineers"  # role: set_c
SIZE = "Members"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("sets.csv")
# One row per set and per overlap; a True flag means the row's size covers that set. Sizes are
# inclusive, so an overlap counts the elements of every larger overlap it contains.
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [100, 80, 60, 30, 20, 25, 10],
    }
)

# Plot: reads only df and the constants above
names = [col for col in df.columns if col != SIZE]
n_sets = len(names)
flags = df[names].to_numpy(dtype=bool)


def inclusive(members):
    """Inclusive size of the intersection of the sets at these positions (0 when the table has no row)."""
    wanted = np.isin(np.arange(n_sets), members)
    return df.loc[(flags == wanted).all(axis=1), SIZE].sum()


radius = np.array([np.sqrt(inclusive((k,)) / np.pi) for k in range(n_sets)])


# Centre distances that make each pairwise lens area equal to the intersection size
dist = np.zeros((n_sets, n_sets))
for i in range(n_sets):
    for j in range(i + 1, n_sets):
        grid = np.linspace(abs(radius[i] - radius[j]), radius[i] + radius[j], 2000)
        areas = lens_area(radius[i], radius[j], grid)
        dist[i, j] = dist[j, i] = np.interp(inclusive((i, j)), areas[::-1], grid[::-1])

# Set 0 at the origin, set 1 to its right, every further set below by the triangle of its distances
centres = np.zeros((n_sets, 2))
centres[1] = (dist[0, 1], 0)
for k in range(2, n_sets):
    cx = (dist[0, k] ** 2 - dist[1, k] ** 2 + dist[0, 1] ** 2) / (2 * dist[0, 1])
    centres[k] = (cx, -np.sqrt(max(dist[0, k] ** 2 - cx**2, 0)))
centres = centres - centres.mean(axis=0)

x_lo, x_hi = (centres[:, 0] - radius).min(), (centres[:, 0] + radius).max()
y_lo, y_hi = (centres[:, 1] - radius).min(), (centres[:, 1] + radius).max()
span = max(x_hi - x_lo, y_hi - y_lo) * 1.3
x_mid, y_mid = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2 - span * 0.02
xlim = (x_mid - span / 2, x_mid + span / 2)
ylim = (y_mid - span / 2, y_mid + span / 2)

# Exclusive count of every region: inclusion-exclusion over the intersections that contain it
regions = []
for code in range(1, 2**n_sets):
    inside = [k for k in range(n_sets) if code >> k & 1]
    count = 0
    for outer in range(1, 2**n_sets):
        if outer & code == code:
            members = [k for k in range(n_sets) if outer >> k & 1]
            count += (-1) ** (len(members) - len(inside)) * inclusive(members)
    regions.append((inside, count))
# Each count sits where its region is widest: the grid point farthest from every circle outline
gx, gy = np.meshgrid(np.linspace(*xlim, 600), np.linspace(*ylim, 600))
gap = np.stack([np.hypot(gx - c[0], gy - c[1]) - r for c, r in zip(centres, radius, strict=True)])
margin = np.abs(gap).min(axis=0)
count_rows = []
for inside, count in regions:
    mask = (gap < 0) == np.array([k in inside for k in range(n_sets)])[:, None, None]
    mask = mask.all(axis=0)
    best = np.argmax(np.where(mask, margin, -1))
    count_rows.append({"x": gx.flat[best], "y": gy.flat[best], "label": str(count)})
count_df = pd.DataFrame(count_rows)

# Set names sit directly above their circle, or below it for a circle in the lower half
name_rows = []
for k, name in enumerate(names):
    above = 1.0 if centres[k, 1] >= 0 else -1.0
    pos = centres[k] + np.array([0.0, above * (radius[k] + span * 0.05)])
    name_rows.append({"x": pos[0], "y": pos[1], "label": name.replace(" ", "\n", 1)})
name_df = pd.DataFrame(name_rows)

angles = np.linspace(0, 2 * np.pi, 181)
circle_df = pd.concat(
    [
        pd.DataFrame({"x": c[0] + r * np.cos(angles), "y": c[1] + r * np.sin(angles), "set": name})
        for name, c, r in zip(names, centres, radius, strict=True)
    ],
    ignore_index=True,
)

plot = (
    ggplot()
    + geom_polygon(aes(x="x", y="y", fill="set", group="set"), data=circle_df, alpha=0.45, color=INK_SOFT, size=0.8)
    + geom_text(aes(x="x", y="y", label="label"), data=count_df, size=13, fontweight="bold", color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=name_df, size=11, fontweight="bold", color=INK_SOFT)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=names)
    + coord_fixed(xlim=xlim, ylim=ylim, expand=False)
    + labs(title="venn-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=13, ha="center", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
