"""anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per side of the back-to-back display
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_SIDES = 2  # a back-to-back display has one side of leaves per group

# Columns: set these to your table's column names
HOURS = "Hours between stoppages"  # role: value
LINE = "Packaging line"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("stoppages.csv")
line_a = [12, 15, 18, 21, 23, 23, 27, 29, 31, 34, 34, 36, 38, 42, 45, 47, 51, 56, 58, 63, 67, 72, 79, 88, 104]
line_b = [19, 26, 33, 37, 39, 41, 44, 46, 46, 48, 52, 53, 55, 55, 57, 59, 61, 64, 66, 68, 73, 75, 77, 81, 117]
df = pd.DataFrame({HOURS: line_a + line_b, LINE: ["Line A"] * len(line_a) + ["Line B"] * len(line_b)})

# Plot: reads only df and the constants above
values = df.dropna(subset=[c for c in (HOURS, LINE) if c in df])
side_of = values[LINE].astype("string") if LINE in values else pd.Series("", index=values.index)
groups = list(side_of.unique())
if len(groups) > MAX_SIDES:
    raise ValueError(f"A back-to-back stem-and-leaf plot takes at most {MAX_SIDES} groups, got {len(groups)}")

# Leaf unit: a power of ten that gives roughly 3 to 30 stems; whole numbers keep a unit of at least 1
numbers = values[HOURS].to_numpy(dtype=float)
span = float(np.ptp(numbers)) or float(np.abs(numbers).max()) or 1.0
leaf_unit = 10.0 ** np.round(np.log10(span / 100))
leaf_unit = max(leaf_unit, 1.0) if np.all(numbers % 1 == 0) else leaf_unit
scaled = np.round(numbers / leaf_unit).astype(int)
stems_of = np.floor_divide(scaled, 10)
leaves_of = scaled - stems_of * 10
stems = np.arange(stems_of.min(), stems_of.max() + 1)
leaves = {g: {s: sorted(leaves_of[(side_of == g).to_numpy() & (stems_of == s)]) for s in stems} for g in groups}

# Layout in character cells: [left leaves] | stem | [right leaves]
sides = [None] * (MAX_SIDES - len(groups)) + groups
width_left = max((len(leaves[sides[0]][s]) for s in stems), default=0) if sides[0] else 0
width_right = max(len(leaves[sides[1]][s]) for s in stems)
stem_chars = max(len(str(s)) for s in stems)
cells_x = width_left + width_right + stem_chars + 6
cells_y = len(stems) + 3

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.04, right=0.96, top=0.87, bottom=0.03)
box = ax.get_position()
avail_w = box.width * fig.get_figwidth() * 72
avail_h = box.height * fig.get_figheight() * 72
pitch_y = min(avail_h / cells_y, 26.0)
fontsize = min(pitch_y * 0.72, avail_w / cells_x / 0.95)
pitch_x = fontsize * 0.95

ax.set_xlim(-avail_w / 2, avail_w / 2)
ax.set_ylim(-avail_h / 2, avail_h / 2)
ax.axis("off")

rule_left = -(stem_chars / 2 + 0.9) * pitch_x
rule_right = (stem_chars / 2 + 0.9) * pitch_x
top_y = (len(stems) - 1) * pitch_y / 2
row_y = top_y - np.arange(len(stems)) * pitch_y

for y, s in zip(row_y, stems, strict=True):
    ax.text(0, y, str(s), ha="center", va="center", family="monospace", fontsize=fontsize, color=INK, weight="bold")
    for side, sign, edge in ((sides[0], -1, rule_left), (sides[1], 1, rule_right)):
        if side is None:
            continue
        color = IMPRINT_PALETTE[groups.index(side)]
        for k, leaf in enumerate(leaves[side][s]):
            x = edge + sign * (k + 1) * pitch_x
            ax.text(x, y, str(leaf), ha="center", va="center", family="monospace", fontsize=fontsize, color=color)

line_top = top_y + pitch_y * 0.6
line_bottom = row_y[-1] - pitch_y * 0.6
ax.plot([rule_right, rule_right], [line_bottom, line_top], color=INK_SOFT, linewidth=1.6, solid_capstyle="butt")
if sides[0] is not None:
    ax.plot([rule_left, rule_left], [line_bottom, line_top], color=INK_SOFT, linewidth=1.6, solid_capstyle="butt")

# Group names above each side, stem header above the stem column
header_y = line_top + pitch_y * 0.55
label_size = max(9.0, min(13.0, fontsize * 0.8))
for side, sign, edge in ((sides[0], -1, rule_left), (sides[1], 1, rule_right)):
    if side is None or side == "":
        continue
    count = int(sum(len(v) for v in leaves[side].values()))
    ax.text(
        edge + sign * pitch_x * 0.6,
        header_y,
        f"{side}  (n = {count})",
        ha="right" if sign < 0 else "left",
        va="bottom",
        fontsize=label_size,
        color=IMPRINT_PALETTE[groups.index(side)],
        weight="bold",
    )
ax.text(0, header_y, "Stem", ha="center", va="bottom", fontsize=label_size * 0.85, color=INK_MUTED)

# Reading key built from the first value of the data
readings = []
for side, sign in ((sides[0], -1), (sides[1], 1)):
    if side is None:
        continue
    in_side = scaled[(side_of == side).to_numpy()]
    differing = [v for v in in_side if v // 10 != v % 10]
    pick = int((differing or list(in_side))[0])
    pick_value = pick * leaf_unit
    pick_text = f"{pick_value:g}" if leaf_unit >= 1 else f"{pick_value:.{int(-np.log10(leaf_unit))}f}"
    digits = f"{pick % 10} | {pick // 10}" if sign < 0 else f"{pick // 10} | {pick % 10}"
    readings.append(f"{digits} = {pick_text}" + (f" ({side})" if side else ""))
ax.text(
    0,
    line_bottom - pitch_y * 0.5,
    f"Key: {',  '.join(readings)}  —  {HOURS.lower()}",
    ha="center",
    va="top",
    family="monospace",
    fontsize=label_size * 0.85,
    color=INK_SOFT,
)

title = "stem-leaf-basic · python · matplotlib · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_size, color=INK, y=0.955)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
