"""anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
WEEKEND_FILL = INK  # subtle non-working-day band
SCOPE_COLOR = "#C475FD"  # Imprint violet — scope-change annotation

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_NEUTRAL = INK  # reference lines / baseline (theme-adaptive)

title = "burndown-sprint · python · pygal · anyplot.ai"

# Columns: set these to your table's column names
DAY = "Sprint Day"  # role: day
REMAINING = "Remaining Story Points"  # role: remaining
IDEAL = "Ideal Story Points"  # role: ideal
SCOPE_CHANGE = "Scope Change (pts)"  # role: scope_change
WEEKEND = "Weekend"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv")
# 2-week sprint: 40 points over 10 working days, a +8 point scope addition on Wed*
remaining = [40, 36, 30, 32, 27, 22, 22, 22, 16, 10, 5, 2, 0]
steps = len(remaining) - 1
df = pd.DataFrame(
    {
        DAY: ["Start", "Mon", "Tue", "Wed*", "Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri"],
        REMAINING: remaining,
        # one straight line from the committed scope at the start to zero on the last day
        IDEAL: [remaining[0] * (1 - i / steps) for i in range(steps + 1)],
        SCOPE_CHANGE: [0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        WEEKEND: [False, False, False, False, False, False, True, True, False, False, False, False, False],
    }
)

# Plot: reads only df and the constants above
weekend_idx = df.index[df[WEEKEND]].tolist()
scope_idx = df.index[df[SCOPE_CHANGE] != 0].tolist()
scope_label = f"Scope +{df[SCOPE_CHANGE].max():g} pts"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=[IMPRINT_PALETTE[0], ANYPLOT_NEUTRAL],
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=4,
    stroke_opacity="1",
)

weekend_names = " / ".join(df.loc[weekend_idx, DAY])
chart = pygal.Line(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"{DAY}  (* = {scope_label.lower()}  |  {weekend_names} = weekend)",
    y_title=REMAINING,
    show_x_guides=False,
    show_y_guides=True,
    show_dots=True,
    dots_size=8,
    stroke=True,
    x_label_rotation=0,
    range=(0, df[[REMAINING, IDEAL]].to_numpy().max() * 1.05),
)

chart.x_labels = df[DAY].tolist()
actual_points = [
    {"value": float(row[REMAINING]), "label": f"{row[DAY]}: {row[REMAINING]:g} pts remaining"}
    for _, row in df.iterrows()
]
chart.add("Actual", actual_points, stroke_style={"width": 5})
chart.add(
    "Ideal", df[IDEAL].tolist(), stroke_style={"width": 3, "dasharray": "8, 6"}, formatter=lambda v: f"{v:.1f} pts"
)

# Render to SVG, then add the weekend band and the scope-change marker on top of pygal's drawing
svg_str = chart.render().decode("utf-8")

# x positions of the data points (plot-group local space), one per row of df
cx_vals = sorted(
    {int(round(float(m.group(1)))) for m in re.finditer(r"<circle\b[^>]+\bcx=[\"']([^\"']+)[\"']", svg_str)}
)
cy_vals = [float(m.group(1)) for m in re.finditer(r"<circle\b[^>]+\bcy=[\"']([^\"']+)[\"']", svg_str)]
plot_height = int(round(max(cy_vals)))  # the zero line: overlays stop at the x axis
step = cx_vals[1] - cx_vals[0]

overlays = []
if weekend_idx:
    wx_left = cx_vals[weekend_idx[0]] - step // 2
    wx_right = cx_vals[weekend_idx[-1]] + step // 2
    overlays.append(
        f'<rect x="{wx_left}" y="0" width="{wx_right - wx_left}" '
        f'height="{plot_height}" fill="{WEEKEND_FILL}" fill-opacity="0.12" stroke="none"/>'
    )
for i in scope_idx:
    sx = cx_vals[i]
    overlays.append(
        f'<line x1="{sx}" y1="0" x2="{sx}" y2="{plot_height}" '
        f'stroke="{SCOPE_COLOR}" stroke-width="4" stroke-dasharray="14,7" opacity="0.85"/>'
    )
    overlays.append(
        f'<text x="{sx + 14}" y="54" fill="{INK}" '
        f'font-family="sans-serif" font-size="38" font-weight="600">'
        f"{scope_label}</text>"
    )

# Reading aid: free area above the ideal line at the right, free area below it at the left
y_top = df[[REMAINING, IDEAL]].to_numpy().max() * 1.05
behind_y = int(plot_height * (1 - df[IDEAL].iloc[0] * 0.7 / y_top))
ahead_y = int(plot_height * (1 - df[IDEAL].iloc[0] * 0.2 / y_top))
overlays.append(
    f'<text x="{cx_vals[-1] - step // 8}" y="{behind_y}" text-anchor="end" fill="{INK}" '
    f'font-family="sans-serif" font-size="42">behind schedule</text>'
)
overlays.append(
    f'<text x="{cx_vals[0] + step // 4}" y="{ahead_y}" fill="{INK}" '
    f'font-family="sans-serif" font-size="42">ahead of schedule</text>'
)

# Insert inside the plot group, immediately before the first data series
pos = svg_str.find('<g class="series ')
svg_str = svg_str[:pos] + "\n".join(overlays) + "\n" + svg_str[pos:]

output_bytes = svg_str.encode("utf-8")
cairosvg.svg2png(bytestring=output_bytes, write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(output_bytes)
