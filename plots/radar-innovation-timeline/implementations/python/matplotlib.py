""" anyplot.ai
radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-05
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (Imprint palette — prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, canonical order, first series always position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MARKERS = ["o", "s", "D", "^", "v", "P", "X", "h"]  # one marker shape per sector, in sector order
ARC_DEGREES = 270  # three-quarter circle, the open quarter at the top holds the ring names

# Columns: set these to your table's column names
NAME = "Innovation"  # role: name
RING = "Time horizon"  # role: ring
SECTOR = "Sector"  # role: sector

# Data: replace this block with your own table, for example df = pd.read_csv("radar.csv")
# Rows are listed from the innermost ring outward; the ring and sector order follow the rows.
df = pd.DataFrame(
    [
        ("LLM Agents", "Adopt", "AI & ML"),
        ("Kubernetes", "Adopt", "Cloud & Infra"),
        ("Apache Iceberg", "Adopt", "Data Engineering"),
        ("Zero Trust Arch", "Adopt", "Security"),
        ("RAG Pipelines", "Trial", "AI & ML"),
        ("AI Code Assistants", "Trial", "AI & ML"),
        ("FinOps Tooling", "Trial", "Cloud & Infra"),
        ("Real-time Lakehouse", "Trial", "Data Engineering"),
        ("Data Contracts", "Trial", "Data Engineering"),
        ("SBOM Tooling", "Trial", "Security"),
        ("Vision Transformers", "Assess", "AI & ML"),
        ("Federated Learning", "Assess", "AI & ML"),
        ("Edge Computing", "Assess", "Cloud & Infra"),
        ("Platform Engineering", "Assess", "Cloud & Infra"),
        ("Streaming SQL", "Assess", "Data Engineering"),
        ("AI Threat Detection", "Assess", "Security"),
        ("Post-Quantum Crypto", "Assess", "Security"),
        ("Neuromorphic Chips", "Hold", "AI & ML"),
        ("Quantum Cloud APIs", "Hold", "Cloud & Infra"),
        ("Serverless Containers", "Hold", "Cloud & Infra"),
        ("Data Mesh", "Hold", "Data Engineering"),
        ("Confidential Computing", "Hold", "Security"),
        ("Homomorphic Encryption", "Hold", "Security"),
    ],
    columns=[NAME, RING, SECTOR],
)

# Plot: reads only df and the constants above
rings = list(dict.fromkeys(df[RING]))
sectors = list(dict.fromkeys(df[SECTOR]))
sector_color = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(sectors)}
sector_marker = {name: MARKERS[i % len(MARKERS)] for i, name in enumerate(sectors)}

# Geometry: angles run clockwise from the top, the open part of the arc is centred on the top
arc_start = np.deg2rad((360 - ARC_DEGREES) / 2)
sector_width = np.deg2rad(ARC_DEGREES) / len(sectors)
ring_edges = np.linspace(2.6, 10.0, len(rings) + 1)
band = ring_edges[1] - ring_edges[0]
outer = ring_edges[-1]

# Place every item inside the cell of its own ring and sector, spread by its rank within the cell
df["ring_i"] = df[RING].map({name: i for i, name in enumerate(rings)})
df["sector_i"] = df[SECTOR].map({name: i for i, name in enumerate(sectors)})
df["rank"] = df.groupby([RING, SECTOR], sort=False).cumcount()
df["count"] = df.groupby([RING, SECTOR], sort=False)[NAME].transform("size")
df["theta"] = (
    arc_start
    + (df["sector_i"] + 0.5 + (df["ring_i"] % 2 - 0.5) * 0.4 + (df["rank"] - (df["count"] - 1) / 2) * 0.3)
    * sector_width
)
df["r"] = ring_edges[df["ring_i"]] + band * (0.5 + (df["rank"] - (df["count"] - 1) / 2) * 0.5)

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.03, -0.06, 0.94, 0.94], polar=True, facecolor=PAGE_BG)
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_ylim(0, outer + 2.9)

# Ring bands (subtle fill) and boundary arcs
ring_fills = (
    ["#E0F5EE", "#F2E5FF", "#E4EAF4", "#F4EAD8"] if THEME == "light" else ["#1E2E25", "#261A2E", "#1A2030", "#2E2018"]
)
arc = np.linspace(arc_start, arc_start + np.deg2rad(ARC_DEGREES), 300)
for i in range(len(rings)):
    ax.fill_between(arc, ring_edges[i], ring_edges[i + 1], color=ring_fills[i % len(ring_fills)], linewidth=0)
for edge in ring_edges:
    ax.plot(arc, np.full_like(arc, edge), color=INK_MUTED, linewidth=0.8, alpha=0.7)

# Sector dividers
for k in range(len(sectors) + 1):
    angle = arc_start + k * sector_width
    ax.plot([angle, angle], [ring_edges[0], outer], color=INK_MUTED, linewidth=0.8, alpha=0.7)

# Ring names in the open quarter at the top
for i, name in enumerate(rings):
    ax.text(
        0,
        (ring_edges[i] + ring_edges[i + 1]) / 2,
        name,
        ha="center",
        va="center",
        fontsize=9,
        fontweight="bold",
        fontstyle="italic",
        color=INK_SOFT,
        zorder=10,
    )

# Sector headers along the outer edge, anchored away from the circle on the sides
for i, name in enumerate(sectors):
    angle = arc_start + (i + 0.5) * sector_width
    side = np.sin(angle)
    ax.text(
        angle,
        outer + 0.55,
        textwrap.fill(str(name), 12),
        ha="left" if side > 0.5 else "right" if side < -0.5 else "center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color=INK,
        linespacing=1.1,
        clip_on=False,
        zorder=10,
    )

# Markers (area shrinks from the near-term ring outward); their pixel positions are obstacles for the labels
for row in df.itertuples(index=False):
    ax.scatter(
        row.theta,
        row.r,
        s=max(120 - 22 * row.ring_i, 20),
        color=sector_color[sectors[row.sector_i]],
        marker=sector_marker[sectors[row.sector_i]],
        edgecolors=PAGE_BG,
        linewidth=0.8,
        zorder=5,
    )
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
marker_px = ax.transData.transform(np.column_stack([df["theta"], df["r"]]))
taken = [t.get_window_extent(renderer) for t in ax.texts]

# Item names: take the first candidate position that touches no other label, header, ring name or marker
label_box = {"boxstyle": "round,pad=0.12", "facecolor": ELEVATED_BG, "alpha": 0.92, "edgecolor": "none"}
for i, row in enumerate(df.itertuples(index=False)):
    outward_right = bool(np.sin(row.theta) > 0)
    candidates = [(8, 0, "left"), (-8, 0, "right"), (0, 9, "center"), (0, -9, "center")]
    if not outward_right:
        candidates[:2] = candidates[1::-1]
    best = None
    for dx, dy, ha in candidates:
        va = "center" if dy == 0 else "bottom" if dy > 0 else "top"
        note = ax.annotate(
            row[0],
            (row.theta, row.r),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=7,
            color=INK,
            bbox=label_box,
            zorder=6,
        )
        box = note.get_window_extent(renderer)
        hits = sum(box.overlaps(t) for t in taken)
        hits += sum(
            box.x0 - 24 < px < box.x1 + 24 and box.y0 - 24 < py < box.y1 + 24
            for j, (px, py) in enumerate(marker_px)
            if j != i
        )
        hits += 5 * (box.x0 < 40 or box.x1 > fig.bbox.x1 - 40)
        if best is None or hits < best[0]:
            if best is not None:
                best[1].remove()
            best = (hits, note, box)
        else:
            note.remove()
        if hits == 0:
            break
    taken.append(best[2])

# Style
ax.set_xticks([])
ax.set_yticks([])
ax.grid(False)
ax.spines["polar"].set_visible(False)

title = "radar-innovation-timeline · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * (67 / len(title) if len(title) > 67 else 1.0)))
fig.text(0.5, 0.965, title, ha="center", va="center", fontsize=title_fontsize, fontweight="medium", color=INK)

# Legend in the free top-left corner, one entry per sector
handles = [
    plt.Line2D(
        [],
        [],
        linestyle="",
        marker=sector_marker[s],
        markersize=7,
        markerfacecolor=sector_color[s],
        markeredgecolor=PAGE_BG,
        label=s,
    )
    for s in sectors
]
leg = fig.legend(
    handles=handles,
    title=SECTOR,
    loc="upper left",
    bbox_to_anchor=(0.02, 0.94),
    fontsize=8,
    title_fontsize=9,
    borderpad=0.8,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
