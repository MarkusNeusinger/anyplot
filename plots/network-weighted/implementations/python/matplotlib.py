"""anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINE_RANGE = (1.2, 9.0)  # edge width in points for the lightest and the heaviest link
NODE_RANGE = (130, 800)  # node area in points squared for the lowest and the highest weighted degree

# Columns: set these to your table's column names
SOURCE = "Institute A"  # role: source
TARGET = "Institute B"  # role: target
PAPERS = "Co-authored papers"  # role: weight
SOURCE_FOCUS = "Focus A"  # role: source_group
TARGET_FOCUS = "Focus B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("links.csv")
focus_of = {
    "Corvane": "Particle physics",
    "Dessau": "Particle physics",
    "Fenwick": "Particle physics",
    "Kestrel": "Particle physics",
    "Elmora": "Life sciences",
    "Brightwell": "Life sciences",
    "Pellier": "Life sciences",
    "Santel": "Life sciences",
    "Pikara": "Climate science",
    "Norvik": "Climate science",
    "Aldwyn": "Climate science",
    "Mirel AI": "Computing",
    "Cyrus Lab": "Computing",
    "Ethos AI": "Computing",
}
links = [
    ("Corvane", "Dessau", 410),
    ("Corvane", "Fenwick", 380),
    ("Corvane", "Kestrel", 190),
    ("Dessau", "Fenwick", 120),
    ("Dessau", "Kestrel", 85),
    ("Fenwick", "Kestrel", 60),
    ("Elmora", "Brightwell", 300),
    ("Brightwell", "Pellier", 95),
    ("Elmora", "Santel", 340),
    ("Elmora", "Pellier", 210),
    ("Brightwell", "Santel", 180),
    ("Santel", "Pellier", 110),
    ("Pikara", "Norvik", 230),
    ("Pikara", "Aldwyn", 270),
    ("Norvik", "Aldwyn", 90),
    ("Mirel AI", "Cyrus Lab", 240),
    ("Mirel AI", "Ethos AI", 150),
    ("Cyrus Lab", "Ethos AI", 100),
    ("Corvane", "Ethos AI", 70),
    ("Fenwick", "Cyrus Lab", 45),
    ("Brightwell", "Cyrus Lab", 130),
    ("Elmora", "Ethos AI", 55),
    ("Pellier", "Mirel AI", 25),
    ("Aldwyn", "Elmora", 35),
    ("Norvik", "Cyrus Lab", 40),
    ("Pikara", "Ethos AI", 65),
    ("Dessau", "Ethos AI", 50),
    ("Kestrel", "Mirel AI", 20),
]
df = pd.DataFrame(links, columns=[SOURCE, TARGET, PAPERS])
df[SOURCE_FOCUS] = df[SOURCE].map(focus_of)
df[TARGET_FOCUS] = df[TARGET].map(focus_of)

# Plot: reads only df and the constants above
# Nodes: every institute once, in order of first appearance, with its focus
ends = pd.DataFrame(
    {"name": df[[SOURCE, TARGET]].to_numpy().ravel(), "focus": df[[SOURCE_FOCUS, TARGET_FOCUS]].to_numpy().ravel()}
).drop_duplicates("name")
names = list(ends["name"])
index = {name: i for i, name in enumerate(names)}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
papers = df[PAPERS].to_numpy(dtype=float)
papers_range = [papers.min(), papers.max()]
widths = np.interp(papers, papers_range, LINE_RANGE)

# Weighted degree: total papers on all links of an institute
degree = np.bincount(src, weights=papers, minlength=len(names)) + np.bincount(tgt, weights=papers, minlength=len(names))
sizes = NODE_RANGE[0] + degree / degree.max() * (NODE_RANGE[1] - NODE_RANGE[0])

# Force-directed layout (Fruchterman-Reingold): heavier links pull harder
rng = np.random.default_rng(5)
pos = rng.random((len(names), 2))
k = 1 / np.sqrt(len(names))
step = 0.1
for _ in range(400):
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.maximum(np.linalg.norm(delta, axis=2), 1e-3)
    move = (delta / dist[..., None] * (k**3 / dist**2)[..., None]).sum(axis=1)
    for a, b, w in zip(src, tgt, papers / papers.max(), strict=True):
        d = pos[a] - pos[b]
        length = max(np.linalg.norm(d), 1e-3)
        pull = d / length * length * length / k * (0.2 + 0.5 * w)
        move[a] -= pull
        move[b] += pull
    norm = np.maximum(np.linalg.norm(move, axis=1), 1e-3)
    pos += move / norm[:, None] * np.minimum(norm, step)[:, None]
    step *= 0.98
unit = (pos - pos.min(axis=0)) / (pos.max(axis=0) - pos.min(axis=0))
pos = np.array([0.27, 0.10]) + unit * np.array([0.69, 0.76])  # left column stays free for the legends

groups = list(dict.fromkeys(ends["focus"]))
colors = [IMPRINT_PALETTE[groups.index(g) % len(IMPRINT_PALETTE)] for g in ends["focus"]]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Edges first, nodes and labels on top
for a, b, w in zip(src, tgt, widths, strict=True):
    ax.plot(
        [pos[a, 0], pos[b, 0]],
        [pos[a, 1], pos[b, 1]],
        color=INK_SOFT,
        linewidth=w,
        alpha=0.55,
        solid_capstyle="round",
        zorder=1,
    )
ax.scatter(pos[:, 0], pos[:, 1], s=sizes, c=colors, edgecolors=PAGE_BG, linewidths=1.2, zorder=2)
for i, name in enumerate(names):
    ax.annotate(
        name,
        pos[i],
        xytext=(0, np.sqrt(sizes[i]) / 2 + 3),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=7,
        fontweight="bold",
        color=INK,
        path_effects=[pe.withStroke(linewidth=2.2, foreground=PAGE_BG)],
        zorder=3,
    )

# Legend 1: node color = research focus
focus_handles = [
    Line2D(
        [],
        [],
        marker="o",
        linestyle="",
        markersize=8,
        markerfacecolor=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        markeredgecolor=PAGE_BG,
        label=g,
    )
    for i, g in enumerate(groups)
]
focus_legend = ax.legend(
    handles=focus_handles,
    title="Research focus",
    loc="upper left",
    fontsize=7,
    title_fontsize=8,
    framealpha=0.95,
    borderpad=0.8,
)
ax.add_artist(focus_legend)

# Legend 2: edge thickness = co-authored papers, sample widths labeled with their counts
samples = np.unique(np.round(np.linspace(papers.min(), papers.max(), len(LINE_RANGE) + 1), -1)).astype(int)
weight_handles = [
    Line2D(
        [],
        [],
        color=INK_SOFT,
        alpha=0.55,
        linewidth=np.interp(s, papers_range, LINE_RANGE),
        solid_capstyle="round",
        label=f"{s} papers",
    )
    for s in samples
]
weight_legend = ax.legend(
    handles=weight_handles,
    title="Edge thickness",
    loc="lower left",
    fontsize=7,
    title_fontsize=8,
    framealpha=0.95,
    borderpad=0.8,
    labelspacing=0.9,
    handlelength=3,
)
for leg in (focus_legend, weight_legend):
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)
    plt.setp(leg.get_title(), color=INK_SOFT)

# Node size caption
ax.annotate(
    "Node size: total co-authored papers",
    xy=(0.99, 0.02),
    xycoords="axes fraction",
    ha="right",
    va="bottom",
    fontsize=7,
    color=INK_SOFT,
    style="italic",
)

# Style
ax.set_title(
    "Research collaboration · network-weighted · python · matplotlib · anyplot.ai",
    fontsize=10,
    fontweight="medium",
    color=INK,
)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
