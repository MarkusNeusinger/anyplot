""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-22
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
    geom_label,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout of the diagram in plot units, true for any table
BONE_SPACING = 40.0  # horizontal distance between neighbouring bone pairs on the spine
CAUSE_STEP = 3.2  # vertical distance between two ribs on one bone
LEAN = 1.4  # horizontal run of a bone per unit of its height, away from the head
CHAR_WIDTH = 0.95  # approximate width of one label character in x units

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause
PROBLEM = "High scrap rate\non line 3"  # the effect at the head of the spine

# Data: replace this block with your own table, for example df = pd.read_csv("causes.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Machine"] * 3
        + ["Method"] * 3
        + ["Material"] * 3
        + ["Man"] * 3
        + ["Measurement"] * 3
        + ["Environment"] * 3,
        CAUSE: [
            "Worn spindle bearing",
            "Die misalignment",
            "Unstable hydraulic pressure",
            "Outdated work instruction",
            "Cycle time too short",
            "No first-piece check",
            "Coil thickness variation",
            "Supplier lot mix-up",
            "Surface rust on blanks",
            "New operators on shift",
            "Setup skipped under pressure",
            "Fatigue on night shift",
            "Gauge out of calibration",
            "Sampling interval too wide",
            "Inconsistent defect criteria",
            "Shop floor humidity",
            "Temperature swings",
            "Vibration from press 5",
        ],
        SUB_CAUSE: [
            "missed lubrication",
            None,
            "leaking seal",
            None,
            "line speed raised",
            None,
            None,
            "unlabelled pallets",
            "open storage",
            "short training",
            None,
            None,
            "calibration overdue",
            None,
            None,
            None,
            "doors left open",
            None,
        ],
    }
)

# Plot: reads only df and the constants above
categories = list(dict.fromkeys(df[CATEGORY].dropna()))
colors = {cat: IMPRINT_PALETTE[i] for i, cat in enumerate(categories)}
n_pairs = (len(categories) + 1) // 2
head_x = BONE_SPACING * (n_pairs + 0.35)

bones, ribs, hooks, cause_labels, sub_labels, cat_labels = [], [], [], [], [], []
for i, cat in enumerate(categories):
    group = df[df[CATEGORY] == cat]
    side = 1 if i % 2 == 0 else -1  # alternate above and below the spine, in opposite pairs
    root_x = BONE_SPACING * (i // 2 + 1)
    height = CAUSE_STEP * (len(group) + 1)  # a bone with more causes is longer
    run = LEAN * height
    bones.append({"x": root_x, "y": 0.0, "xend": root_x - run, "yend": side * height, "cat": cat})
    cat_labels.append({"x": root_x - run, "y": side * (height + 1.6), "label": cat, "cat": cat})
    for k, (cause, sub) in enumerate(zip(group[CAUSE], group[SUB_CAUSE], strict=True)):
        rib_y = side * CAUSE_STEP * (len(group) - k)  # ribs spread evenly, first cause at the outer end
        rib_x = root_x - run * abs(rib_y) / height
        # text above a rib clears the bone by its lean when the bone leans that way
        label_x = rib_x - 1.0 - (LEAN * 1.9 if side > 0 else 0)
        ribs.append({"x": rib_x, "y": rib_y, "xend": label_x - CHAR_WIDTH * len(str(cause)), "yend": rib_y, "cat": cat})
        cause_labels.append({"x": label_x, "y": rib_y + 0.35, "label": cause})
        if pd.notna(sub) and str(sub).strip():
            hook_x = rib_x - 1.6 - (LEAN * 1.15 if side < 0 else 0)
            sub_y = rib_y - 1.15
            hooks.append({"x": hook_x, "y": rib_y, "xend": hook_x, "yend": sub_y, "cat": cat})
            hooks.append({"x": hook_x, "y": sub_y, "xend": hook_x - 1.2, "yend": sub_y, "cat": cat})
            sub_labels.append({"x": hook_x - 1.6, "y": sub_y, "label": sub})

bones_df = pd.DataFrame(bones)
ribs_df = pd.DataFrame(ribs)
hooks_df = pd.DataFrame(hooks, columns=["x", "y", "xend", "yend", "cat"])
causes_df = pd.DataFrame(cause_labels)
subs_df = pd.DataFrame(sub_labels, columns=["x", "y", "label"])
cats_df = pd.DataFrame(cat_labels)

# Head: an arrow-shaped box carrying the problem statement
problem_lines = PROBLEM.split("\n")
head_w = CHAR_WIDTH * 1.5 * max(len(line) for line in problem_lines) + 6
head_h = 2.6 * len(problem_lines) + 2.4
head_df = pd.DataFrame(
    {
        "x": [head_x, head_x + head_w, head_x + head_w + 4, head_x + head_w, head_x],
        "y": [head_h / 2, head_h / 2, 0, -head_h / 2, -head_h / 2],
    }
)

label_left = np.nanmin(
    np.concatenate(
        [
            (ribs_df["xend"] - 1).to_numpy(),
            (subs_df["x"] - CHAR_WIDTH * subs_df["label"].str.len()).to_numpy(),
            (cats_df["x"] - CHAR_WIDTH * 1.3 * cats_df["label"].str.len() / 2).to_numpy(),
        ]
    )
)
spine_start = min(label_left, bones_df["xend"].min()) + 4
y_extent = np.abs(cats_df["y"]).max() + 2.0
x_limits = [label_left - 7, head_x + head_w + 6]

plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=pd.DataFrame({"x": [spine_start], "y": [0.0], "xend": [head_x], "yend": [0.0]}),
        color=INK,
        size=2.4,
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color="cat"), data=bones_df, size=1.8)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color="cat"), data=ribs_df, size=0.9)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color="cat"), data=hooks_df, size=0.6)
    + geom_text(aes(x="x", y="y", label="label"), data=causes_df, hjust=1, vjust=0, size=5.4, color=INK)
    + geom_text(
        aes(x="x", y="y", label="label"), data=subs_df, hjust=1, vjust=0.5, size=4.8, color=INK_SOFT, fontface="italic"
    )
    + geom_label(
        aes(x="x", y="y", label="label", fill="cat"),
        data=cats_df,
        size=6.6,
        fontface="bold",
        color=INK,
        alpha=0.3,
        label_padding=0.45,
        label_r=0.2,
        label_size=0,
    )
    + geom_polygon(aes(x="x", y="y"), data=head_df, fill=ELEVATED_BG, color=INK, size=1.2)
    + geom_text(x=head_x + (head_w + 4) / 2 - 1, y=0, label=PROBLEM, size=7, fontface="bold", color=INK, lineheight=1.2)
    + scale_color_manual(values=colors)
    + scale_fill_manual(values=colors)
    + scale_x_continuous(limits=x_limits, expand=[0, 0])
    + scale_y_continuous(limits=[-y_extent, y_extent], expand=[0, 0])
    + labs(title="fishbone-basic · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        legend_position="none",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
