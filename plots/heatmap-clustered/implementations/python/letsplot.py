"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave
from scipy.cluster.hierarchy import dendrogram, linkage


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#8C8B83" if THEME == "light" else "#6B6A63"  # a town that fits no kind

# Imprint palette: diverging map from the negative to the positive anchor, midpoint follows the page
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
IMPRINT_DIV = (IMPRINT_PALETTE[4], PAGE_BG, IMPRINT_PALETTE[2])
# Kind strip: the palette without the diverging map's blue and red, so a strip color never reads as a cell value
KIND_PALETTE = [c for c in IMPRINT_PALETTE if c not in (IMPRINT_DIV[0], IMPRINT_DIV[2])]

# Columns: set these to your table's labels
TOWN = "Town"  # role: y
MEASURE = "Measure"  # role: x
LEVEL = "Level (z-score per measure)"  # role: value
KIND = "Kind of town"  # role: row_group
NO_KIND = "No kind"  # the row_group value of a town that fits none of the kinds

# Data: replace this block with your own long table, one row per town and measure, for example df = pd.read_csv("towns.csv")
rng = np.random.default_rng(7)
measures = [
    "Rent", "Commute", "Noise", "Green space", "Air quality", "Nightlife", "Transit",
    "Schools", "Safety", "Fiber coverage", "Grocery prices", "Sunshine", "Cycle paths", "Parking",
]  # fmt: skip
# Typical profile of each kind over the 14 measures (before standardizing), plus towns that fit none
profile = {
    "Seaside": [1.0, 0.0, -0.5, 1.0, 1.0, 0.5, -0.5, 0.0, 0.5, 0.0, 1.0, 2.0, 0.5, -0.5],
    "University": [0.0, -1.0, 0.5, -0.5, 0.0, 2.0, 2.0, 1.5, 0.0, 1.5, -0.5, 0.0, 2.0, -1.5],
    "Mountain": [-1.0, 1.0, -1.5, 2.0, 2.0, -1.5, -1.5, 0.0, 1.0, -1.5, 0.5, -0.5, -1.0, 1.5],
    "Commuter": [0.5, 2.0, -0.5, 0.0, -0.5, -1.0, 0.0, 1.0, 1.5, 1.0, 0.0, 0.0, -1.0, 2.0],
    "Market": [-1.5, -0.5, 1.5, -1.5, -1.0, 0.5, 0.5, -1.0, -1.5, 0.0, -1.5, 0.0, 0.0, 0.0],
}
town_names = [
    "Alderby", "Brinmouth", "Carrowick", "Dunhaven", "Eastlake", "Fenwick", "Garthorn", "Hollowby", "Ironford",
    "Juniper Bay", "Kettlewick", "Larkmoor", "Marrowdale", "Northcastle", "Oakhurst", "Pennywell", "Quillby",
    "Ravensholt", "Saltmarsh", "Thistledown", "Underhill", "Valemouth", "Wrenfield", "Yarrowby", "Zennor", "Ashgrove",
]  # fmt: skip
kinds = ["Seaside"] * 5 + ["University"] * 5 + ["Mountain"] * 5 + ["Commuter"] * 5 + ["Market"] * 3 + [NO_KIND] * 3
base = np.array([profile[k] if k in profile else rng.normal(0, 1.2, len(measures)) for k in kinds])
raw = base + rng.normal(0, 0.6, base.shape)
level = (raw - raw.mean(axis=0)) / raw.std(axis=0)  # each measure: mean 0 and standard deviation 1 over all towns
df = pd.DataFrame(level, index=town_names, columns=measures).rename_axis(index=TOWN, columns=MEASURE)
df = df.reset_index().melt(id_vars=TOWN, var_name=MEASURE, value_name=LEVEL)
df[KIND] = df[TOWN].map(dict(zip(town_names, kinds, strict=True)))

# Plot: reads only df and the constants above
matrix = df.pivot_table(index=TOWN, columns=MEASURE, values=LEVEL, aggfunc="mean", dropna=False)
town_kind = df.groupby(TOWN)[KIND].first()
ordering = matrix.fillna(
    np.nanmean(matrix.to_numpy())
)  # clustering distances only; a missing cell stays uncolored below
row_dendro = dendrogram(linkage(ordering.to_numpy(), method="ward"), no_plot=True)
col_dendro = dendrogram(linkage(ordering.to_numpy().T, method="ward"), no_plot=True)
clustered = matrix.iloc[row_dendro["leaves"], col_dendro["leaves"]]
n_rows, n_cols = clustered.shape

# One shared coordinate system keeps every dendrogram leaf on its own row or column of cells
tiles = clustered.reset_index().melt(id_vars=TOWN, var_name=MEASURE, value_name=LEVEL)
tiles[LEVEL] = tiles[LEVEL].round(2)  # the hover shows the value as drawn, to two decimals
tiles["x"] = tiles[MEASURE].map({name: i for i, name in enumerate(clustered.columns)})
tiles["y"] = tiles[TOWN].map({name: n_rows - 1 - i for i, name in enumerate(clustered.index)})

