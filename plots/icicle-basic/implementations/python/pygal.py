""" anyplot.ai
icicle-basic: Basic Icicle Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import os
import sys


sys.path.pop(0)

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one color per hierarchy level, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Ink on the fills: dark on the light fills, light on the mid-dark blue
LABEL_ON_FILL = ["#1A1A17", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17"]

# Columns: set these to your table's column names
NAME = "Unit"  # role: name
PARENT = "Parent unit"  # role: parent
VALUE = "Headcount"  # role: value
LEVEL = "Level"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("org.csv")
# Organizational hierarchy: only the teams carry a headcount, the rest is summed up
df = pd.DataFrame(
    [
        ("TechCorp", None, None, "Company"),
        ("Engineering", "TechCorp", None, "Division"),
        ("Operations", "TechCorp", None, "Division"),
        ("Sales", "TechCorp", None, "Division"),
        ("Backend", "Engineering", None, "Department"),
        ("Frontend", "Engineering", None, "Department"),
        ("DevOps", "Engineering", None, "Department"),
        ("HR", "Operations", None, "Department"),
        ("Finance", "Operations", None, "Department"),
        ("APAC", "Sales", None, "Department"),
        ("EMEA", "Sales", None, "Department"),
        ("APIs", "Backend", 45, "Team"),
        ("Databases", "Backend", 50, "Team"),
        ("Services", "Backend", 40, "Team"),
        ("Web", "Frontend", 35, "Team"),
        ("Mobile", "Frontend", 30, "Team"),
        ("Infrastructure", "DevOps", 55, "Team"),
        ("Recruiting", "HR", 25, "Team"),
        ("Payroll", "HR", 15, "Team"),
        ("Accounting", "Finance", 35, "Team"),
        ("Planning", "Finance", 25, "Team"),
        ("Enterprise", "APAC", 60, "Team"),
        ("SMB", "APAC", 40, "Team"),
        ("EMEA Enterprise", "EMEA", 70, "Team"),
        ("EMEA SMB", "EMEA", 50, "Team"),
    ],
    columns=[NAME, PARENT, VALUE, LEVEL],
)

# Plot: reads only df and the constants above
names = df[NAME].astype(str).tolist()
kids = {}
for name, parent in zip(names, df[PARENT], strict=True):
    if pd.notna(parent) and str(parent) in names:
        kids.setdefault(str(parent), []).append(name)
roots = [name for name, parent in zip(names, df[PARENT], strict=True) if pd.isna(parent) or str(parent) not in names]

# Depth-first walk: depth per node and the left-to-right order within every level
depth = dict.fromkeys(roots, 0)
order = []
stack = list(reversed(roots))
while stack:
    node = stack.pop()
    order.append(node)
    for child in reversed(kids.get(node, [])):
        depth[child] = depth[node] + 1
        stack.append(child)

# A node's width is its own value, or the sum over its children, summed bottom-up (a missing value counts as 0)
size = {name: (0.0 if pd.isna(v) else float(v)) for name, v in zip(names, df[VALUE], strict=True)}
for node in reversed(order):
    if node in kids:
        size[node] = sum(size[child] for child in kids[node])

total = sum(size[root] for root in roots) or 1.0
n_levels = max(depth.values()) + 1
levels = [df[LEVEL].iloc[names.index(next(n for n in order if depth[n] == d))] for d in range(n_levels)]
px_per_unit = 2765 / total  # drawn width of the plot area per unit of value
NODE_LABEL_PX = 30  # node label size
char_px = 0.6 * NODE_LABEL_PX  # monospace character width at the node label size

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[depth[node] % len(IMPRINT_PALETTE)] for node in order),
    value_colors=tuple(LABEL_ON_FILL[depth[node] % len(LABEL_ON_FILL)] for node in order),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=NODE_LABEL_PX,
    value_label_font_size=NODE_LABEL_PX,
    tooltip_font_size=44,
    opacity="1",
    opacity_hover="1",
    transition="0s",
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=style,
    title="icicle-basic · python · pygal · anyplot.ai",
    show_legend=False,
    tooltip_fancy_mode=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    print_labels=True,
    print_values_position="center",
    margin=30,
    spacing=0,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.bar .rect {{stroke: {PAGE_BG}; stroke-width: 3; stroke-opacity: 1}}",
        # Hover box: one line, the size of the level names, in the page's ink; the printed name stays out of it
        "inline:.tooltip .label {display: none}",
        "inline:.text-overlay text.label {text-anchor: middle; pointer-events: none}",
        f"inline:.tooltip .value {{font-size: 1em !important; fill: {INK} !important}}",
    ],
    range=(0, total),
    x_labels=[str(level) for level in levels[::-1]],
)

# One series per node: its width sits in its own level's row, every other row stays empty
for node in order:
    text = node if len(node) * char_px + 12 <= size[node] * px_per_unit else ""
    cells = [None] * n_levels
    hover = f"{node} · {VALUE}: {size[node]:g}"  # the only line of the hover box, for every rectangle
    cells[n_levels - 1 - depth[node]] = {"value": size[node], "label": text, "formatter": lambda _, t=hover: t}
    chart.add(node, cells)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
