""" anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_size_continuous,
    scale_x_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
EDGE_GRAY = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Musician A"  # role: source
TARGET = "Musician B"  # role: target
WEIGHT = "Joint concerts per year"  # role: weight
SOURCE_GROUP = "Instrument A"  # role: source_group
TARGET_GROUP = "Instrument B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
df = pd.DataFrame(
    [
        ("Alma", "Bruno", 28),
        ("Alma", "Clara", 24),
        ("Alma", "Dario", 9),
        ("Bruno", "Clara", 16),
        ("Bruno", "Elin", 12),
        ("Bruno", "Felix", 5),
        ("Clara", "Greta", 22),
        ("Clara", "Hugo", 7),
        ("Dario", "Elin", 18),
        ("Dario", "Ines", 6),
        ("Elin", "Felix", 14),
        ("Elin", "Jonas", 4),
        ("Felix", "Greta", 10),
        ("Felix", "Kira", 3),
        ("Greta", "Hugo", 26),
        ("Greta", "Leo", 8),
        ("Hugo", "Ines", 13),
        ("Hugo", "Mira", 5),
        ("Ines", "Jonas", 15),
        ("Ines", "Nils", 2),
        ("Jonas", "Kira", 11),
        ("Kira", "Leo", 20),
        ("Leo", "Mira", 6),
        ("Mira", "Nils", 17),
        ("Nils", "Alma", 3),
        ("Jonas", "Nils", 4),
    ],
    columns=[SOURCE, TARGET, WEIGHT],
)
instrument_of = {
    "Alma": "Strings",
    "Dario": "Strings",
    "Hugo": "Strings",
    "Mira": "Strings",
    "Bruno": "Winds",
    "Elin": "Winds",
    "Jonas": "Winds",
    "Leo": "Winds",
    "Clara": "Keys",
    "Greta": "Keys",
    "Nils": "Keys",
    "Felix": "Percussion",
    "Ines": "Percussion",
    "Kira": "Percussion",
}
df[SOURCE_GROUP] = df[SOURCE].map(instrument_of)
df[TARGET_GROUP] = df[TARGET].map(instrument_of)

# Plot: reads only df and the constants above
INSTRUMENT = "Instrument"
# Nodes in order of first appearance, placed by a weighted Fruchterman-Reingold spring layout
names = list(pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel()))
index = {n: i for i, n in enumerate(names)}
src = df[SOURCE].map(index).to_numpy()
dst = df[TARGET].map(index).to_numpy()
strength = df[WEIGHT].to_numpy() / df[WEIGHT].max()
rng = np.random.default_rng(11)
xy = rng.normal(size=(len(names), 2))
k = 1.0
for step in range(300):
    delta = xy[:, None, :] - xy[None, :, :]
    dist = np.linalg.norm(delta, axis=2) + np.eye(len(names))
    force = (k**2 / dist**2)[:, :, None] * delta  # repulsion between all pairs
    disp = force.sum(axis=1)
    pull = xy[src] - xy[dst]
    pull_len = np.linalg.norm(pull, axis=1, keepdims=True)
    attract = (pull_len * pull * (0.3 + 2 * strength[:, None])) / k  # heavier pairs pull harder, so sit closer
    np.add.at(disp, src, -attract)
    np.add.at(disp, dst, attract)
    length = np.linalg.norm(disp, axis=1, keepdims=True) + 1e-9
    xy += disp / length * np.minimum(length, 0.3 * (1 - step / 300) + 0.005)
xy = (xy - xy.mean(axis=0)) / np.abs(xy - xy.mean(axis=0)).max(axis=0) * [5.2, 3.0]


# Layout cost: edges crossing a node's label box or passing close to a foreign node, labels over
# nodes, crowded nodes, plus a pull that keeps heavy pairs short
label_width = 0.115 * np.array([len(str(n)) for n in names])
low_bound, high_bound = np.array([-4.8, -3.0]), np.stack([4.9 - label_width, np.full(len(names), 3.0)], axis=1)
xy = np.clip(xy, low_bound, high_bound)
along = np.linspace(0, 1, 60)[None, :, None]


def clutter(p):
    pts = p[src][:, None, :] + along * (p[dst] - p[src])[:, None, :]
    left, right = p[:, 0] + 0.15, p[:, 0] + 0.35 + label_width
    low, high = p[:, 1] - 0.15, p[:, 1] + 0.15
    inside = (
        (pts[None, :, :, 0] > left[:, None, None])
        & (pts[None, :, :, 0] < right[:, None, None])
        & (pts[None, :, :, 1] > low[:, None, None])
        & (pts[None, :, :, 1] < high[:, None, None])
    )
    seg = p[dst] - p[src]
    t = np.clip(((p[:, None, :] - p[src][None]) * seg[None]).sum(2) / (seg**2).sum(1)[None], 0, 1)
    gap = np.linalg.norm(p[:, None, :] - (p[src][None] + t[:, :, None] * seg[None]), axis=2)
    gap[src, np.arange(len(src))] = gap[dst, np.arange(len(src))] = 9
    on_label = (p[None, :, 0] > left[:, None] - 0.1) & (p[None, :, 0] < right[:, None])
    on_label &= abs(p[None, :, 1] - p[:, None, 1]) < 0.3
    np.fill_diagonal(on_label, False)
    apart = np.linalg.norm(p[:, None] - p[None], axis=2) + np.eye(len(p)) * 9
    pull_cost = 0.08 * (strength * np.linalg.norm(seg, axis=1) ** 2).sum()
    return (
        inside.sum() * 30
        + np.clip(0.55 - gap, 0, None).sum() * 80
        + on_label.sum() * 60
        + max(0, 1.0 - apart.min()) * 50
        + pull_cost
    )


best = clutter(xy)
for _ in range(int(min(90000, 90000 * 364 / (len(df) * len(names))))):
    trial = xy.copy()
    trial[rng.integers(len(names))] += rng.normal(scale=0.4 if _ < 10000 else 0.25, size=2)
    trial = np.clip(trial, low_bound, high_bound)
    cost = clutter(trial)
    if cost < best:
        xy, best = trial, cost
nodes = pd.DataFrame({"id": names, "x": xy[:, 0], "y": xy[:, 1]})
pos = nodes.set_index("id")

# Weighted degree (all joint concerts of a musician) sizes each node; the instrument colors it
nodes["weighted_degree"] = [df.loc[(df[SOURCE] == n) | (df[TARGET] == n), WEIGHT].sum() for n in names]
span = nodes["weighted_degree"].max() - nodes["weighted_degree"].min()
nodes["node_size"] = 4.0 + (nodes["weighted_degree"] - nodes["weighted_degree"].min()) / span * 5.0
groups = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["id", INSTRUMENT], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["id", INSTRUMENT], axis=1),
    ]
).drop_duplicates("id")
nodes[INSTRUMENT] = nodes["id"].map(groups.set_index("id")[INSTRUMENT])
instruments = list(pd.unique(groups[INSTRUMENT]))
nodes["label_x"] = nodes["x"] + 0.1 + nodes["node_size"] * 0.028

edges = pd.DataFrame(
    {
        "x": pos.loc[df[SOURCE], "x"].to_numpy(),
        "y": pos.loc[df[SOURCE], "y"].to_numpy(),
        "xend": pos.loc[df[TARGET], "x"].to_numpy(),
        "yend": pos.loc[df[TARGET], "y"].to_numpy(),
        "weight": df[WEIGHT].to_numpy(),
    }
)
# Heavy edges drawn first so thin ones stay visible where they cross
edges = edges.sort_values("weight", ascending=False)
legend_breaks = [5, 15, 25]

# One hidden key per instrument, under the nodes, only to carry the color legend
keys = nodes.drop_duplicates(INSTRUMENT).copy()
keys["node_size"] = 3.0

plot = (
    ggplot()
    # Edges: thickness mapped to joint concerts
    + geom_segment(
        data=edges, mapping=aes(x="x", y="y", xend="xend", yend="yend", size="weight"), color=EDGE_GRAY, alpha=0.6
    )
    + geom_point(data=keys, mapping=aes(x="x", y="y", fill=INSTRUMENT), size=3.0, shape="o", color=INK, stroke=0.75)
    # Nodes drawn on top, one layer per node so each carries its own size outside the edge legend
    + [
        geom_point(
            data=nodes.iloc[[i]],
            mapping=aes(x="x", y="y", fill=INSTRUMENT),
            size=nodes["node_size"].iloc[i],
            color=INK,
            stroke=0.75,
            show_legend=False,
        )
        for i in range(len(nodes))
    ]
    + geom_text(
        data=nodes, mapping=aes(x="label_x", y="y", label="id"), size=8, color=INK, fontweight="bold", ha="left"
    )
    + scale_x_continuous(limits=(nodes["x"].min() - 0.3, (nodes["label_x"] + label_width).max() + 0.2))
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=instruments, name=INSTRUMENT)
    + scale_size_continuous(range=(0.4, 3.2), name=WEIGHT.replace(" per", "\nper"), breaks=legend_breaks)
    + labs(
        title="Joint Concerts · network-weighted · python · plotnine · anyplot.ai",
        subtitle="Edge thickness = joint concerts of two musicians; node size = all joint concerts of a musician",
    )
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_margin=8,
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_position="right",
        plot_margin=0.05,
    )
    + guides(
        size=guide_legend(override_aes={"alpha": 0.8, "color": EDGE_GRAY}), fill=guide_legend(override_aes={"size": 4})
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