# Kind strip: one square per town, left of the matrix, in the row's own y position
strip_x = -1.0
strip = pd.DataFrame({TOWN: clustered.index, KIND: town_kind.reindex(clustered.index).to_numpy()})
strip["x"] = strip_x
strip["y"] = n_rows - 1 - np.arange(n_rows)
kind_order = [k for k in dict.fromkeys(strip[KIND].dropna()) if k != NO_KIND]
kind_order += [NO_KIND] if (strip[KIND] == NO_KIND).any() else []
kind_colors = [MUTED if k == NO_KIND else KIND_PALETTE[i % len(KIND_PALETTE)] for i, k in enumerate(kind_order)]
strip[KIND] = pd.Categorical(strip[KIND], categories=kind_order)

# Each U-shaped link becomes three segments: leaf positions 0..n-1, heights as merge distance
trees = {}
for side, dendro in (("col", col_dendro), ("row", row_dendro)):
    trees[side] = pd.DataFrame(
        [
            (x[k] / 10 - 0.5, y[k], x[k + 1] / 10 - 0.5, y[k + 1])
            for x, y in zip(dendro["icoord"], dendro["dcoord"], strict=True)
            for k in range(3)
        ],
        columns=["pos", "height", "pos_end", "height_end"],
    )
col_seg, row_seg = trees["col"], trees["row"]
gap, share = 0.4, 0.22  # space between matrix and tree, tree depth as a share of the matrix side
row_base = strip_x - 0.5 - gap  # the row tree starts left of the kind strip
col_scale = share * n_rows / col_seg[["height", "height_end"]].to_numpy().max()
row_scale = share * n_cols / row_seg[["height", "height_end"]].to_numpy().max()
# Column tree grows upward from the top edge of the matrix
col_seg = pd.DataFrame(
    {
        "x": col_seg["pos"],
        "y": n_rows - 0.5 + gap + col_seg["height"] * col_scale,
        "xend": col_seg["pos_end"],
        "yend": n_rows - 0.5 + gap + col_seg["height_end"] * col_scale,
    }
)
# Row tree grows to the left of the strip; towns run top to bottom, so leaf positions are flipped
row_seg = pd.DataFrame(
    {
        "x": row_base - row_seg["height"] * row_scale,
        "y": n_rows - 1 - row_seg["pos"],
        "xend": row_base - row_seg["height_end"] * row_scale,
        "yend": n_rows - 1 - row_seg["pos_end"],
    }
)
x_min = min(row_seg["x"].min(), row_seg["xend"].min())
y_max = max(col_seg["y"].max(), col_seg["yend"].max())
limit = max(3.0, math.ceil(np.nanmax(np.abs(tiles[LEVEL]))))  # equally strong on both sides of zero

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_blank(),
    axis_ticks=element_blank(),
    axis_tooltip=element_blank(),
    plot_title=element_text(color=INK, size=16, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=11),
    legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
    legend_position="bottom",
)

# Hover: the town, the measure, then the bar's title beside the value (no position numbers)
cell_tooltip = layer_tooltips().title(f"@{{{TOWN}}}").line(f"@{{{MEASURE}}}").line(f"{LEVEL}|@{{{LEVEL}}}")
strip_tooltip = layer_tooltips().title(f"@{{{TOWN}}}").line(f"@{{{KIND}}}")

plot = (
    ggplot()
    + geom_tile(aes(x="x", y="y", fill=LEVEL), data=tiles, width=0.96, height=0.96, tooltips=cell_tooltip)
    + geom_point(
        aes(x="x", y="y", color=KIND), data=strip, shape=15, size=5.5, tooltips=strip_tooltip, show_legend=True
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=col_seg, size=0.4, color=INK_SOFT)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=row_seg, size=0.4, color=INK_SOFT)
    + scale_fill_gradient2(
        low=IMPRINT_DIV[0], mid=IMPRINT_DIV[1], high=IMPRINT_DIV[2], midpoint=0, limits=[-limit, limit], name=LEVEL
    )
    + scale_color_manual(values=kind_colors, breaks=kind_order, name=KIND)
    + scale_x_continuous(
        breaks=list(range(n_cols)), labels=list(clustered.columns), limits=[x_min, n_cols - 0.5], expand=[0, 0.01]
    )
    + scale_y_continuous(
        breaks=list(range(n_rows)),
        labels=list(clustered.index[::-1]),
        limits=[-0.5, y_max],
        position="right",
        expand=[0, 0.01],
    )
    + guides(color=guide_legend(override_aes={"size": 6}))
    + labs(title="heatmap-clustered · python · letsplot · anyplot.ai", x=MEASURE, y=TOWN)
    + theme_minimal()
    + theme(axis_text_x=element_text(angle=45, hjust=1))
    + anyplot_theme
    + ggsize(600, 600)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
