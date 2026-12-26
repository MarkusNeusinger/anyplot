"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    geom_tile,
    ggplot,
    guide_colorbar,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.cluster.hierarchy import dendrogram, linkage


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: diverging ends and the theme-adaptive midpoint
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DIV_LOW, DIV_HIGH = IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]
DIV_MID = "#FAF8F1" if THEME == "light" else "#1A1A17"

# Constants
CLUSTER_METHOD = "ward"  # Ward linkage on Euclidean distance, the spec's common default
DEND_ROW_SHARE = 0.28  # row dendrogram width, as a share of the matrix width
DEND_COL_SHARE = 0.22  # column dendrogram height, as a share of the matrix height
STRIP_W = 0.8  # width of the sport strip, in cell units
STRIP_SIZE = 5  # marker size that fills a strip cell
LABEL_MARGIN = 6.0  # room below the matrix for the rotated column labels, in cell units
NO_SPORT = "No sport"
SPORT_COLORS = {  # Imprint positions, without the blue and the matte red of the matrix ramp
    "Sprinting": "#009E73",
    "Weightlifting": "#C475FD",
    "Rowing": "#BD8233",
    "Gymnastics": "#2ABCCD",
    NO_SPORT: "#6B6A63" if THEME == "light" else "#A8A79F",  # muted anchor: fits none of the four
}

# Columns: set these to your table's column names
ATHLETE = "Athlete"  # role: y
TEST = "Fitness test"  # role: x
RESULT = "Result (z-score per test)"  # role: value
SPORT = "Sport"  # role: row_group

# Data: replace this block with your own long table, one row per cell, for example df = pd.read_csv("results.csv")
# 26 invented athletes x 12 fitness tests, four sports plus athletes who fit none; a high result is always the better one
rng = np.random.default_rng(1)
tests = [
    "Sprint speed",
    "Vertical jump",
    "Squat",
    "Deadlift",
    "Grip strength",
    "Balance",
    "Flexibility",
    "Rowing power",
    "Aerobic endurance",
    "Core stability",
    "Agility",
    "Reaction speed",
]
sport_profiles = {  # typical standing of a sport's athletes on each test, in rough z-score units
    "Sprinting": [1.6, 1.3, 0.9, 0.5, 0.2, -0.3, -0.2, -1.0, 0.5, -0.9, 0.6, 1.0],
    "Weightlifting": [0.6, 1.2, 1.7, 1.5, 1.4, -0.6, -0.9, -0.9, -0.6, 0.3, -0.5, -0.4],
    "Rowing": [-0.7, -0.2, 0.9, 1.0, 1.2, -0.4, -0.7, 1.5, 1.5, -0.1, -0.8, -0.9],
    "Gymnastics": [0.1, 1.0, -0.8, -0.7, 1.0, 1.7, 1.6, 0.3, 0.1, -0.4, 1.3, 0.9],
}
sports = [s for s, n in zip(sport_profiles, [7, 6, 5, 5], strict=True) for _ in range(n)]
raw = [rng.uniform(0.55, 1.0) * np.array(sport_profiles[s]) + rng.normal(0, 0.35, len(tests)) for s in sports]
sports += [NO_SPORT] * 3  # athletes whose profile follows no sport
raw += [rng.normal(0, 0.8, len(tests)) for _ in range(3)]
raw = np.array(raw)
values = (raw - raw.mean(axis=0)) / raw.std(axis=0, ddof=1)  # each test: mean 0, standard deviation 1 over all athletes
order = rng.permutation(len(sports))
names = [
    "Ana", "Ben", "Cleo", "Dev", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun", "Kai", "Lena", "Milo",
    "Nia", "Omar", "Pia", "Quin", "Rae", "Sam", "Tara", "Uma", "Vik", "Wren", "Xia", "Yuri", "Zoe",
]  # fmt: skip
df = pd.DataFrame(
    {
        ATHLETE: np.repeat(np.array(names)[order], len(tests)),
        TEST: np.tile(tests, len(sports)),
        RESULT: values[order].round(2).ravel(),
        SPORT: np.repeat(np.array(sports)[order], len(tests)),
    }
)

# Plot: reads only df and the constants above
matrix = df.pivot_table(index=ATHLETE, columns=TEST, values=RESULT, sort=False, dropna=False)
# The clustering orders rows and columns; a missing cell is imputed with its column mean for the ordering only
filled = matrix.fillna(matrix.mean()).fillna(0.0).to_numpy()
links = {"row": linkage(filled, method=CLUSTER_METHOD), "col": linkage(filled.T, method=CLUSTER_METHOD)}
dends = {side: dendrogram(link, no_plot=True) for side, link in links.items()}
table = matrix.iloc[dends["row"]["leaves"], dends["col"]["leaves"]]
sport_of = df.drop_duplicates(ATHLETE).set_index(ATHLETE)[SPORT].loc[table.index]
n_rows, n_cols = table.shape

