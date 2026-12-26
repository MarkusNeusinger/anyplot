"""anyplot.ai
venn-basic: Venn Diagram
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
from itertools import combinations

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: one boolean membership column per set (its name is the set label), plus the inclusive size
BICYCLE = "Bicycle"  # role: set_a
BUS = "Bus"  # role: set_b
CAR = "Car"  # role: set_c
SIZE = "People"  # role: size
SET_COLUMNS = [BICYCLE, BUS, CAR]
WHAT_IS_COUNTED = "Ways to work used in one month"

# Data: replace this block with your own table, for example df = pd.read_csv("commuting.csv")
# One row per set and per overlap; the size counts every element of all the sets the row flags.
df = pd.DataFrame(
    {
        BICYCLE: [True, False, False, True, True, False, True],
        BUS: [False, True, False, True, False, True, True],
        CAR: [False, False, True, False, True, True, True],
        SIZE: [207, 254, 305, 61, 71, 91, 33],
    }
)

# Plot
members = df[SET_COLUMNS].fillna(False).to_numpy(dtype=bool)
sizes = df[SIZE].to_numpy(dtype=float)
n_sets = len(SET_COLUMNS)
n_flags = members.sum(axis=1)

# Exclusive count of each region by inclusion-exclusion over the rows that flag a superset of it
supersets = (members[None, :, :] | ~members[:, None, :]).all(axis=2)
sign = (-1.0) ** (n_flags[None, :] - n_flags[:, None])
counts = (supersets * sign * np.nan_to_num(sizes)[None, :]).sum(axis=1)
total = int(counts.sum())

# Circle areas follow the row of each set alone
set_sizes = np.array([np.nansum(sizes[(members == np.eye(n_sets, dtype=bool)[i]).all(axis=1)]) for i in range(n_sets)])
radii = np.sqrt(set_sizes / np.pi)

# Place circles so each pairwise overlap area matches its inclusive intersection size:
# bisect the center distance of all pairs at once on the lens-area formula
pairs = list(combinations(range(n_sets), 2))
r1 = np.array([radii[i] for i, j in pairs])
r2 = np.array([radii[j] for i, j in pairs])
target = np.array([np.nansum(sizes[(members == np.isin(np.arange(n_sets), [i, j])).all(axis=1)]) for i, j in pairs])
lo, hi = np.abs(r1 - r2), r1 + r2
for _ in range(60):
    d = (lo + hi) / 2
    a1 = np.arccos((d**2 + r1**2 - r2**2) / (2 * d * r1))
    a2 = np.arccos((d**2 + r2**2 - r1**2) / (2 * d * r2))
    root = np.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))
    lens = r1**2 * a1 + r2**2 * a2 - 0.5 * root
    lo = np.where(lens > target, d, lo)
    hi = np.where(lens > target, hi, d)
pair_dist = (lo + hi) / 2
centers = np.zeros((n_sets, 2))
centers[1, 0] = pair_dist[0]
if n_sets == 3:
    d01, d02, d12 = pair_dist
    centers[2, 0] = (d01**2 + d02**2 - d12**2) / (2 * d01)
    centers[2, 1] = -np.sqrt(max(d02**2 - centers[2, 0] ** 2, 0.0))
centers -= centers.mean(axis=0)

# Smooth circle outlines
theta = np.linspace(0, 2 * np.pi, 361)
df_circles = pd.concat(
    [
        pd.DataFrame(
            {
                "x": centers[i, 0] + radii[i] * np.cos(theta),
                "y": centers[i, 1] + radii[i] * np.sin(theta),
                "set": SET_COLUMNS[i],
            }
        )
        for i in range(n_sets)
    ],
    ignore_index=True,
)

# Count labels sit at the most interior point of each region
extent = (centers + radii[:, None]).max() + 0.1, (centers - radii[:, None]).min() - 0.1
gx, gy = np.meshgrid(np.linspace(extent[1], extent[0], 500), np.linspace(extent[1], extent[0], 500))
dist = np.stack([np.hypot(gx - centers[i, 0], gy - centers[i, 1]) for i in range(n_sets)])
inside = dist < radii[:, None, None]
margin = np.abs(dist - radii[:, None, None]).min(axis=0)
label_rows = []
for row, flags in enumerate(members):
    in_region = np.all(inside == flags[:, None, None], axis=0)
    best = np.where(in_region, margin, -1).argmax()
    label_rows.append({"x": gx.flat[best], "y": gy.flat[best], "label": str(int(np.nan_to_num(counts[row])))})
df_counts = pd.DataFrame(label_rows)

# Hover cells: a transparent grid over the circles names each region and its count
cell = (extent[0] - extent[1]) / 110
cx, cy = np.meshgrid(np.arange(extent[1] + cell / 2, extent[0], cell), np.arange(extent[1] + cell / 2, extent[0], cell))
cell_inside = np.stack([np.hypot(cx - centers[i, 0], cy - centers[i, 1]) < radii[i] for i in range(n_sets)])
hover_parts = []
for row, flags in enumerate(members):
    in_region = np.all(cell_inside == flags[:, None, None], axis=0)
    names = [SET_COLUMNS[i] for i in np.flatnonzero(flags)]
    region = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    region += " only" if len(names) < n_sets else ""
    hover_parts.append(
        pd.DataFrame(
            {
                "x": cx[in_region],
                "y": cy[in_region],
                "region": region,
                "amount": f"{int(np.nan_to_num(counts[row]))} {SIZE.lower()}",
            }
        )
    )
df_hover = pd.concat(hover_parts, ignore_index=True)

# The circles span 80 % of the canvas width; each set's name and total stand in the free corner beside it
bbox_x = [(centers[:, 0] - radii).min(), (centers[:, 0] + radii).max()]
bbox_y = [(centers[:, 1] - radii).min(), (centers[:, 1] + radii).max()]
half_width = (bbox_x[1] - bbox_x[0]) / 0.8 / 2
x_mid = sum(bbox_x) / 2
x_lim = [x_mid - half_width, x_mid + half_width]
pad_y = 0.01 * (bbox_y[1] - bbox_y[0])
y_lim = [bbox_y[0] - pad_y, bbox_y[1] + pad_y]
edge = 0.012 * (x_lim[1] - x_lim[0])
set_totals = [int(np.nansum(sizes[(members == np.eye(n_sets, dtype=bool)[i]).all(axis=1)])) for i in range(n_sets)]
name_layers = []
for i in range(n_sets):
    left, top = centers[i, 0] < 0, centers[i, 1] >= 0
    name_layers.append(
        geom_text(
            aes(x="x", y="y", label="label"),
            data=pd.DataFrame(
                {
                    "x": [x_lim[0] + edge if left else x_lim[1] - edge],
                    "y": [y_lim[1] - edge if top else y_lim[0] + 3 * edge],
                    "label": [f"{SET_COLUMNS[i]}\n{set_totals[i]}"],
                }
            ),
            size=6,
            fontface="bold",
            color=INK,
            hjust=0 if left else 1,
            vjust=1 if top else 0,
            lineheight=1.1,
        )
    )

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    plot_title=element_text(size=18, face="bold", hjust=0.5, color=INK),
    plot_subtitle=element_text(size=13, hjust=0.5, color=INK_SOFT),
    legend_position="none",
    axis_tooltip=element_blank(),
    plot_margin=[30, 0, 0, 0],
)

plot = (
    ggplot()
    + geom_polygon(aes(x="x", y="y", fill="set"), data=df_circles, alpha=0.4, size=0, tooltips="none")
    + geom_path(aes(x="x", y="y", group="set"), data=df_circles, color=INK_SOFT, size=1.5, tooltips="none")
    + geom_text(aes(x="x", y="y", label="label"), data=df_counts, size=7, fontface="bold", color=INK)
    + sum(name_layers[1:], name_layers[0])
    + geom_tile(
        aes(x="x", y="y"),
        data=df_hover,
        width=cell,
        height=cell,
        fill=INK,
        alpha=0.01,
        size=0,
        tooltips=layer_tooltips().title("@region").line("@amount"),
    )
    + scale_fill_manual(values=dict(zip(SET_COLUMNS, IMPRINT_PALETTE, strict=False)))
    + coord_fixed(ratio=1, xlim=x_lim, ylim=y_lim)
    + labs(
        title="venn-basic · python · letsplot · anyplot.ai", subtitle=f"{WHAT_IS_COUNTED}, {total} people altogether"
    )
    + theme_void()
    + anyplot_theme
    + ggsize(600, 600)
)

# The fixed aspect leaves the canvas edges transparent: a one-panel grid paints the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save as PNG and HTML with theme suffix
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot-images subdirectory if needed
if os.path.exists(f"lets-plot-images/plot-{THEME}.png"):
    os.rename(f"lets-plot-images/plot-{THEME}.png", f"plot-{THEME}.png")
if os.path.exists(f"lets-plot-images/plot-{THEME}.html"):
    os.rename(f"lets-plot-images/plot-{THEME}.html", f"plot-{THEME}.html")
if os.path.exists("lets-plot-images") and not os.listdir("lets-plot-images"):
    os.rmdir("lets-plot-images")
