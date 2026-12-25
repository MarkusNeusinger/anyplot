"""anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from scipy.interpolate import BSpline


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
BUNDLING = 0.85  # 0 draws straight lines, 1 follows the hierarchy fully
GROUP_GAP = 2.0  # empty leaf slots between neighbouring groups on the circle
GROUP_RADIUS = 0.42  # radius of a group's control point on the path leaf, group, center, group, leaf
SPLINE_POINTS = 60  # samples along each link curve

# Columns: set these to your table's column names
SOURCE = "Source component"  # role: source
SOURCE_GROUP = "Source trade"  # role: source_group
TARGET = "Target component"  # role: target
TARGET_GROUP = "Target trade"  # role: target_group
WEIGHT = "Coordination issues"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("clash_report.csv")
np.random.seed(42)
trades = {
    "Structure": ["Pile caps", "Ground slab", "Core walls", "Columns", "Floor slabs", "Transfer beam", "Stair cores"],
    "Envelope": ["Curtain wall", "Brick facade", "Roof membrane", "Windows", "Balconies", "Parapets"],
    "Plumbing": ["Risers", "Drainage stacks", "Water tanks", "Sprinklers", "Fixtures", "Pump room", "Rainwater"],
    "Electrical": ["Switchgear", "Cable trays", "Lighting", "Busbar risers", "Fire alarm", "Solar PV", "EV chargers"],
    "HVAC": ["Air handlers", "Ductwork", "Heat pumps", "Fan coils", "Smoke vents", "Chillers", "MVHR units"],
    "Interiors": ["Partitions", "Ceilings", "Raised floors", "Kitchens", "Bathrooms", "Lift cars", "Fire doors"],
    "Site works": ["Utilities", "Retaining wall", "Car park", "Landscaping", "Access road", "Substation"],
}
names = list(trades)
affinity = np.array(
    [
        [3, 4, 2, 1, 2, 2, 3],
        [4, 2, 1, 1, 1, 1, 1],
        [2, 1, 3, 1, 1, 3, 2],
        [1, 1, 1, 3, 3, 2, 3],
        [2, 1, 1, 3, 2, 3, 0],
        [2, 1, 3, 2, 3, 2, 0],
        [3, 1, 2, 3, 0, 0, 2],
    ],
    dtype=float,
)
pairs = [(a, b) for a in range(len(names)) for b in range(len(names)) if affinity[a, b] > 0]
pair_prob = np.array([affinity[a, b] for a, b in pairs])
picks = np.random.choice(len(pairs), size=190, p=pair_prob / pair_prob.sum())
rows = set()
for k in picks:
    a, b = pairs[k]
    src, tgt = np.random.choice(trades[names[a]]), np.random.choice(trades[names[b]])
    if src != tgt:
        rows.add((src, names[a], tgt, names[b]))
# Components that meet in the building: the most coordination issues pile up here
shared_place = {
    ("Solar PV", "Roof membrane"): 9,
    ("Ductwork", "Floor slabs"): 9,
    ("Fan coils", "Ceilings"): 6,
    ("Risers", "Core walls"): 6,
    ("Lighting", "Ceilings"): 6,
    ("Utilities", "Pile caps"): 4,
}
component_trade = {c: t for t, parts in trades.items() for c in parts}
for src, tgt in shared_place:
    rows.add((src, component_trade[src], tgt, component_trade[tgt]))
rows = {r for r in rows if (r[2], r[0]) not in shared_place}  # one link per shared-place pair
df = pd.DataFrame(sorted(rows), columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP])
df[WEIGHT] = np.random.choice([1, 2, 3], size=len(df), p=[0.55, 0.3, 0.15])
shared_weight = [shared_place.get(pair) for pair in zip(df[SOURCE], df[TARGET], strict=True)]
df[WEIGHT] = np.where(pd.notna(shared_weight), shared_weight, df[WEIGHT]).astype(int)

# Plot: reads only df and the constants above
leaves = (
    pd.concat(
        [
            df[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
            df[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
        ]
    )
    .dropna()
    .drop_duplicates("leaf")
)
groups = list(dict.fromkeys(leaves["group"]))
group_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}
leaf_group = dict(zip(leaves["leaf"], leaves["group"], strict=True))
leaves["order"] = leaves["group"].map({g: i for i, g in enumerate(groups)})
leaves = leaves.sort_values("order", kind="stable").reset_index(drop=True)

# Angle of each leaf: one slot per leaf, GROUP_GAP empty slots before each group
slot = np.arange(len(leaves)) + GROUP_GAP * leaves["order"].to_numpy()
leaves["angle"] = 2 * np.pi * slot / (len(leaves) + GROUP_GAP * len(groups))
leaf_angle = dict(zip(leaves["leaf"], leaves["angle"], strict=True))
group_angle = {
    g: np.arctan2(np.sin(a).mean(), np.cos(a).mean()) for g, a in leaves.groupby("group", sort=False)["angle"]
}

# Each link: control points along the hierarchy, straightened by BUNDLING, then a smooth B-spline
u = np.linspace(0, 1, SPLINE_POINTS)
curves = []
links = df[df[SOURCE].isin(leaf_group) & df[TARGET].isin(leaf_group)]
for i, (src, tgt, weight) in enumerate(links[[SOURCE, TARGET, WEIGHT]].itertuples(index=False)):
    src_group, tgt_group = leaf_group[src], leaf_group[tgt]  # each leaf belongs to exactly one group
    a_src, a_tgt = leaf_angle[src], leaf_angle[tgt]
    g_src, g_tgt = group_angle[src_group], group_angle[tgt_group]
    path = [(np.cos(a_src), np.sin(a_src)), (GROUP_RADIUS * np.cos(g_src), GROUP_RADIUS * np.sin(g_src))]
    if src_group != tgt_group:
        path += [(0.0, 0.0), (GROUP_RADIUS * np.cos(g_tgt), GROUP_RADIUS * np.sin(g_tgt))]
    path.append((np.cos(a_tgt), np.sin(a_tgt)))
    ctrl = np.array(path)
    ctrl = BUNDLING * ctrl + (1 - BUNDLING) * np.linspace(ctrl[0], ctrl[-1], len(ctrl))
    degree = min(3, len(ctrl) - 1)
    knots = np.concatenate([np.zeros(degree), np.linspace(0, 1, len(ctrl) - degree + 1), np.ones(degree)])
    xy = BSpline(knots, ctrl, degree)(u)
    curves.append(pd.DataFrame({"x": xy[:, 0], "y": xy[:, 1], "link": i, SOURCE_GROUP: src_group, WEIGHT: weight}))
curves = pd.concat(curves, ignore_index=True)

title = "Design Coordination Issues · edge-bundling-hierarchical · python · seaborn · anyplot.ai"
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.95)

# Links: one translucent B-spline per row, colored by source trade, wider for more issues
sns.lineplot(
    data=curves,
    x="x",
    y="y",
    units="link",
    estimator=None,
    sort=False,
    hue=SOURCE_GROUP,
    hue_order=groups,
    palette=group_color,
    size=WEIGHT,
    sizes=(0.35, 2.0),
    alpha=0.4,
    legend=False,
    ax=ax,
)

# Leaves: dots on the circle, a colored arc per trade, names along the radius
sns.scatterplot(
    x=np.cos(leaves["angle"]),
    y=np.sin(leaves["angle"]),
    hue=leaves["group"],
    hue_order=groups,
    palette=group_color,
    s=12,
    edgecolor=PAGE_BG,
    linewidth=0.3,
    legend=False,
    zorder=3,
    ax=ax,
)
half_slot = np.pi / (len(leaves) + GROUP_GAP * len(groups))
for g, a in leaves.groupby("group", sort=False)["angle"]:
    arc = np.linspace(a.min() - half_slot, a.max() + half_slot, 40)
    ax.plot(1.035 * np.cos(arc), 1.035 * np.sin(arc), color=group_color[g], linewidth=3, solid_capstyle="butt")
for leaf, angle in zip(leaves["leaf"], leaves["angle"], strict=True):
    degrees = np.degrees(angle)
    left_side = 90 < degrees % 360 < 270
    ax.text(
        1.075 * np.cos(angle),
        1.075 * np.sin(angle),
        leaf,
        rotation=degrees + 180 if left_side else degrees,
        rotation_mode="anchor",
        ha="right" if left_side else "left",
        va="center",
        fontsize=7.5,
        color=INK,
    )

# Legends: trades by color in one corner, issue counts by width in the opposite one
trade_handles = [Line2D([], [], color=group_color[g], linewidth=3, label=g) for g in groups]
trade_legend = ax.legend(
    handles=trade_handles,
    title=SOURCE_GROUP,
    loc="upper left",
    fontsize=8,
    title_fontsize=8.5,
    frameon=False,
    borderaxespad=0.1,
)
ax.add_artist(trade_legend)
weight_levels = np.unique(np.round(np.linspace(np.nanmin(df[WEIGHT]), np.nanmax(df[WEIGHT]), 4)))
size_norm = plt.Normalize(np.nanmin(df[WEIGHT]), np.nanmax(df[WEIGHT]))
weight_handles = [
    Line2D([], [], color=INK_SOFT, linewidth=0.35 + 1.65 * size_norm(w), label=f"{w:g}") for w in weight_levels
]
ax.legend(
    handles=weight_handles,
    title=WEIGHT,
    loc="lower right",
    ncols=len(weight_handles),
    handlelength=1.6,
    columnspacing=1.0,
    fontsize=8,
    title_fontsize=8.5,
    frameon=False,
    borderaxespad=0.1,
)

ax.set_title(title, fontsize=max(8, round(12 * min(1.0, 67 / len(title)))), fontweight="medium", color=INK)
ax.set_xlim(-1.68, 1.68)
ax.set_ylim(-1.68, 1.68)
ax.set_aspect("equal")
ax.set_axis_off()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
