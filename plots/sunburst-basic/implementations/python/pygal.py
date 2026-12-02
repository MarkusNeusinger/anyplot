"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-07-26
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per top-level branch, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
TEAM = "Team"  # role: level_2
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    [
        ("Technology", "Backend Engineering", 200),
        ("Technology", "Frontend Engineering", 175),
        ("Technology", "Data Science", 45),
        ("Business", "Sales", 160),
        ("Business", "Finance", 105),
        ("Business", "Legal", 45),
        ("Operations", "IT Support", 85),
        ("Operations", "Human Resources", 45),
        ("Operations", "Facilities", 40),
        ("Marketing", "Brand Design", 45),
        ("Marketing", "Digital Marketing", 30),
        ("Marketing", "Content Marketing", 25),
    ],
    columns=[DEPARTMENT, TEAM, BUDGET],
)

# Plot
# pygal's dual Pie mode sizes each series' inner wedge by that series' own sum
# and subdivides a thin outer arc by its datapoints, so one series per
# department gives a two-ring sunburst. The department name rides on the last
# datapoint of each series (pygal paints the inner wedge from it); team names
# stay in the tooltips because the outer ring is too thin to hold them.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    opacity="1",
    opacity_hover="0.85",
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=56,
    stroke_width=3,
)

chart = pygal.Pie(
    style=custom_style,
    width=2400,
    height=2400,
    title="sunburst-basic · python · pygal · anyplot.ai",
    show_legend=False,
    print_labels=True,
    print_values=False,
    margin=380,
)

for i, (dept, group) in enumerate(df.groupby(DEPARTMENT, sort=False)):
    n = len(group)
    points = []
    for j, (team, value) in enumerate(zip(group[TEAM], group[BUDGET], strict=True)):
        # lighter tint of the department hue: later teams are mixed further toward white
        base = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
        mix = 0.5 * j / max(n - 1, 1)
        tint = "#" + "".join(f"{round(int(base[k : k + 2], 16) * (1 - mix) + 255 * mix):02X}" for k in (1, 3, 5))
        points.append({"value": value, "color": tint, "label": dept if j == n - 1 else "", "tooltip": team})
    chart.add(dept, points)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
