"""anyplot.ai
tree-phylogenetic: Phylogenetic Tree Diagram
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import re

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions, one per clade in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
NODE = "Node"  # role: extra
PARENT = "Parent node"  # role: extra
SPECIES = "Species"  # role: species_names
BRANCH = "Branch length (substitutions per site)"  # role: branch_lengths
CLADE = "Clade"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tree_nodes.csv")
# One row per node in preorder: its parent (empty for the root), its branch length and, for tips, species and clade.
newick = "(((((Human:0.05,Chimpanzee:0.06):0.04,Gorilla:0.1):0.04,Orangutan:0.14):0.035,Gibbon:0.19):0.1,(Macaque:0.175,(Baboon:0.15,Mandrill:0.16):0.025):0.075);"
clade_of = {
    "Human": "Great apes",
    "Chimpanzee": "Great apes",
    "Gorilla": "Great apes",
    "Orangutan": "Great apes",
    "Gibbon": "Gibbons",
    "Macaque": "Old World monkeys",
    "Baboon": "Old World monkeys",
    "Mandrill": "Old World monkeys",
}

rows, open_nodes, last = [], [], None
for token in re.findall(r"[(),]|:[^(),;]+|[^(),:;]+", newick):
    if token == ")":
        last = open_nodes.pop()
    elif token[0] == ":":
        rows[last][BRANCH] = float(token[1:])
    elif token != ",":
        last = len(rows)
        parent = open_nodes[-1] if open_nodes else None
        rows.append({NODE: last, PARENT: parent, SPECIES: None, BRANCH: 0.0, CLADE: None})
        if token == "(":
            open_nodes.append(last)
        else:
            rows[last][SPECIES], rows[last][CLADE] = token, clade_of[token]

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
parent_of = dict(zip(df[NODE], df[PARENT], strict=True))
children = {i: [n for n, p in parent_of.items() if p == i] for i in df[NODE]}
length = dict(zip(df[NODE], df[BRANCH], strict=True))

# x: cumulative branch length from the root (parents precede children in preorder);
# y: tips in preorder, inner nodes at the mean of their children (children precede parents in reverse preorder)
x_pos, y_pos, tip_clades = {}, {}, {}
tips = [n for n in df[NODE] if not children[n]]
y_pos.update({n: float(i) for i, n in enumerate(tips)})
for n in df[NODE]:
    x_pos[n] = 0.0 if pd.isna(parent_of[n]) else x_pos[int(parent_of[n])] + length[n]
for n, c in zip(df[NODE], df[CLADE], strict=True):
    if not children[n]:
        tip_clades[n] = {c}
for n in reversed(list(df[NODE])):
    if children[n]:
        y_pos[n] = sum(y_pos[ch] for ch in children[n]) / len(children[n])
        tip_clades[n] = set().union(*(tip_clades[ch] for ch in children[n]))

# A branch takes its clade's color when all tips below it share one clade, otherwise the neutral label
clades = list(dict.fromkeys(df[CLADE].dropna()))
MIXED = "Shared ancestry"
node_clade = {n: (next(iter(s)) if len(s) == 1 else MIXED) for n, s in tip_clades.items()}

segments = []
for node, parent in parent_of.items():
    if pd.isna(parent):
        continue
    parent = int(parent)
    segments.append(
        {"x": x_pos[parent], "xend": x_pos[node], "y": y_pos[node], "yend": y_pos[node], "clade": node_clade[node]}
    )
    segments.append(
        {"x": x_pos[parent], "xend": x_pos[parent], "y": y_pos[parent], "yend": y_pos[node], "clade": node_clade[node]}
    )
df_segments = pd.DataFrame(segments)

# Hover text for tips: species name, then the distance from the root in the unit named by the branch-length column
unit = BRANCH[BRANCH.index("(") + 1 : BRANCH.rindex(")")] if "(" in BRANCH else ""
df_nodes = pd.DataFrame([{"x": x_pos[n], "y": y_pos[n], "clade": node_clade[n]} for n in df[NODE] if children[n]])
df_tips = pd.DataFrame(
    [
        {
            "x": x_pos[n],
            "y": y_pos[n],
            "clade": node_clade[n],
            "name": s,
            "reading": f"{round(x_pos[n], 4):g} {unit}".strip(),
        }
        for n, s in zip(df[NODE], df[SPECIES], strict=True)
        if not children[n]
    ]
)
df_labels = pd.DataFrame(
    [
        {"x": x_pos[n] + 0.01 * max(x_pos.values()), "y": y_pos[n], "label": s}
        for n, s in zip(df[NODE], df[SPECIES], strict=True)
        if not children[n]
    ]
)

legend_order = [*clades, MIXED]
clade_colors = [*IMPRINT_PALETTE[: len(clades)], INK_SOFT]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major_x=element_line(color=GRID_COLOR, size=0.3),
    panel_grid_major_y=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title_x=element_text(size=12, color=INK),
    axis_title_y=element_blank(),
    axis_text_x=element_text(size=10, color=INK_SOFT),
    axis_text_y=element_blank(),
    axis_ticks_y=element_blank(),
    axis_line_y=element_blank(),
    plot_title=element_text(size=16, face="bold", color=INK),
    legend_title=element_text(size=11, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(size=10, color=INK_SOFT),
    axis_tooltip=element_blank(),
)

plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend", color="clade"), data=df_segments, size=1.1, tooltips="none"
    )
    + geom_point(aes(x="x", y="y", color="clade"), data=df_nodes, size=2.5, show_legend=False, tooltips="none")
    + geom_point(
        aes(x="x", y="y", color="clade"),
        data=df_tips,
        size=2.5,
        show_legend=False,
        tooltips=layer_tooltips().line("@name").line("@reading"),
    )
    + geom_text(aes(x="x", y="y", label="label"), data=df_labels, hjust=0, size=5.5, color=INK_SOFT, tooltips="none")
    + scale_color_manual(values=clade_colors, limits=legend_order, name=CLADE)
    + scale_x_continuous(limits=[0, max(x_pos.values()) * 1.3])
    + labs(title="tree-phylogenetic · python · letsplot · anyplot.ai", x=BRANCH)
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
