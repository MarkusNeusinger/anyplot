"""anyplot.ai
polar-basic: Basic Polar Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint palette: first series is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
HOUR = "Hour of day"  # role: theta
TEMPERATURE = "Temperature (°C)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
np.random.seed(42)
hours = np.arange(24)
base_temp = 15 + 8 * np.sin((hours - 6) * np.pi / 12)  # peak at noon
df = pd.DataFrame({HOUR: hours, TEMPERATURE: base_temp + np.random.randn(24) * 0.5})

# Plot
# Angular labels at four regular intervals; per-hour labels would crowd the circle
label_step = max(len(df) // 4, 1)
chart_labels = [f"{int(h):02d}:00" if i % label_step == 0 else "" for i, h in enumerate(df[HOUR])]

# Style: canonical pygal sizing for the 2400x2400 canvas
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
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=4,
    opacity="0.25",
    opacity_hover="0.4",
)

chart = pygal.Radar(
    style=custom_style,
    width=2400,
    height=2400,
    title=f"{TEMPERATURE} by hour · polar-basic · python · pygal · anyplot.ai",
    show_legend=False,
    fill=True,
    dots_size=9,
    show_y_guides=True,
    inner_radius=0.1,
    margin_top=140,
)

chart.x_labels = chart_labels
chart.add(TEMPERATURE, df[TEMPERATURE].astype(float).tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
