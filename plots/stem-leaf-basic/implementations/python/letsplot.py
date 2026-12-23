""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_reverse,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout of the display in digit widths
LEAF_GAP = 2.2  # distance from the stem column to the first leaf
RULE_GAP = 1.2  # distance from the stem column to its dividing line
MIN_HALF_WIDTH = 16  # keeps short rows from spreading the digits apart

# Columns: set these to your table's column names
SCORE = "Working-memory score (points)"  # role: value
GROUP = "Study group"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
control = np.clip(np.random.normal(64, 11, 26), 35, 100).round()
training = np.clip(np.random.normal(76, 10, 24), 35, 100).round()
df = pd.DataFrame(
    {SCORE: np.concatenate([control, training]), GROUP: ["Control"] * len(control) + ["Training"] * len(training)}
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[SCORE, GROUP])
span = data[SCORE].max() - data[SCORE].min()
leaf_unit = 10.0 ** (np.floor(np.log10(span if span > 0 else max(abs(data[SCORE].max()), 1))) - 1)
units = np.round(data[SCORE].to_numpy(dtype=float) / leaf_unit).astype(int)
leaves = data.assign(stem=units // 10, leaf=units % 10).sort_values(["stem", "leaf"], kind="stable")
leaves["rank"] = leaves.groupby([GROUP, "stem"], sort=False).cumcount()

# Group 0 reads leftward when there are two or more groups; the others stack to the right
groups = list(data[GROUP].unique())
widths = leaves.groupby(GROUP, sort=False)["rank"].max().reindex(groups) + 1
left = groups[:1] if len(groups) > 1 else []
right = [g for g in groups if g not in left]
starts = {g: LEAF_GAP + float(widths[right[:i]].sum()) + 2 * i for i, g in enumerate(right)}
side = leaves[GROUP].map(lambda g: -1 if g in left else 1)
leaves["x"] = side * (leaves[GROUP].map(lambda g: LEAF_GAP if g in left else starts[g]) + leaves["rank"])
leaves["digit"] = leaves["leaf"].astype(str)
leaves["shown"] = (leaves["stem"] * 10 + leaves["leaf"]) * leaf_unit

stems = pd.DataFrame({"stem": np.arange(leaves["stem"].min(), leaves["stem"].max() + 1)})
stems["label"] = stems["stem"].astype(str)
stems["x"] = 0.0
top, bottom = stems["stem"].min() - 0.55, stems["stem"].max() + 0.55
rules = pd.DataFrame({"x": [-RULE_GAP] * bool(left) + [RULE_GAP], "y": top, "yend": bottom})
headers = pd.DataFrame(
    {
        "x": [-LEAF_GAP] * len(left) + [starts[g] for g in right],
        "y": top - 0.45,
        "label": left + right,
        "hjust": [1] * len(left) + [0] * len(right),
        GROUP: left + right,
    }
)
stem_header = pd.DataFrame({"x": [0.0], "y": [top - 0.45], "label": ["Stem"]})
x_left = -(LEAF_GAP + widths[left].sum() + 1) if left else -MIN_HALF_WIDTH / 2
x_right = max(starts[right[-1]] + widths[right[-1]] + 1, MIN_HALF_WIDTH)
x_left = min(x_left, -MIN_HALF_WIDTH) if left else x_left

example = leaves.iloc[len(leaves) // 2]
key = f"Key: {example['stem']} | {example['leaf']} = {example['shown']:g} · leaf unit {leaf_unit:g}"

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y", xend="x", yend="yend"), data=rules, color=INK_SOFT, size=0.9)
    + geom_text(
        aes(x="x", y="stem", label="label"), data=stems, family="monospace", fontface="bold", size=8.5, color=INK
    )
    + geom_text(
        aes(x="x", y="stem", label="digit", color=GROUP),
        data=leaves,
        family="monospace",
        size=8.5,
        tooltips=layer_tooltips().line(f"{GROUP}|@{{{GROUP}}}").line(f"{SCORE}|@shown"),
    )
    + geom_text(
        aes(x="x", y="y", label="label", hjust="hjust", color=GROUP),
        data=headers,
        fontface="bold",
        size=7,
        tooltips="none",
    )
    + geom_text(aes(x="x", y="y", label="label"), data=stem_header, size=6, color=INK_SOFT)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_y_reverse(limits=[bottom + 0.2, top - 1.0])
    + scale_x_continuous(limits=[x_left, x_right])
    + labs(title="stem-leaf-basic · python · letsplot · anyplot.ai", subtitle=SCORE, caption=key)
    + ggsize(800, 450)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        plot_caption=element_text(size=12, color=INK_SOFT),
        legend_position="none",
        axis_title=element_blank(),
        axis_text=element_blank(),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
