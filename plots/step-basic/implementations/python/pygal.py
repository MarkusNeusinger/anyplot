""" anyplot.ai
step-basic: Basic Step Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os
import sys


# Pop script dir so this file (pygal.py) doesn't shadow the installed pygal package
_script_dir = sys.path.pop(0)
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SALES = "Cumulative Sales ($K)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        SALES: [45, 92, 128, 165, 198, 256, 312, 378, 425, 489, 562, 635],
    }
)

# Plot: reads only df and the constants above
months = df[MONTH].astype(str).tolist()
values = df[SALES].tolist()
n = len(values)

# Post step: each value holds from its x until the next one. pygal has no step type, so the
# XY series carries the corners: (i, previous value) -> (i, value) -> (i + 1, value).
# Corner nodes get radius 0; only the real data points draw a dot.
step_data = []
for i, (month, val) in enumerate(zip(months, values, strict=True)):
    if i > 0:
        step_data.append({"value": (i, values[i - 1]), "node": {"r": 0}})
    step_data.append({"value": (i, val), "label": f"{month}: {val:g}"})
    if i < n - 1:
        step_data.append({"value": (i + 1, val), "node": {"r": 0}})

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=50,
    major_label_font_size=50,
    legend_font_size=44,
    value_font_size=40,
    stroke_width=3,
    opacity="0.9",
    opacity_hover="1",
)

# Style
chart = pygal.XY(
    width=3200,
    height=1800,
    title="step-basic · python · pygal · anyplot.ai",
    x_title=MONTH,
    y_title=SALES,
    style=custom_style,
    show_dots=True,
    dots_size=10,
    stroke_style={"width": 6},
    show_y_guides=True,
    show_x_guides=False,
    show_legend=False,
    fill=False,
    margin=80,
    range=(0, max(values) * 1.1),
    x_value_formatter=lambda x: months[round(x)] if 0 <= round(x) < n else "",
)
chart.x_labels = list(range(n))
chart.add(SALES, step_data)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
