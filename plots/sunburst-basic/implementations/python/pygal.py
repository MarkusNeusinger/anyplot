"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per top-level branch
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_ON_WEDGE = "#1A1A17"  # dark text for the light branch hues
LABEL_ON_DARK_WEDGE = "#FAF8F1"  # light text for the blue branch (contrast against #4467A3)

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
TEAM = "Team"  # role: level_2
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Technology"] * 3 + ["Business"] * 3 + ["Operations"] * 3 + ["Marketing"] * 3,
        TEAM: [
            "Backend Engineering",
            "Frontend Engineering",
            "Data Science",
            "Sales",
            "Finance",
            "Legal",
            "IT Support",
            "Human Resources",
            "Facilities",
            "Brand Design",
            "Digital Marketing",
            "Content Marketing",
        ],
        BUDGET: [200, 175, 45, 160, 105, 45, 85, 45, 40, 45, 30, 25],
    }
)


# Plot: reads only df and the constants above
def tint(hex_color, share):
    """Blend a hex color toward white by `share` (0 keeps the color)."""
    rgb = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * share):02X}" for c in rgb)


departments = list(dict.fromkeys(df[DEPARTMENT]))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    # label text of each department wedge: pygal's auto pick is black on every hue
    value_colors=tuple(LABEL_ON_DARK_WEDGE if c == "#4467A3" else LABEL_ON_WEDGE for c in IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=64,
    major_label_font_size=64,
    legend_font_size=44,
    value_font_size=60,
    value_label_font_size=64,
    stroke_width=3,
    stroke_opacity="1",
    opacity="1",
    opacity_hover="1",
)

chart = pygal.Pie(
    style=custom_style,
    width=2400,
    height=2400,
    title="sunburst-basic · python · pygal · anyplot.ai",
    show_legend=False,
    print_labels=True,
    print_values=False,
    margin=150,
)

# One series per department: pygal's dual Pie mode sizes each series' inner wedge by its own
# sum and subdivides the thin outer arc by its datapoints, which yields the two-level sunburst.
# The last (smallest) team carries the department label that pygal prints on the inner wedge.
for i, dept in enumerate(departments):
    teams = df[df[DEPARTMENT] == dept].sort_values(BUDGET, ascending=False, kind="stable")
    steps = max(len(teams) - 1, 1)
    points = []
    for rank, (team, budget) in enumerate(teams[[TEAM, BUDGET]].itertuples(index=False)):
        fill = tint(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], 0.25 + 0.4 * rank / steps)
        style = f"fill: {fill}; stroke: {PAGE_BG}; stroke-width: 6"
        points.append({"value": float(budget), "style": style, "tooltip": f"{team}: {budget:g}"})
    if points:
        points[-1]["label"] = dept
    chart.add(dept, points)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