# One unit per cell; the heatmap spans x 0..n_cols and y 0..n_rows, first leaf at the top
dend_w = DEND_ROW_SHARE * n_cols
dend_h = DEND_COL_SHARE * n_rows

# The sport strip sits between the row tree and the matrix, one square per row
strip = pd.DataFrame({"x": -STRIP_W / 2, "y": n_rows - np.arange(n_rows) - 0.5, SPORT: sport_of.to_numpy()})

# A missing cell stays uncolored: it has no tile
tiles = pd.DataFrame(
    {
        "x": np.tile(np.arange(n_cols) + 0.5, n_rows),
        "y": np.repeat(n_rows - np.arange(n_rows) - 0.5, n_cols),
        "value": table.to_numpy().ravel(),
    }
).dropna()

# Turn scipy's dendrogram coordinates into segments in heatmap units
segments = {}
for side, n_leaves, leaves_on_y in (("row", n_rows, True), ("col", n_cols, False)):
    top = links[side][:, 2].max()
    rows = []
    for leaf_pos, height in zip(dends[side]["icoord"], dends[side]["dcoord"], strict=True):
        pos = [(p - 5) / 10 + 0.5 for p in leaf_pos]
        dist = [h / top for h in height]
        for k in range(len(pos) - 1):
            if leaves_on_y:  # leaves on y (top-down), distance grows leftwards
                rows.append(
                    (
                        -STRIP_W - dist[k] * dend_w,
                        -STRIP_W - dist[k + 1] * dend_w,
                        n_leaves - pos[k],
                        n_leaves - pos[k + 1],
                    )
                )
            else:  # leaves on x, distance grows upwards
                rows.append((pos[k], pos[k + 1], n_rows + dist[k] * dend_h, n_rows + dist[k + 1] * dend_h))
    segments[side] = pd.DataFrame(rows, columns=["x", "xend", "y", "yend"])

row_labels = pd.DataFrame({"x": n_cols + 0.3, "y": n_rows - np.arange(n_rows) - 0.5, "label": table.index.tolist()})
col_labels = pd.DataFrame({"x": np.arange(n_cols) + 0.5, "y": -0.3, "label": table.columns.tolist()})

title = "heatmap-clustered · python · plotnine · anyplot.ai"
limit = max(2.0, np.nanmax(np.abs(table.to_numpy())))  # the color bar always shows -2 to 2

plot = (
    ggplot()
    + geom_tile(aes(x="x", y="y", fill="value"), data=tiles, width=0.96, height=0.96)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=segments["row"], color=INK_SOFT, size=0.3)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend"), data=segments["col"], color=INK_SOFT, size=0.3)
    + geom_point(aes(x="x", y="y", color=SPORT), data=strip, shape="s", size=STRIP_SIZE)
    + geom_text(aes(x="x", y="y", label="label"), data=row_labels, ha="left", size=8, color=INK_SOFT)
    + geom_text(
        aes(x="x", y="y", label="label"), data=col_labels, ha="right", va="top", size=8, color=INK_SOFT, angle=45
    )
    + scale_fill_gradient2(
        low=DIV_LOW,
        mid=DIV_MID,
        high=DIV_HIGH,
        midpoint=0,
        limits=(-limit, limit),
        name=RESULT,
        breaks=[-2, -1, 0, 1, 2],
    )
    + scale_color_manual(values=SPORT_COLORS, breaks=list(SPORT_COLORS), name=SPORT)
    + guides(
        fill=guide_colorbar(
            nbin=64, order=1, theme=theme(legend_title_position="top", legend_key_width=9, legend_key_height=90)
        ),
        color=guide_legend(order=2, override_aes={"size": 4}, theme=theme(legend_title_position="top")),
    )
    + scale_x_continuous(breaks=[], expand=(0, 0))
    + scale_y_continuous(breaks=[], expand=(0, 0))
    + coord_cartesian(
        xlim=(-STRIP_W - dend_w - 0.3, n_cols + 2.4), ylim=(-LABEL_MARGIN, n_rows + dend_h + 0.3), expand=False
    )
    + labs(x="", y="", title=title)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(size=8),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=12, ha="center", color=INK),
        plot_title_position="plot",
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=8.5, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_box="vertical",
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
