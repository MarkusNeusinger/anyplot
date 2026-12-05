"""anyplot.ai
radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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
    geom_label_repel,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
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

# Theme tokens — Imprint palette + theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — 8 hues, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
NAME = "name"  # role: name
RING = "ring"  # role: ring
SECTOR = "sector"  # role: sector

# Data: replace this block with your own table, for example df = pd.read_csv("innovations.csv")
# Rows list the rings from the innermost (nearest horizon) outward.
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
rings = list(df[RING].unique())
sectors = list(df[SECTOR].unique())
sector_colors = dict(zip(sectors, IMPRINT_PALETTE, strict=False))

# Ring k spans radius R_IN + k .. R_IN + k + 1; the 270-degree arc leaves the top open for ring names
R_IN = 1.5
R_OUT = R_IN + len(rings)
ARC_START = math.pi * 5 / 6
ARC_SPAN = math.pi * 4 / 3
SECTOR_SPAN = ARC_SPAN / len(sectors)
arc_pts = np.linspace(ARC_START, ARC_START + ARC_SPAN, 120)

# Ring-by-ring angular spread inside each sector, ring name -> radial midpoint
ring_idx = {r: i for i, r in enumerate(rings)}
rng = np.random.default_rng(42)
df["sector_i"] = df[SECTOR].map({s: i for i, s in enumerate(sectors)})
df["ring_i"] = df[RING].map(ring_idx)
df["angle"] = 0.0
for _, group in df.groupby([SECTOR, RING], sort=False):
    n = len(group)
    # a lone item steps off the sector's middle so it clears the sector header
    side = 1 if group["sector_i"].iloc[0] < len(sectors) / 2 else -1
    center = ARC_START + (group["sector_i"].iloc[0] + 0.5) * SECTOR_SPAN
    offsets = np.linspace(-0.26, 0.26, n) * SECTOR_SPAN if n > 1 else np.full(1, side * 0.2 * SECTOR_SPAN)
    df.loc[group.index, "angle"] = center + offsets
df["radius"] = R_IN + df["ring_i"] + 0.5 + rng.uniform(-0.15, 0.15, len(df))
df["x"] = df["radius"] * np.cos(df["angle"])
df["y"] = df["radius"] * np.sin(df["angle"])

# Ring background polygons (annular sectors), ordered neutral tints: darker toward the far horizon
ring_alpha = np.linspace(0.03, 0.15, len(rings)) if THEME == "light" else np.linspace(0.04, 0.16, len(rings))
ring_bg_rows = []
for k, rname in enumerate(rings):
    r_in, r_out = R_IN + k, R_IN + k + 1
    xs = np.concatenate([r_out * np.cos(arc_pts), r_in * np.cos(arc_pts[::-1])])
    ys = np.concatenate([r_out * np.sin(arc_pts), r_in * np.sin(arc_pts[::-1])])
    ring_bg_rows += [{"x": px, "y": py, RING: rname, "a": k} for px, py in zip(xs, ys, strict=True)]
ring_bg_df = pd.DataFrame(ring_bg_rows)

# Ring boundary arcs
bnd_df = pd.DataFrame(
    [
        {"x": r * math.cos(a), "y": r * math.sin(a), "g": f"r{k}", "o": idx}
        for k, r in enumerate(R_IN + np.arange(len(rings) + 1))
        for idx, a in enumerate(arc_pts)
    ]
)

# Sector divider spokes
spoke_angles = ARC_START + np.arange(len(sectors) + 1) * SECTOR_SPAN
spoke_df = pd.DataFrame(
    {
        "x": R_IN * np.cos(spoke_angles),
        "y": R_IN * np.sin(spoke_angles),
        "xend": R_OUT * np.cos(spoke_angles),
        "yend": R_OUT * np.sin(spoke_angles),
    }
)

# Sector header labels along the outer edge
header_r = R_OUT + 2.0
header_angles = ARC_START + (np.arange(len(sectors)) + 0.5) * SECTOR_SPAN
sector_label_df = pd.DataFrame(
    {"label": sectors, "x": header_r * np.cos(header_angles), "y": header_r * np.sin(header_angles)}
)

# Ring name labels in the arc gap (top center)
ring_label_df = pd.DataFrame({"label": rings, "x": 0.0, "y": R_IN + np.arange(len(rings)) + 0.5})

reach_x = header_r + 1.0
plot = ggplot()

# Ring background fills
for k, rname in enumerate(rings):
    plot += geom_polygon(
        aes("x", "y"), data=ring_bg_df[ring_bg_df[RING] == rname], fill=INK, alpha=ring_alpha[k], size=0
    )

# Ring boundaries and sector spokes
plot += geom_path(aes("x", "y", group="g"), data=bnd_df, color=INK_SOFT, size=0.3, alpha=0.5)
plot += geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=spoke_df, color=INK_SOFT, size=0.3, alpha=0.5)

# Sector headers and boxed ring names
plot += geom_text(aes("x", "y", label="label"), data=sector_label_df, size=5, color=INK, fontface="bold")
plot += geom_label(
    aes("x", "y", label="label"),
    data=ring_label_df,
    size=4,
    color=INK_SOFT,
    fontface="bold",
    fill=ELEVATED_BG,
    alpha=0.9,
)

# Markers with interactive tooltips
plot += geom_point(
    aes("x", "y", color=SECTOR),
    data=df,
    size=4,
    alpha=0.9,
    tooltips=layer_tooltips().line(f"@{NAME}").line(f"{RING}: @{RING}").line(f"{SECTOR}: @{SECTOR}"),
)

# Item names, repelled from each other and from the markers
plot += geom_label_repel(
    aes("x", "y", label=NAME),
    data=df,
    size=4.5,
    color=INK,
    fill=PAGE_BG,
    alpha=0.85,
    label_size=0,
    label_padding=0.15,
    point_size=4,
    box_padding=0.25,
    point_padding=0.5,
    max_iter=800,
    segment_color=INK_MUTED,
    segment_alpha=0.5,
    seed=7,
    show_legend=False,
)

title = "radar-innovation-timeline · python · letsplot · anyplot.ai"

plot += (
    theme_void()
    + scale_color_manual(values=sector_colors)
    + scale_x_continuous(limits=(-reach_x, reach_x))
    + scale_y_continuous(limits=(-header_r - 0.5, R_OUT + 0.3))
    + coord_fixed()
    + labs(title=title, color="Sector")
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

# One-panel grid paints the whole canvas with the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG (scale=4 → 2400×2400 px) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
