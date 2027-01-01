""" anyplot.ai
radar-multi: Multi-Series Radar Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is always the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SKILL = "Skill"  # role: category
SCORE = "Score"  # role: value
TEAM = "Team"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("skills.csv")
skills = ["Communication", "Technical", "Leadership", "Creativity", "Teamwork", "Problem Solving"]
scores = {"Platform": [85, 90, 75, 80, 88, 82], "Mobile": [78, 72, 85, 90, 70, 88], "Data": [65, 88, 70, 75, 92, 78]}
df = pd.DataFrame(
    [(skill, score, team) for team, values in scores.items() for skill, score in zip(skills, values, strict=True)],
    columns=[SKILL, SCORE, TEAM],
)

# Plot
table = df.pivot_table(index=SKILL, columns=TEAM, values=SCORE, sort=False)

# The highest overall average becomes the visual "hero" series: a bolder solid
# stroke and larger dots give the viewer a focal point, while the other series
# keep a thinner solid outline.
hero_name = table.mean().idxmax()

# Style: theme-adaptive chrome, Imprint palette, sizing tuned for the 2400x2400 canvas
custom_style = Style(
    font_family='"Liberation Sans", "DejaVu Sans", Arial, sans-serif',
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    opacity=0.25,
    opacity_hover=0.5,
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

# Equal axes: pygal maps the square that holds the polar circle onto the plot view,
# so the view must be square: the side margins (measured: 123 px each for this
# title, legend and top margin) leave as much width as the top margin and the
# legend leave height.
SIDE_MARGIN = 123
TOP_MARGIN = 112

# Square canvas for the symmetric radar layout; the legend sits at the bottom
# so the polar plot area stays centered.
chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title="radar-multi · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    show_dots=True,
    fill=True,
    inner_radius=0.1,
    range=(0, 100),
    margin=30,
    margin_left=SIDE_MARGIN,
    margin_right=SIDE_MARGIN,
    margin_top=TOP_MARGIN,
    spacing=16,
    # pygal's default stylesheets plus one rule: legend swatches stay opaque so
    # they read like the series' outline and dots
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.legend rect.reactive, .legend .reactive {fill-opacity: 1 !important}",
        "inline:.series .line.reactive { stroke-width: inherit !important; }",
        "inline:.axis.y text { transform: translate(0, 22px); }",
        "inline:.axis { pointer-events: none; }",
    ],
)
chart.x_labels = table.index.tolist()

for team_name in table.columns:
    is_hero = team_name == hero_name
    chart.add(
        str(team_name),
        table[team_name].tolist(),
        dots_size=12 if is_hero else 7,
        stroke_style={"width": 10 if is_hero else 6, "linecap": "round", "linejoin": "round"},
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
