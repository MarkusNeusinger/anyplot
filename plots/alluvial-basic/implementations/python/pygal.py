"""anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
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
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: time_point
NEXT_QUARTER = "Next quarter"  # role: extra
SOURCE_PLAN = "Plan before"  # role: category
TARGET_PLAN = "Plan after"  # role: extra
PLAN_SIZE = "Customers on plan (count)"  # role: value
CUSTOMERS = "Customers moving (count)"  # role: flow

# Data: replace this block with your own edge list, for example df = pd.read_csv("transitions.csv")
# Invented customers moving between subscription plans across four quarters.
# Each row is one band: customers on plan A in one quarter who are on plan B in the next.
quarters = ["Q1", "Q2", "Q3", "Q4"]
plans = ["Free", "Basic", "Pro", "Churned"]
customers_q1 = [520, 300, 90, 90]
# One row of shares per plan and transition: where its customers are in the next quarter
shares = [
    [[0.70, 0.18, 0.02, 0.10], [0.05, 0.72, 0.13, 0.10], [0.00, 0.06, 0.84, 0.10], [0.03, 0.02, 0.00, 0.95]],
    [[0.66, 0.22, 0.03, 0.09], [0.04, 0.70, 0.18, 0.08], [0.00, 0.05, 0.87, 0.08], [0.02, 0.03, 0.00, 0.95]],
    [[0.64, 0.24, 0.04, 0.08], [0.03, 0.72, 0.19, 0.06], [0.00, 0.04, 0.90, 0.06], [0.02, 0.02, 0.01, 0.95]],
]
rows = []
in_plan = customers_q1
for step, plan_shares in enumerate(shares):
    next_plan = [0.0] * len(plans)
    for i, plan in enumerate(plans):
        for j, target in enumerate(plans):
            moved = in_plan[i] * plan_shares[i][j]
            if moved > 0:
                rows.append((quarters[step], quarters[step + 1], plan, target, round(in_plan[i], 1), round(moved, 1)))
            next_plan[j] += moved
    in_plan = next_plan
df = pd.DataFrame(rows, columns=[QUARTER, NEXT_QUARTER, SOURCE_PLAN, TARGET_PLAN, PLAN_SIZE, CUSTOMERS])

# Plot: reads only df and the constants above
flows = df.dropna(subset=[CUSTOMERS])
flows = flows[flows[CUSTOMERS] > 0]
times = list(dict.fromkeys(flows[QUARTER].tolist() + flows[NEXT_QUARTER].tolist()))
cats = list(dict.fromkeys(flows[SOURCE_PLAN].tolist() + flows[TARGET_PLAN].tolist()))
cat_color = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(cats)}

moved = flows.groupby([QUARTER, NEXT_QUARTER, SOURCE_PLAN, TARGET_PLAN], sort=False)[CUSTOMERS].sum().to_dict()
leaving = flows.groupby([QUARTER, SOURCE_PLAN])[CUSTOMERS].sum().to_dict()
held = flows.groupby([QUARTER, SOURCE_PLAN])[PLAN_SIZE].max().to_dict()
arriving = flows.groupby([NEXT_QUARTER, TARGET_PLAN])[CUSTOMERS].sum().to_dict()
# A block holds the customers on the plan: the stated size, or the larger of those who leave and arrive
size = {
    (t, c): max(held.get((t, c), 0.0), leaving.get((t, c), 0.0), arriving.get((t, c), 0.0)) for t in times for c in cats
}

# Canvas and layout: one scale for the whole diagram, so a band is as thick at both ends as it is long
CANVAS_W, CANVAS_H = 3200, 1800
BLOCK_W = 260
BLOCK_GAP = 36
LEFT, RIGHT = 330, 330
TOP, BOTTOM = 330, 1620

shown = {t: [c for c in cats if size[(t, c)] > 0] for t in times}
scale = min((BOTTOM - TOP - BLOCK_GAP * (len(shown[t]) - 1)) / sum(size[(t, c)] for c in shown[t]) for t in times)
step_x = (CANVAS_W - LEFT - RIGHT) / (len(times) - 1)
x_center = {t: LEFT + i * step_x for i, t in enumerate(times)}

block_top = {}
for t in times:
    column_h = sum(size[(t, c)] for c in shown[t]) * scale + BLOCK_GAP * (len(shown[t]) - 1)
    y = TOP + (BOTTOM - TOP - column_h) / 2
    for c in shown[t]:
        block_top[(t, c)] = y
        y += size[(t, c)] * scale + BLOCK_GAP


def label_ink(hex_color):
    """Black or white, whichever has the higher WCAG contrast on this fill."""
    lin = [(int(hex_color[i : i + 2], 16) / 255) for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in lin]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / 0.0722 > 1.05 / (lum + 0.05) else "#FFFFFF"


# Title through pygal: the base chart draws the page, the title and the mandated style
title = "alluvial-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
)
chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title=title,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    dots_size=0,
    stroke=False,
)
chart.add("", [(0, 0)])
base_svg = chart.render().decode("utf-8")

# Bands first, so the blocks and labels sit on top of them
parts = ['<g id="alluvial-diagram" font-family="sans-serif">']
out_offset = dict(block_top)
in_offset = dict(block_top)
for t, t_next in flows[[QUARTER, NEXT_QUARTER]].drop_duplicates().itertuples(index=False):
    x0 = x_center[t] + BLOCK_W / 2
    x1 = x_center[t_next] - BLOCK_W / 2
    c0 = x0 + 0.4 * (x1 - x0)
    c1 = x0 + 0.6 * (x1 - x0)
    for source in cats:
        for target in cats:
            value = moved.get((t, t_next, source, target), 0.0)
            if value <= 0:
                continue
            band_h = value * scale
            ya, yb = out_offset[(t, source)], in_offset[(t_next, target)]
            parts.append(
                f'<path d="M {x0:.1f},{ya:.1f} C {c0:.1f},{ya:.1f} {c1:.1f},{yb:.1f} {x1:.1f},{yb:.1f} '
                f"L {x1:.1f},{yb + band_h:.1f} C {c1:.1f},{yb + band_h:.1f} {c0:.1f},{ya + band_h:.1f} "
                f'{x0:.1f},{ya + band_h:.1f} Z" fill="{cat_color[source]}" fill-opacity="0.42" stroke="none"/>'
            )
            out_offset[(t, source)] = ya + band_h
            in_offset[(t_next, target)] = yb + band_h

for t in times:
    parts.append(
        f'<text x="{x_center[t]:.1f}" y="{TOP - 50:.1f}" text-anchor="middle" font-size="56" '
        f'font-weight="bold" fill="{INK}">{t}</text>'
    )
    for c in shown[t]:
        h = size[(t, c)] * scale
        parts.append(
            f'<rect x="{x_center[t] - BLOCK_W / 2:.1f}" y="{block_top[(t, c)]:.1f}" width="{BLOCK_W}" '
            f'height="{h:.1f}" fill="{cat_color[c]}" stroke="{PAGE_BG}" stroke-width="3"/>'
        )
        parts.append(
            f'<text x="{x_center[t]:.1f}" y="{block_top[(t, c)] + h / 2:.1f}" text-anchor="middle" '
            f'dominant-baseline="central" font-size="44" font-weight="bold" fill="{label_ink(cat_color[c])}">{c}</text>'
        )

parts.append(
    f'<text x="{CANVAS_W / 2:.1f}" y="{CANVAS_H - 70}" text-anchor="middle" font-size="44" '
    f'fill="{INK_SOFT}">{CUSTOMERS}: band width is proportional to the customers who move</text>'
)
parts.append("</g>")

svg = base_svg.replace("</svg>", "\n".join(parts) + "\n</svg>")

# Save
cairosvg.svg2png(
    bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W, output_height=CANVAS_H
)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f'<!DOCTYPE html>\n<html>\n<head>\n<meta charset="utf-8">\n<title>{title}</title>\n'
        f"<style>body {{ margin: 0; background: {PAGE_BG}; }} svg {{ width: 100%; height: auto; display: block; }}</style>\n"
        f"</head>\n<body>\n{svg}\n</body>\n</html>\n"
    )
