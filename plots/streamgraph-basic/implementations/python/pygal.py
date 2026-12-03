"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per genre in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming Hours"  # role: value

# Data: monthly streaming hours by music genre over two years
# (replace with your own long table, for example df = pd.read_csv("streams.csv"))
np.random.seed(42)
months = pd.date_range("2023-01-01", periods=24, freq="MS")
base_values = {"Pop": 45, "Rock": 35, "Hip-Hop": 40, "Electronic": 30, "Jazz": 15}
rows = []
for genre, base in base_values.items():
    trend = np.linspace(0, np.random.uniform(-10, 15), len(months))
    seasonal = 8 * np.sin(np.linspace(0, 4 * np.pi, len(months)) + np.random.uniform(0, 2 * np.pi))
    noise = np.random.randn(len(months)) * 3
    values = np.maximum(base + trend + seasonal + noise, 5)
    rows.append(pd.DataFrame({MONTH: months, GENRE: genre, HOURS: values}))
df = pd.concat(rows, ignore_index=True)

# Plot
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False)

# Inside-out layer ordering (Byron & Wattenberg): the genre with the widest
# peak-to-trough swing sits in the visual center, with progressively calmer
# genres nested outward on alternating sides, to minimize the stream's wiggle.
swing = (table.max() - table.min()).sort_values(ascending=False)
ordered = [None] * len(swing)
left = right = len(swing) // 2
for i, genre in enumerate(swing.index):
    if i == 0:
        ordered[left] = genre
    elif i % 2 == 1:
        left -= 1
        ordered[left] = genre
    else:
        right += 1
        ordered[right] = genre
table = table[ordered]

# Centered baseline: the invisible first series sits at -total/2, so the stack
# spans -total/2 to +total/2 around the middle axis.
total = table.sum(axis=1)
baseline = (-total / 2).tolist()
y_range = total.max() / 2 * 1.12

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(PAGE_BG, *IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.88,
    opacity_hover=0.95,
)

# The centered baseline has no absolute meaning, so the y-axis ticks and grid
# are hidden. pygal always draws a "major line" at the first x tick; the inline
# CSS override removes it.
chart = pygal.StackedLine(
    width=3200,
    height=1800,
    title="streamgraph-basic · python · pygal · anyplot.ai",
    x_title=MONTH,
    y_title=HOURS,
    style=custom_style,
    fill=True,
    show_dots=False,
    show_y_guides=False,
    show_y_labels=False,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(table.columns) + 1,
    legend_box_size=26,
    margin=60,
    spacing=24,
    truncate_legend=-1,
    truncate_label=-1,
    interpolate="cubic",
    show_minor_x_labels=False,
    x_label_rotation=45,
    range=(-y_range, y_range),
    css=("file://style.css", "file://graph.css", "inline:.axis.x .line { opacity: 0; }"),
)

labels = table.index.strftime("%b %y").tolist()
chart.x_labels = labels
chart.x_labels_major = labels[::6]

# The first series has an empty name and the page color, so it draws as the gap
# below the stream.
chart.add("", baseline)
for genre in table.columns:
    values = table[genre].astype(object)
    chart.add(str(genre), values.where(values.notna(), None).tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
