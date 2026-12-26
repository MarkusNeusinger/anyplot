""" anyplot.ai
circos-basic: Circos Plot
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per segment, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP_DEGREES = 2  # empty space between neighbouring segments on the outer ring
WINDOW_MB = 10  # width of one gene-density window
BAR_FULL = 40  # genes per Mb that fill a bar to the outer edge of the track

# Columns: set these to your table's column names
SOURCE = "Source chromosome"  # role: source
TARGET = "Target chromosome"  # role: target
VALUE = "Shared sequence (Mb)"  # role: value
SOURCE_POS = "Start on source (Mb)"  # role: source_position
TARGET_POS = "Start on target (Mb)"  # role: target_position
SEGMENT_SIZE = "Length (Mb)"  # role: segment_size
WINDOW = "Window start (Mb)"  # role: track_position
TRACK = "Genes per Mb"  # role: track_data

# Data: replace this block with your own tables, for example df = pd.read_csv("connections.csv")
rng = np.random.default_rng(42)
lengths = {"chr1": 200, "chr2": 180, "chr3": 160, "chr4": 140, "chr5": 120, "chr6": 100, "chr7": 80, "chr8": 60}
segment_rows = pd.DataFrame({SOURCE: list(lengths), SEGMENT_SIZE: list(lengths.values())})

# Shared blocks: source, target, Mb of shared sequence, start of the block on each chromosome
blocks = [
    ("chr1", "chr2", 25, 150, 10),
    ("chr1", "chr3", 18, 100, 40),
    ("chr1", "chr4", 12, 55, 40),
    ("chr2", "chr3", 22, 140, 5),
    ("chr2", "chr5", 15, 90, 40),
    ("chr3", "chr4", 20, 120, 5),
    ("chr3", "chr6", 10, 80, 35),
    ("chr4", "chr5", 16, 100, 5),
    ("chr4", "chr7", 8, 70, 30),
    ("chr5", "chr6", 14, 80, 5),
    ("chr6", "chr7", 12, 65, 5),
    ("chr7", "chr8", 9, 55, 5),
    ("chr1", "chr8", 11, 10, 40),
    ("chr2", "chr8", 7, 60, 25),
]
edge_rows = pd.DataFrame(blocks, columns=[SOURCE, TARGET, VALUE, SOURCE_POS, TARGET_POS])

# Gene density per 10 Mb window: dense near the ends, sparse near the middle of each chromosome
window_rows = pd.DataFrame(
    [(name, start) for name, size in lengths.items() for start in range(0, size, WINDOW_MB)], columns=[SOURCE, WINDOW]
)
relative = (window_rows[WINDOW] + WINDOW_MB / 2) / window_rows[SOURCE].map(lengths) - 0.5
raw = 1 - 0.8 * np.exp(-((relative / 0.14) ** 2)) + rng.normal(0, 0.05, len(window_rows))
window_rows[TRACK] = (3 + 31 * (raw - raw.min()) / (raw.max() - raw.min())).round().astype(int)

# One table: connection rows carry no size or track, segment rows carry no target, window rows only a track value
df = pd.concat([edge_rows, segment_rows, window_rows], ignore_index=True)

# Plot: reads only df and the constants above
edges = df.dropna(subset=[SOURCE, TARGET, VALUE, SOURCE_POS, TARGET_POS])
windows = df.dropna(subset=[SOURCE, WINDOW, TRACK])
# Every segment named by a row or a connection; a segment without size gets the average
names = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]]).dropna()))
sizes = df.dropna(subset=[SEGMENT_SIZE]).drop_duplicates(SOURCE).set_index(SOURCE)[SEGMENT_SIZE].astype(float)
sizes = sizes.reindex(names)
sizes = sizes.fillna(sizes.mean()).fillna(1.0)
n_segments = len(names)
colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_segments)]
position = {name: i for i, name in enumerate(names)}

# One scale for arcs and ribbons: degrees per Mb; segments run clockwise from the top, separated by gaps
deg_per_mb = (360 - GAP_DEGREES * n_segments) / sizes.sum()
starts = 90 - np.concatenate([[0], np.cumsum(sizes.to_numpy() * deg_per_mb + GAP_DEGREES)[:-1]])
ends = starts - sizes.to_numpy() * deg_per_mb
mids = np.radians((starts + ends) / 2)

R_OUTER, R_INNER = 1.0, 0.85
R_TRACK_INNER, TRACK_HEIGHT = 0.70, 0.12
R_RIBBON = R_TRACK_INNER - 0.03

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.axis("off")
fig.subplots_adjust(left=0.0, right=1.0, top=0.95, bottom=0.07)

# Outer ring segments, named at their own arc
for i, name in enumerate(names):
    ax.add_patch(
        mpatches.Wedge(
            (0, 0),
            R_OUTER,
            ends[i],
            starts[i],
            width=R_OUTER - R_INNER,
            facecolor=colors[i],
            alpha=0.85,
            edgecolor=PAGE_BG,
            linewidth=1.0,
        )
    )
    ax.text(
        1.1 * np.cos(mids[i]),
        1.1 * np.sin(mids[i]),
        name,
        fontsize=10,
        fontweight="bold",
        ha="center",
        va="center",
        color=INK,
    )

# Inner track: one bar per window, growing from zero; a full bar is BAR_FULL genes per Mb
for name, start, value in zip(windows[SOURCE], windows[WINDOW], windows[TRACK], strict=True):
    i = position[name]
    height = TRACK_HEIGHT * value / BAR_FULL
    ax.add_patch(
        mpatches.Wedge(
            (0, 0),
            R_TRACK_INNER + height,
            starts[i] - (start + WINDOW_MB) * deg_per_mb,
            starts[i] - start * deg_per_mb,
            width=height,
            facecolor=colors[i],
            alpha=0.5,
            edgecolor=PAGE_BG,
            linewidth=0.3,
        )
    )

# Ribbons: each block sits at its own position on both chromosomes, as wide as its Mb on the arc scale
for source, target, value, source_pos, target_pos in zip(
    edges[SOURCE], edges[TARGET], edges[VALUE], edges[SOURCE_POS], edges[TARGET_POS], strict=True
):
    i, j = position[source], position[target]
    a_lo, a_hi = (
        np.radians(starts[i] - (source_pos + value) * deg_per_mb),
        np.radians(starts[i] - source_pos * deg_per_mb),
    )
    b_lo, b_hi = (
        np.radians(starts[j] - (target_pos + value) * deg_per_mb),
        np.radians(starts[j] - target_pos * deg_per_mb),
    )
    arc_a = R_RIBBON * np.column_stack([np.cos(np.linspace(a_lo, a_hi, 12)), np.sin(np.linspace(a_lo, a_hi, 12))])
    arc_b = R_RIBBON * np.column_stack([np.cos(np.linspace(b_lo, b_hi, 12)), np.sin(np.linspace(b_lo, b_hi, 12))])

    # Untwisted: the high end of one block meets the low end of the other; control points near the centre bend the edges
    ctrl_1 = 0.3 * (arc_a[-1] + arc_b[0]) / 2
    ctrl_2 = 0.3 * (arc_b[-1] + arc_a[0]) / 2
    verts = np.vstack([arc_a, ctrl_1, arc_b[0], arc_b[1:], ctrl_2, arc_a[0], arc_a[0]])
    codes = (
        [Path.MOVETO]
        + [Path.LINETO] * 11
        + [Path.CURVE3] * 2
        + [Path.LINETO] * 11
        + [Path.CURVE3] * 2
        + [Path.CLOSEPOLY]
    )
    ax.add_patch(mpatches.PathPatch(Path(verts, codes), facecolor=colors[i], alpha=0.4, edgecolor="none"))

ax.set_xlim(-1.16, 1.16)
ax.set_ylim(-1.16, 1.16)

# Style
fig.suptitle("circos-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.975)
fig.text(
    0.5,
    0.05,
    "Arc length: chromosome length; ribbon width: shared sequence, both in Mb on one scale",
    ha="center",
    va="center",
    fontsize=8.5,
    color=INK_SOFT,
)
fig.text(
    0.5,
    0.022,
    f"Inner bars: genes per Mb, full bar = {BAR_FULL}",
    ha="center",
    va="center",
    fontsize=8.5,
    color=INK_SOFT,
)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
