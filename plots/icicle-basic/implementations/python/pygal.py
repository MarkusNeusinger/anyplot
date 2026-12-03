"""anyplot.ai
icicle-basic: Basic Icicle Chart
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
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

# Imprint palette: one color per hierarchy level, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_INK_DARK = "#1A1A17"  # label ink on the green, purple and ochre fills
LABEL_INK_LIGHT = "#FAF8F1"  # label ink on the blue fill
CHAR_PX = 24  # approximate pixel width of one label character at the value font size
LABEL_PAD_PX = 30  # horizontal room a label needs beyond its characters
PLOT_PX = 2900  # approximate drawable width of the plot area on the 3200 px canvas

# Columns: set these to your table's column names
NAME = "name"  # role: name
PARENT = "parent"  # role: parent
VALUE = "Headcount"  # role: value
LEVEL = "Hierarchy level"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("hierarchy.csv")
# Organizational hierarchy: company -> divisions -> departments -> teams (leaf value = headcount)
df = pd.DataFrame(
    [
        ("TechCorp", None, 0, "Company"),
        ("Engineering", "TechCorp", 0, "Division"),
        ("Operations", "TechCorp", 0, "Division"),
        ("Sales", "TechCorp", 0, "Division"),
        ("Backend", "Engineering", 0, "Department"),
        ("Frontend", "Engineering", 0, "Department"),
        ("DevOps", "Engineering", 0, "Department"),
        ("HR", "Operations", 0, "Department"),
        ("Finance", "Operations", 0, "Department"),
        ("APAC", "Sales", 0, "Department"),
        ("EMEA", "Sales", 0, "Department"),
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
kids = {}
for name, parent in zip(df[NAME], df[PARENT], strict=True):
    kids.setdefault(parent if pd.notna(parent) else None, []).append(name)

# Pre-order walk: siblings stay in table order, so each row of the icicle reads left to right
order, depth, stack = [], {}, [(kids[None][0], 0)]
while stack:
    node, d = stack.pop()
    order.append(node)
    depth[node] = d
    stack.extend((child, d + 1) for child in reversed(kids.get(node, [])))

# Each node spans the sum of its leaves
total = df.set_index(NAME)[VALUE].astype(float).to_dict()
for node in reversed(order):
    if node in kids:
        total[node] = sum(total[child] for child in kids[node])
root_total = total[order[0]]
n_levels = max(depth.values()) + 1
level_names = df.groupby(df[NAME].map(depth), sort=True)[LEVEL].first().tolist()

# One series per node; stacked in pre-order it tiles every row with adjacent, value-wide blocks
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=36,
    value_label_font_size=36,
    value_colors=tuple(LABEL_INK_DARK if depth[n] != 2 else LABEL_INK_LIGHT for n in order),
    opacity="1",
    opacity_hover="0.85",
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="icicle-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    print_values_position="center",
    x_labels=level_names[::-1],
    y_title=LEVEL,
    margin=40,
    spacing=0,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.rect {{ stroke: {PAGE_BG}; stroke-width: 4; }} .axis.x text, .axis.x .guides {{ display: none; }}",
    ],
)

for node in order:
    color = IMPRINT_PALETTE[depth[node]]
    share = total[node] / root_total if root_total else 0.0
    fits = share * PLOT_PX > len(str(node)) * CHAR_PX + LABEL_PAD_PX
    points = [None] * n_levels
    points[n_levels - 1 - depth[node]] = {
        "value": total[node],
        "color": color,
        "label": f"{node}: {total[node]:.0f}",
        "formatter": (lambda _, text=node if fits else "": text),
    }
    chart.add(node, points, formatter=lambda _: "")

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
