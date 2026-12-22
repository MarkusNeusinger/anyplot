""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-22
"""

import os
import textwrap

import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_size_identity,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per category, in the data's category order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout in inches, so text sizes in points translate directly
PROBLEM = "High scrap rate on line 3"
PANEL_W, PANEL_H = 7.7, 3.95  # drawing area left under the title
ROW = 0.3  # vertical step between two ribs on a bone
SLANT = 0.45  # horizontal lean of a bone per inch of height, away from the head
PAD = 0.06  # gap between a rib's label and its ends
LEAN = 0.08  # extra clearance so a label's top stays off the leaning bone
INDENT = 0.28  # where a sub-cause branches off its cause rib
GAP = 0.12  # clearance between neighbouring bone regions
CAUSE_PT, SUB_PT, CATEGORY_PT, HEAD_PT = 8, 7.5, 9, 10


def text_w(label, size):
    """Approximate rendered width in inches of a label at a point size."""
    return len(label) * 0.58 * size / 72


# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df = pd.read_csv("causes.csv")
rows = [
    ("Machine", "Worn spindle bearing", "Missed lubrication"),
    ("Machine", "Die misalignment", ""),
    ("Machine", "Unstable coolant flow", "Clogged filter"),
    ("Method", "Outdated work instruction", ""),
    ("Method", "Short setup time", "Rushed changeovers"),
    ("Method", "Varying torque sequence", ""),
    ("Material", "Coil thickness variation", "New supplier lot"),
    ("Material", "Surface oxidation", "Damp storage"),
    ("Material", "Wrong alloy temper", ""),
    ("Man", "New night-shift operators", "Incomplete training"),
    ("Man", "Fatigue on 12 h shifts", ""),
    ("Man", "Skipped first-piece check", ""),
    ("Measurement", "Gauge out of calibration", "Overdue service"),
    ("Measurement", "Sample size too small", ""),
    ("Measurement", "Visual-only burr check", ""),
    ("Environment", "Hall temperature swings", "Open loading doors"),
    ("Environment", "Press 5 floor vibration", ""),
    ("Environment", "Dust near the line", ""),
]
df = pd.DataFrame(rows, columns=[CATEGORY, CAUSE, SUB_CAUSE])

# Plot: reads only df and the constants above
categories = df[CATEGORY].dropna().unique().tolist()

# Each bone becomes a list of rows, top to bottom: a cause, then its sub-cause if any
bones = []
for i, category in enumerate(categories):
    upper = i % 2 == 0
    items = []
    for _, rec in df[df[CATEGORY] == category].iterrows():
        cause = "" if pd.isna(rec[CAUSE]) else str(rec[CAUSE])
        sub = "" if pd.isna(rec[SUB_CAUSE]) else str(rec[SUB_CAUSE]).strip()
        items.append(("cause", cause))
        if sub:
            items.append(("sub", sub))
    n = len(items)
    if upper:
        ys = [(n - j) * ROW for j in range(n)]
        end_y = (n + 0.6) * ROW
    else:
        ys = [-(j + 1) * ROW for j in range(n)]
        end_y = -(n + 0.75) * ROW
    bones.append({"category": category, "upper": upper, "items": items, "ys": ys, "end_y": end_y})

# Width each bone needs to the left of its joint, then the joints from left to right
for bone in bones:
    needs = [SLANT * abs(bone["end_y"]) + text_w(bone["category"], CATEGORY_PT) / 2]
    for (kind, label), y in zip(bone["items"], bone["ys"], strict=True):
        if kind == "cause":
            needs.append(SLANT * abs(y) + LEAN + text_w(label, CAUSE_PT) + 2 * PAD)
        else:
            needs.append(SLANT * abs(y) + INDENT + SLANT * ROW + LEAN + text_w(label, SUB_PT) + 2 * PAD)
    bone["need"] = max(needs) + GAP

joint_x = 0.0
for k in range(0, len(bones), 2):
    pair = bones[k : k + 2]
    joint_x += max(b["need"] for b in pair)
    for bone in pair:
        bone["joint"] = joint_x

segments, texts = [], []
for bone in bones:
    category, x0 = bone["category"], bone["joint"]
    end_x = x0 - SLANT * abs(bone["end_y"])
    segments.append({"x": x0, "y": 0.0, "xend": end_x, "yend": bone["end_y"], CATEGORY: category, "w": 1.6})
    texts.append(
        {
            "x": end_x,
            "y": bone["end_y"] + (0.05 if bone["upper"] else -0.05),
            "label": category,
            "va": "bottom" if bone["upper"] else "top",
            "kind": "category",
        }
    )
    cause_y = 0.0
    for (kind, label), y in zip(bone["items"], bone["ys"], strict=True):
        bone_x = x0 - SLANT * abs(y)
        if kind == "cause":
            cause_y, attach_x = y, bone_x - INDENT
            start = bone_x - LEAN - text_w(label, CAUSE_PT) - 2 * PAD
            segments.append({"x": bone_x, "y": y, "xend": start, "yend": y, CATEGORY: category, "w": 0.9})
            texts.append({"x": bone_x - LEAN - PAD, "y": y + 0.02, "label": label, "kind": "cause"})
        else:
            sub_x = attach_x - SLANT * (cause_y - y)
            start = sub_x - LEAN - text_w(label, SUB_PT) - 2 * PAD
            segments.append({"x": attach_x, "y": cause_y, "xend": sub_x, "yend": y, CATEGORY: category, "w": 0.6})
            segments.append({"x": sub_x, "y": y, "xend": start, "yend": y, CATEGORY: category, "w": 0.6})
            texts.append({"x": sub_x - LEAN - PAD, "y": y + 0.02, "label": label, "kind": "sub"})

seg_df = pd.DataFrame(segments)
text_df = pd.DataFrame(texts)

# Head: the problem statement in a box at the right end of the spine
head_text = "\n".join(textwrap.wrap(PROBLEM, 16))
head_lines = head_text.split("\n")
head_w = max(text_w(line, HEAD_PT) for line in head_lines) * 1.12 + 0.24
head_h = len(head_lines) * HEAD_PT * 1.35 / 72 + 0.2
head_x0 = joint_x + 0.3
head_df = pd.DataFrame(
    {
        "xmin": [head_x0],
        "xmax": [head_x0 + head_w],
        "ymin": [-head_h / 2],
        "ymax": [head_h / 2],
        "x": [head_x0 + head_w / 2],
        "y": [0.0],
        "label": [head_text],
    }
)
spine_df = pd.DataFrame({"x": [-0.05], "y": [0.0], "xend": [head_x0], "yend": [0.0]})

# Fit the drawing into the panel at one inch per data unit, centred
x_lo, x_hi = -0.1, head_x0 + head_w + 0.05
top = max(b["end_y"] for b in bones) + 0.3
bottom = min(b["end_y"] for b in bones) - 0.3
x_mid, y_mid = (x_lo + x_hi) / 2, (top + bottom) / 2
half_w, half_h = max(x_hi - x_lo, PANEL_W) / 2, max(top - bottom, PANEL_H) / 2
if half_w / half_h > PANEL_W / PANEL_H:
    half_h = half_w * PANEL_H / PANEL_W
else:
    half_w = half_h * PANEL_W / PANEL_H

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=spine_df, color=INK, size=2.2)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color=CATEGORY, size="w"), data=seg_df)
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"), data=head_df, fill=ELEVATED_BG, color=INK, size=1.2
    )
    + geom_text(
        aes(x="x", y="y", label="label"), data=head_df, color=INK, size=HEAD_PT, fontweight="bold", lineheight=1.2
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=text_df[(text_df["kind"] == "category") & (text_df["va"] == "bottom")],
        color=INK,
        size=CATEGORY_PT,
        fontweight="bold",
        va="bottom",
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=text_df[(text_df["kind"] == "category") & (text_df["va"] == "top")],
        color=INK,
        size=CATEGORY_PT,
        fontweight="bold",
        va="top",
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=text_df[text_df["kind"] == "cause"],
        color=INK,
        size=CAUSE_PT,
        ha="right",
        va="bottom",
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=text_df[text_df["kind"] == "sub"],
        color=INK_SOFT,
        size=SUB_PT,
        fontstyle="italic",
        ha="right",
        va="bottom",
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=categories, guide=None)
    + scale_size_identity()
    + coord_fixed(ratio=1, xlim=(x_mid - half_w, x_mid + half_w), ylim=(y_mid - half_h, y_mid + half_h), expand=False)
    + labs(title="fishbone-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center", margin={"t": 8, "b": 4}),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
