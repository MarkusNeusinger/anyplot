"""anyplot.ai
radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    geom_text_repel,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per sector in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ARC_START = math.pi * 3 / 4  # 270-degree arc, the open gap sits at the top for the ring names
ARC_SPAN = math.pi * 3 / 2
ITEM_SPREAD = 0.64  # share of a sector's angle that the items of one cell spread over
RING_TINT = 0.045  # extra INK opacity per ring step, so the later horizons read darker

# Columns: set these to your table's column names
NAME = "Innovation"  # role: name
RING = "Horizon"  # role: ring
SECTOR = "Sector"  # role: sector

# Data: replace this block with your own table, for example df = pd.read_csv("radar.csv")
np.random.seed(42)
df = pd.DataFrame(
    [
        ("LLM Agents", "Adopt", "AI & ML"),
        ("RAG Pipelines", "Adopt", "AI & ML"),
        ("Vision Models", "Trial", "AI & ML"),
        ("AI Code Review", "Trial", "AI & ML"),
        ("Neuro-symbolic AI", "Assess", "AI & ML"),
        ("Quantum ML", "Hold", "AI & ML"),
        ("mRNA Platforms", "Adopt", "Biotech"),
        ("Gene Editing", "Trial", "Biotech"),
        ("Synthetic Biology", "Trial", "Biotech"),
        ("Digital Twins (Bio)", "Assess", "Biotech"),
        ("Organ-on-Chip", "Assess", "Biotech"),
        ("Nanomedicine", "Hold", "Biotech"),
        ("Carbon Tracking", "Adopt", "Sustainability"),
        ("Green Cloud", "Trial", "Sustainability"),
        ("Circular Design", "Trial", "Sustainability"),
        ("Biodegradable PCBs", "Assess", "Sustainability"),
        ("Ocean Cleanup AI", "Assess", "Sustainability"),
        ("Fusion Energy", "Hold", "Sustainability"),
        ("Edge Computing", "Adopt", "Infrastructure"),
        ("WebAssembly", "Adopt", "Infrastructure"),
        ("Service Mesh", "Trial", "Infrastructure"),
        ("Satellite Internet", "Trial", "Infrastructure"),
        ("Confidential Compute", "Assess", "Infrastructure"),
        ("6G Research", "Hold", "Infrastructure"),
    ],
    columns=[NAME, RING, SECTOR],
)

# Plot: reads only df and the constants above
rings = list(df[RING].unique())  # nearest horizon first, in the data's order
sectors = list(df[SECTOR].unique())
n_rings = len(rings)
r_in, r_out = 0.5, n_rings + 0.5
sector_span = ARC_SPAN / len(sectors)
sector_colors = dict(zip(sectors, IMPRINT_PALETTE, strict=False))

# Marker positions: items of one cell spread evenly over the sector, at the ring's mid radius
ring_pos = df[RING].map({r: i for i, r in enumerate(rings)})
sector_pos = df[SECTOR].map({s: i for i, s in enumerate(sectors)})
cell_size = df.groupby([SECTOR, RING])[NAME].transform("size")
cell_rank = df.groupby([SECTOR, RING]).cumcount()
spread = sector_span * ITEM_SPREAD
lone_side = np.where(sector_pos % 2 == 0, 1.0, -1.0) * 0.22 * spread  # a lone item leaves the header's line
offset = np.where(cell_size > 1, (cell_rank / (cell_size - 1).clip(lower=1) - 0.5) * spread, lone_side)
df["angle"] = ARC_START + (sector_pos + 0.5) * sector_span + offset
df["radius"] = ring_pos + 1 + np.random.uniform(-0.15, 0.15, len(df))  # radial scatter inside a ring
df["x"] = df["radius"] * np.cos(df["angle"])
df["y"] = df["radius"] * np.sin(df["angle"])

# Structural geometry
arc_pts = np.linspace(ARC_START, ARC_START + ARC_SPAN, 120)

ring_bg_rows = []
for i, rname in enumerate(rings):
    lo, hi = i + 0.5, i + 1.5
    xs = np.concatenate([hi * np.cos(arc_pts), lo * np.cos(arc_pts[::-1])])
    ys = np.concatenate([hi * np.sin(arc_pts), lo * np.sin(arc_pts[::-1])])
    ring_bg_rows.append(pd.DataFrame({"x": xs, "y": ys, "ring": rname}))
ring_bg_df = pd.concat(ring_bg_rows, ignore_index=True)

bnd_rows = []
for k in range(n_rings + 1):
    r = k + 0.5
    bnd_rows.append(pd.DataFrame({"x": r * np.cos(arc_pts), "y": r * np.sin(arc_pts), "g": f"r{k}"}))
bnd_df = pd.concat(bnd_rows, ignore_index=True)

spoke_angles = ARC_START + np.arange(len(sectors) + 1) * sector_span
spoke_df = pd.DataFrame(
    {
        "x": r_in * np.cos(spoke_angles),
        "y": r_in * np.sin(spoke_angles),
        "xend": r_out * np.cos(spoke_angles),
        "yend": r_out * np.sin(spoke_angles),
    }
)

header_angles = ARC_START + (np.arange(len(sectors)) + 0.5) * sector_span
sector_label_df = pd.DataFrame(
    {"label": sectors, "x": (r_out + 1.3) * np.cos(header_angles), "y": (r_out + 1.3) * np.sin(header_angles)}
)

ring_label_df = pd.DataFrame({"label": rings, "x": 0.0, "y": np.arange(n_rings) + 1.0})

# Build plot
plot = ggplot()

# Ring fills: one neutral tint that deepens with each horizon, no outline
for i, rname in enumerate(rings):
    plot += geom_polygon(
        aes("x", "y"), data=ring_bg_df[ring_bg_df["ring"] == rname], fill=INK, alpha=RING_TINT * (i + 1), size=0
    )

# Ring boundaries and sector spokes
plot += geom_path(aes("x", "y", group="g"), data=bnd_df, color=INK_SOFT, size=0.3, alpha=0.6)
plot += geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=spoke_df, color=INK_SOFT, size=0.3, alpha=0.6)

# Sector headers along the outer edge, ring names boxed in the open gap
plot += geom_text(aes("x", "y", label="label"), data=sector_label_df, size=5.5, color=INK, fontface="bold")
plot += geom_label(
    aes("x", "y", label="label"),
    data=ring_label_df,
    size=4.5,
    color=INK_SOFT,
    fontface="bold",
    fill=ELEVATED_BG,
    alpha=0.9,
)

# Markers with tooltips for the interactive HTML
plot += geom_point(
    aes("x", "y", color=SECTOR),
    data=df,
    size=4,
    alpha=0.95,
    tooltips=layer_tooltips().line(f"@{{{NAME}}}").line(f"{RING}: @{{{RING}}}").line(f"{SECTOR}: @{{{SECTOR}}}"),
)

# The ring-name boxes join the repel layer as blank obstacles, so item names keep clear of them
obstacles = pd.DataFrame({NAME: "", SECTOR: sectors[0], "x": ring_label_df["x"], "y": ring_label_df["y"]})
repel_df = pd.concat([df[["x", "y", NAME, SECTOR]], obstacles], ignore_index=True)

# Item names repel each other and their markers, joined by short leader lines
plot += geom_text_repel(
    aes("x", "y", label=NAME, color=SECTOR),
    data=repel_df,
    size=4.2,
    point_padding=2.5,
    box_padding=0.8,
    max_iter=1500,
    min_segment_length=0,
    segment_color=INK_MUTED,
    seed=7,
)

xlim = r_out + 2.1
ylim = (-(r_out + 1.6), r_out + 0.2)
title = "radar-innovation-timeline · python · letsplot · anyplot.ai"

plot += (
    theme_void()
    + scale_color_manual(values=sector_colors)
    + scale_x_continuous(limits=(-xlim, xlim))
    + scale_y_continuous(limits=ylim)
    + coord_fixed()
    + labs(title=title, color=SECTOR)
    + theme(
        plot_title=element_text(size=16, color=INK, face="bold"),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="bottom",
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
)

# The one-panel grid paints the whole square canvas in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG (scale=4 -> 2400x2400 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
