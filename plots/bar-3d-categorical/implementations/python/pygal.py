"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Created: 2026-05-15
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

# Imprint palette: all eight positions, one per treatment in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
VARIETY = "Crop variety"  # role: x_category
TREATMENT = "Fertilizer treatment"  # role: y_category
YIELD = "Yield (kg / hectare)"  # role: value

# Data: crop yield across five wheat varieties and four fertilizer treatments
varieties = ["Aster", "Borealis", "Crocus", "Delphi", "Ember"]
yields = {
    "Control": [2850, 3120, 2640, 3380, 2970],
    "Nitrogen+": [3540, 3820, 3290, 4050, 3650],
    "Phosphorus+": [3180, 3460, 2980, 3720, 3310],
    "NPK Blend": [3920, 4210, 3680, 4480, 4020],
}
df = pd.DataFrame(
    [
        {VARIETY: variety, TREATMENT: treatment, YIELD: value}
        for treatment, values in yields.items()
        for variety, value in zip(varieties, values, strict=True)
    ]
)

# Plot
table = df.pivot_table(index=VARIETY, columns=TREATMENT, values=YIELD, sort=False)

title = "Crop Yield by Variety & Treatment ·bar-3d-categorical · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.Bar(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title=VARIETY,
    y_title=YIELD,
    show_legend=True,
    show_y_guides=True,
    show_x_guides=False,
    margin=40,
)

chart.x_labels = table.index.tolist()
for treatment in table.columns:
    chart.add(str(treatment), table[treatment].tolist())

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
