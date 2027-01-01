"""anyplot.ai
polar-line: Polar Line Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: theta
DAYS = ["Breezy day", "Calm day"]  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
breezy_day = [3.2, 2.8, 2.5, 2.1, 2.0, 2.3, 3.1, 4.5, 6.2, 7.8, 8.9, 9.5]
breezy_day += [10.2, 10.8, 10.5, 9.8, 8.6, 7.2, 5.8, 4.2, 3.8, 3.5, 3.3, 3.2]
calm_day = [2.1, 1.9, 1.8, 1.7, 1.6, 1.8, 2.4, 3.2, 4.1, 4.8, 5.2, 5.6]
calm_day += [5.8, 5.9, 5.7, 5.2, 4.6, 3.8, 3.1, 2.5, 2.3, 2.2, 2.1, 2.0]
df = pd.DataFrame({HOUR: [f"{h:02d}:00" for h in range(24)], DAYS[0]: breezy_day, DAYS[1]: calm_day})

# Plot

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=48,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
    opacity=0.9,
    opacity_hover=1.0,
)

chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title="Wind speed (m/s) by hour · polar-line · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=36,
    dots_size=7,
    fill=False,
    range=(0, 11),
    y_labels=[0, 5, 10],
    show_dots=True,
    inner_radius=0.1,
    margin=60,
    # Only the data answers the pointer: axis labels stay silent on hover
    css=["file://style.css", "file://graph.css", "inline:.axis { pointer-events: none; }"],
)
chart.x_labels = df[HOUR].tolist()
for day in DAYS:
    chart.add(day, df[day].tolist())

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
