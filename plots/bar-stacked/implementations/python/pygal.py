""" anyplot.ai
bar-stacked: Stacked Bar Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import sys


script_dir = os.path.dirname(os.path.abspath(__file__))
for path in ("", ".", script_dir):
    if path in sys.path:
        sys.path.remove(path)

import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SPRINT = "Sprint"  # role: category
TASK_TYPE = "Task type"  # role: component
HOURS = "Team hours"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("hours.csv")
# Team hours per task type across six sprints, largest component first
_sprints = ["Sprint 1", "Sprint 2", "Sprint 3", "Sprint 4", "Sprint 5", "Sprint 6"]
_hours = {
    "Development": [212, 236, 198, 244, 228, 205],
    "Code review": [64, 71, 82, 69, 77, 88],
    "Testing": [48, 55, 91, 63, 84, 97],
    "Meetings": [42, 38, 45, 36, 40, 33],
}
df = pd.DataFrame(
    {
        SPRINT: [s for task in _hours for s in _sprints],
        TASK_TYPE: [task for task, values in _hours.items() for _ in values],
        HOURS: [v for values in _hours.values() for v in values],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=SPRINT, columns=TASK_TYPE, values=HOURS, sort=False)
table = table.reindex(columns=df[TASK_TYPE].dropna().unique())


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB color."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def label_color(fill):
    """Near-black or off-white, whichever contrasts more with the fill."""
    dark, light = "#1A1A17", "#F0EFE8"
    lum = luminance(fill) + 0.05
    # contrast ratio against each candidate: (lighter + 0.05) / (darker + 0.05)
    against_dark = lum / (luminance(dark) + 0.05)
    against_light = (luminance(light) + 0.05) / lum
    return dark if against_dark >= against_light else light


custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    tooltip_font_size=28,
    value_colors=tuple(label_color(IMPRINT_PALETTE[i]) for i in range(len(table.columns))),
    stroke_width=2.5,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="bar-stacked · python · pygal · anyplot.ai",
    x_title=SPRINT,
    y_title=HOURS,
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_box_size=36,
    spacing=40,
    margin=50,
    margin_bottom=100,
    print_values=True,
    print_values_position="center",
    truncate_legend=-1,
    css=["file://style.css", "file://graph.css", "inline:.text-overlay text { pointer-events: none; }"],
)

chart.x_labels = table.index.tolist()
for task in table.columns:
    values = [None if pd.isna(v) else v for v in table[task].tolist()]
    chart.add(str(task), values, formatter=lambda v: f"{v:.0f}" if v else "")

os.chdir(script_dir)
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
