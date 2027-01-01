"""anyplot.ai
icicle-basic: Basic Icicle Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: all eight positions, one per top-level branch in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
ROOT_COLOR = "#7A7A72"  # neutral fill for the root block, identical in both themes
PAD_PX = 12  # free space kept on each side of a label inside its rectangle, in pixels

# Columns: set these to your table's column names
NAME = "Budget line"  # role: name
PARENT = "Parent"  # role: parent
VALUE = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Annual budget by department, project and expense category; only leaves carry a value
rows = [
    ("Company", None, None),
    ("Engineering", "Company", None),
    ("Marketing", "Company", None),
    ("Operations", "Company", None),
    ("Sales", "Company", None),
    ("Platform", "Engineering", None),
    ("Mobile App", "Engineering", None),
    ("Campaigns", "Marketing", None),
    ("Brand", "Marketing", None),
    ("Logistics", "Operations", None),
    ("Facilities", "Operations", None),
    ("Enterprise", "Sales", None),
    ("Retail", "Sales", None),
    ("Platform Staff", "Platform", 1450),
    ("Platform Cloud", "Platform", 780),
    ("Mobile Staff", "Mobile App", 920),
    ("Mobile Tools", "Mobile App", 210),
    ("Campaign Media", "Campaigns", 640),
    ("Campaign Events", "Campaigns", 330),
    ("Brand Agency", "Brand", 280),
    ("Brand Content", "Brand", 190),
    ("Shipping", "Logistics", 710),
    ("Warehousing", "Logistics", 460),
    ("Rent", "Facilities", 520),
    ("Utilities", "Facilities", 150),
    ("Enterprise Staff", "Enterprise", 880),
    ("Enterprise Travel", "Enterprise", 240),
    ("Retail Staff", "Retail", 560),
    ("Retail Commissions", "Retail", 310),
]
df = pd.DataFrame(rows, columns=[NAME, PARENT, VALUE])

# Plot: reads only df and the constants above
children = {name: [] for name in df[NAME]}
for name, parent in zip(df[NAME], df[PARENT], strict=True):
    if parent in children:
        children[parent].append(name)
own_value = dict(zip(df[NAME], df[VALUE], strict=True))
root = df.loc[df[PARENT].isna(), NAME].iloc[0]


# Parents before children (breadth first); walking it backwards gives subtree totals and depths
order = [root]
for name in order:
    order.extend(children[name])
totals, depths = {}, {}
for name in reversed(order):
    if children[name]:
        totals[name] = sum(totals[child] for child in children[name])
    else:
        totals[name] = 0.0 if pd.isna(own_value[name]) else own_value[name]
    depths[name] = 1 + max((depths[child] for child in children[name]), default=0)

n_levels = depths[root]
branch_color = {name: IMPRINT_PALETTE[i] for i, name in enumerate(children[root])}

# Icicle layout: one row per level, children split the parent's width by value
rects = []
stack = [(root, 0.0, 1.0, 0, None)]
while stack:
    name, x0, x1, level, branch = stack.pop()
    rects.append((name, x0, x1 - x0, level, branch))
    x = x0
    for child in children[name]:
        width = (x1 - x0) * totals[child] / totals[name] if totals[name] else 0.0
        stack.append((child, x, x + width, level + 1, child if level == 0 else branch))
        x += width

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, bottom=0.03, top=0.88)
renderer = fig.canvas.get_renderer()
row_height = 1.0 / n_levels
gap = 0.002

for name, x, width, level, branch in rects:
    if branch is None:
        color = to_rgb(ROOT_COLOR)
    else:
        # Lighter toward the leaves, mixed with white so the fill is identical in both themes
        mix = 0.28 * (level - 1)
        color = tuple(c + (1 - c) * mix for c in to_rgb(branch_color[branch]))
    y = 1.0 - (level + 1) * row_height
    ax.add_patch(
        Rectangle(
            (x + gap, y + gap), width - 2 * gap, row_height - 2 * gap, facecolor=color, edgecolor=PAGE_BG, linewidth=1.2
        )
    )

    # Pick the text color with the better contrast
    fontsize = 9 if level < 2 else 8
    lum = [0.2126, 0.7152, 0.0722]
    rel = sum(
        w * (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4) for w, c in zip(lum, color, strict=True)
    )
    text_color = "#1A1A17" if (rel + 0.05) / 0.05 > 1.05 / (rel + 0.05) else "#FFFFFF"
    # Full name on one line; a two-word name that does not fit breaks after its first word;
    # a rectangle too narrow for either form gets no label
    name = str(name)
    if branch is None:
        options = [f"{name}\n{VALUE}: {totals[name]:,.0f}"]
    else:
        options = [f"{name}\n{totals[name]:,.0f}"]
        if " " in name:
            options.append(f"{name.replace(' ', chr(10), 1)}\n{totals[name]:,.0f}")
    room = (width - 2 * gap) * ax.bbox.width - 2 * PAD_PX
    for option in options:
        label = ax.text(
            x + width / 2,
            y + row_height / 2,
            option,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold" if level < 2 else "regular",
            color=text_color,
            linespacing=1.25,
        )
        if label.get_window_extent(renderer).width <= room:
            break
        label.remove()

# Style
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")
ax.set_title("icicle-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=8)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
