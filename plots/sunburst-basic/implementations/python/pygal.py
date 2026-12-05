"""anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per department, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TINT_STEP = (
    0.1  # share of white mixed in per team of a department; kept small so the theme's ink color reads on every ring
)


def tint(hex_color, share):
    """Mix a hex color with white; share 0 keeps the color."""
    return "#" + "".join(f"{round(int(hex_color[i : i + 2], 16) * (1 - share) + 255 * share):02X}" for i in (1, 3, 5))


def label_ink(fill):
    """The darker or lighter ink, whichever contrasts more with the fill."""

    def luminance(hex_color):
        lin = [(int(hex_color[i : i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    lum = luminance(fill)
    return (
        "#1A1A17"
        if (lum + 0.05) / (luminance("#1A1A17") + 0.05) > (luminance("#F0EFE8") + 0.05) / (lum + 0.05)
        else "#F0EFE8"
    )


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

# Plot
# One pygal series per department: in a multi-series Pie, pygal sizes each
# series' inner wedge by that series' own sum and subdivides its outer ring by
# the series' datapoints, which is a two-level sunburst. The inner wedge takes
# its label from the last datapoint, so each department lists its smallest team
# last and that point carries the department name.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    value_colors=tuple(label_ink(c) for c in IMPRINT_PALETTE),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=38,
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
    margin=230,
    # Labels centered on their segment at a size that reads on the 2400 px canvas
    css=["file://style.css", "file://graph.css", "inline:.text-overlay text.label{text-anchor:middle;font-size:40px}"],
)

for i, (dept, group) in enumerate(df.groupby(DEPARTMENT, sort=False)):
    group = group.sort_values(BUDGET, ascending=False)
    base = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    points = [
        {"value": row[BUDGET], "color": tint(base, TINT_STEP * (k + 1)), "label": "", "tooltip": row[TEAM]}
        for k, (_, row) in enumerate(group.iterrows())
    ]
    points[-1]["label"] = dept
    chart.add(dept, points)

svg = chart.render(is_unicode=True)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", dpi=72)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
