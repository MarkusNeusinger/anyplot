""" anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: pygal 3.1.3 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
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

# Data: replace this block with your own table, for example df = pd.read_csv("streams.csv")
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
# peak-to-trough swing sits in the center, calmer genres nested outward on
# alternating sides, which minimizes the stream's overall wiggle.
swing = (table.max() - table.min()).sort_values(ascending=False)
ordered = []
for i, genre in enumerate(swing.index):
    if i % 2 == 0:
        ordered.append(genre)
    else:
        ordered.insert(0, genre)
table = table[ordered]

# Silhouette baseline: an invisible first series at -total/2 centers the stack on y=0
total = table.sum(axis=1)
baseline = (-total / 2).tolist()
y_range = total.max() / 2 * 1.12

x_labels = table.index.strftime("%b %y").tolist()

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
    opacity=1.0,
    opacity_hover=1.0,
)

# The offset baseline has no value of its own, so the y axis shows no ticks or
# grid. pygal draws a solid x major line at the first tick; the inline CSS removes it.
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
    legend_at_bottom_columns=len(ordered) + 1,
    legend_box_size=26,
    margin=60,
    spacing=24,
    truncate_legend=-1,
    truncate_label=-1,
    interpolate="cubic",
    show_minor_x_labels=False,
    x_label_rotation=0,
    range=(-y_range, y_range),
    css=("file://style.css", "file://graph.css", "inline:.axis.x .line { opacity: 0; }"),
)

chart.x_labels = x_labels
chart.x_labels_major = x_labels[::6]

chart.add("", baseline)
for genre in ordered:
    chart.add(str(genre), table[genre].astype(object).where(table[genre].notna(), None).tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
