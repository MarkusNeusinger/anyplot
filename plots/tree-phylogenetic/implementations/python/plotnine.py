""" anyplot.ai
tree-phylogenetic: Phylogenetic Tree Diagram
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    theme,
    theme_void,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_BAR = 0.05  # branch length shown by the scale bar
SHARED = "Shared ancestry"  # stems and the root above more than one clade

# Column names
NODE = "node"  # role: species_names
PARENT = "parent"  # role: newick_string
LENGTH = "branch length"  # role: branch_lengths
CLADE = "clade"  # clade of a tip, empty for internal nodes (derived from their tips), used for color

# Data: primate phylogeny (mitochondrial DNA), one row per node in tree order, parents first
# Newick: (Lemur:0.225,((Macaque:0.1,Baboon:0.1):0.05,(Gibbon:0.075,((Gorilla:0.075,
#          (Human:0.05,Chimpanzee:0.05):0.05):0.025,Orangutan:0.075):0.025):0.05):0.125);
df = pd.DataFrame(
    [
        ("Primates", "", 0.0, ""),
        ("Lemur", "Primates", 0.225, "Strepsirrhini"),
        ("Catarrhini", "Primates", 0.125, ""),
        ("Cercopithecidae", "Catarrhini", 0.05, ""),
        ("Macaque", "Cercopithecidae", 0.1, "Old World monkeys"),
        ("Baboon", "Cercopithecidae", 0.1, "Old World monkeys"),
        ("Hominoidea", "Catarrhini", 0.05, ""),
        ("Gibbon", "Hominoidea", 0.075, "Gibbons"),
        ("Hominidae", "Hominoidea", 0.025, ""),
        ("Homininae", "Hominidae", 0.025, ""),
        ("Gorilla", "Homininae", 0.075, "Great apes"),
        ("Hominini", "Homininae", 0.05, ""),
        ("Human", "Hominini", 0.05, "Great apes"),
        ("Chimpanzee", "Hominini", 0.05, "Great apes"),
        ("Orangutan", "Hominidae", 0.075, "Great apes"),
    ],
    columns=[NODE, PARENT, LENGTH, CLADE],
)

# Layout: x is the summed branch length from the root, y spreads the tips in tree order
children = df.groupby(PARENT)[NODE].apply(list).to_dict()
parent_of = df.set_index(NODE)[PARENT].to_dict()
length = df.set_index(NODE)[LENGTH].to_dict()
tip_clade = df.set_index(NODE)[CLADE].to_dict()
root = df.loc[df[PARENT] == "", NODE].iloc[0]
tip_order = [n for n in df[NODE] if n not in children]

x_pos = {root: 0.0}
for node in df[NODE]:
    if node != root:
        x_pos[node] = x_pos[parent_of[node]] + length[node]
y_pos = {tip: float(i) for i, tip in enumerate(tip_order)}

# Internal nodes sit at the mean of their children; a stem takes the color of its clade,
# or the shared color when the tips below it belong to more than one clade
clade = dict(tip_clade)
for node in reversed(df[NODE].tolist()):
    kids = children.get(node)
    if kids:
        y_pos[node] = sum(y_pos[k] for k in kids) / len(kids)
        below = {clade[k] for k in kids}
        clade[node] = below.pop() if len(below) == 1 else SHARED

# Right-angled branches: a horizontal segment per node and a vertical connector across its children
rows = []
for node, parent in zip(df[NODE], df[PARENT], strict=True):
    if parent:
        rows.append((x_pos[parent], x_pos[node], y_pos[node], y_pos[node], clade[node]))
    kids = children.get(node, [])
    if kids:
        rows.append((x_pos[node], x_pos[node], min(y_pos[k] for k in kids), max(y_pos[k] for k in kids), clade[node]))
X, XEND, Y, YEND, SPECIES = "x", "xend", "y", "yend", "species"
segments = pd.DataFrame(rows, columns=[X, XEND, Y, YEND, CLADE])
tips = pd.DataFrame({X: [x_pos[t] for t in tip_order], Y: [y_pos[t] for t in tip_order], SPECIES: tip_order})

x_max = max(x_pos.values())
y_max = len(tip_order) - 1

# Plot
# Legend from top to bottom: clades in tree order, shared ancestry last; colors in Imprint order
tip_clades = {tip_clade[t] for t in tip_order}
clade_order = [c for c in ["Great apes", "Gibbons", "Old World monkeys", "Strepsirrhini"] if c in tip_clades]
clade_order += sorted(tip_clades - set(clade_order)) + [SHARED]
clade_colors = dict(zip(clade_order[:-1], IMPRINT_PALETTE, strict=False))
clade_colors[SHARED] = INK

plot = (
    ggplot()
    + geom_segment(segments, aes(x=X, xend=XEND, y=Y, yend=YEND, color=CLADE), size=1.4, lineend="round")
    + geom_point(tips, aes(x=X, y=Y), size=2.6, color=INK)
    + geom_text(tips, aes(x=X, y=Y, label=SPECIES), ha="left", nudge_x=x_max * 0.025, size=11, color=INK)
    + scale_color_manual(values=[clade_colors[c] for c in clade_order], limits=clade_order)
    + annotate("segment", x=0.0, xend=SCALE_BAR, y=-1.2, yend=-1.2, size=1.4, color=INK_SOFT)
    + annotate("text", x=SCALE_BAR / 2, y=-1.8, label=f"{SCALE_BAR} substitutions / site", size=9, color=INK_SOFT)
    + labs(title="tree-phylogenetic · python · plotnine · anyplot.ai", color="Clade")
    + coord_cartesian(xlim=(-0.03, x_max * 1.6), ylim=(-2.2, y_max + 0.6))
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, ha="center", color=INK),
        legend_position=(0.97, 0.5),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key=element_blank(),
        legend_margin=9,
        plot_margin=0.03,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
