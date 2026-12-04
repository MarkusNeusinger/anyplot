"""anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BAND_SHARE = 0.4  # how strongly a band shows its source color over the page (translucency)
BLOCK_LABEL_INK = "#1A1A17"  # dark text on the Imprint blocks, identical in both themes

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: time_point
NEXT_QUARTER = "Next quarter"  # role: extra
FROM_PLAN = "From plan"  # role: category
TO_PLAN = "To plan"  # role: extra
CUSTOMERS = "Customers (thousands)"  # role: flow
PLAN_SIZE = "Plan size (thousands)"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
quarters = ["Q1", "Q2", "Q3", "Q4"]
plans = ["Free", "Basic", "Pro", "Churned"]
start = {"Free": 30.0, "Basic": 28.0, "Pro": 18.0, "Churned": 6.0}
# Share of each plan's customers that moves to each plan in the next quarter
moves = [
    {
        "Free": {"Free": 0.70, "Basic": 0.18, "Pro": 0.04, "Churned": 0.08},
        "Basic": {"Free": 0.04, "Basic": 0.74, "Pro": 0.12, "Churned": 0.10},
        "Pro": {"Free": 0.01, "Basic": 0.05, "Pro": 0.86, "Churned": 0.08},
        "Churned": {"Churned": 1.0},
    },
    {
        "Free": {"Free": 0.66, "Basic": 0.22, "Pro": 0.05, "Churned": 0.07},
        "Basic": {"Free": 0.03, "Basic": 0.72, "Pro": 0.15, "Churned": 0.10},
        "Pro": {"Free": 0.01, "Basic": 0.04, "Pro": 0.87, "Churned": 0.08},
        "Churned": {"Churned": 1.0},
    },
    {
        "Free": {"Free": 0.62, "Basic": 0.25, "Pro": 0.06, "Churned": 0.07},
        "Basic": {"Free": 0.02, "Basic": 0.70, "Pro": 0.18, "Churned": 0.10},
        "Pro": {"Free": 0.00, "Basic": 0.03, "Pro": 0.90, "Churned": 0.07},
        "Churned": {"Churned": 1.0},
    },
]
rows = []
counts = dict(start)
for step, shares in enumerate(moves):
    after = dict.fromkeys(plans, 0.0)
    for source in plans:
        for target, share in shares[source].items():
            if share > 0:
                flow = round(counts[source] * share, 2)
                rows.append((quarters[step], quarters[step + 1], source, target, flow, round(counts[source], 2)))
                after[target] += counts[source] * share
    counts = after
df = pd.DataFrame(rows, columns=[QUARTER, NEXT_QUARTER, FROM_PLAN, TO_PLAN, CUSTOMERS, PLAN_SIZE])

# Plot: reads only df and the constants above
stages = list(dict.fromkeys(df[QUARTER])) + [df[NEXT_QUARTER].iloc[-1]]
plan_order = list(dict.fromkeys(df[FROM_PLAN]))
colors = {plan: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, plan in enumerate(plan_order)}


def blend(hex_color):
    """The source color mixed with the page color, so a band reads as a translucent wash."""
    mixed = (
        round(int(hex_color[i : i + 2], 16) * BAND_SHARE + int(PAGE_BG[i : i + 2], 16) * (1 - BAND_SHARE))
        for i in (1, 3, 5)
    )
    return "#" + "".join(f"{v:02X}" for v in mixed)


# Block sizes come from the flows: what leaves a plan, and at the last stage what arrives
leaving = df.groupby([QUARTER, FROM_PLAN], sort=False)[PLAN_SIZE].first()
arriving = df[df[QUARTER] == stages[-2]].groupby(TO_PLAN, sort=False)[CUSTOMERS].sum()
size = {(s, p): leaving.get((s, p), 0.0) for s in stages[:-1] for p in plan_order}
size.update({(stages[-1], p): arriving.get(p, 0.0) for p in plan_order})
total = sum(size[(stages[0], p)] for p in plan_order)

# Blocks stack top-down in plan order: each block spans [bottom, top] on the y scale
block_top, block_bottom = {}, {}
for s in stages:
    edge = total
    for p in plan_order:
        block_top[(s, p)] = edge
        edge -= size[(s, p)]
        block_bottom[(s, p)] = edge

chart_width, chart_height = 3200, 1800
margin_side = 60
x_pad = 0.42
plot_px = chart_width - 2 * margin_side - 230  # the rest is taken by the y labels and title
unit_px = plot_px / (len(stages) - 1 + 2 * x_pad)  # pixels per column step on x
block_px = 300
half_block = block_px / 2 / unit_px
slice_px = max(8, len(df) / 4)  # marks are vertical slices this many pixels apart; coarser with more flows to stay fast
band_slices = round((1 - 2 * half_block) * unit_px / slice_px)
block_slices = round(block_px / slice_px)
value_px = 52  # block label size
y_unit_px = (chart_height - 390) / total  # pixels per customer unit on y (title, ticks and axis title take 390)

# One series per band (blended source color), then one per block on top
series, series_colors, bands, labels = [], [], [], []
for k, quarter in enumerate(stages[:-1]):
    step = df[df[QUARTER] == quarter]
    out_used, in_used = {}, {}
    for source in plan_order:
        for target in plan_order:
            flow = step[(step[FROM_PLAN] == source) & (step[TO_PLAN] == target)][CUSTOMERS].sum()
            if flow <= 0:
                continue
            a_top = block_top[(quarter, source)] - out_used.get(source, 0.0)
            out_used[source] = out_used.get(source, 0.0) + flow
            b_top = block_top[(stages[k + 1], target)] - in_used.get(target, 0.0)
            in_used[target] = in_used.get(target, 0.0) + flow
            points = []
            for j in range(band_slices):
                t = (j + 0.5) / band_slices
                ease = t * t * (3 - 2 * t)
                top = a_top + (b_top - a_top) * ease
                x = k + half_block + t * (1 - 2 * half_block)
                points += [(x, top), (x, top - flow), None]
            bands.append((flow, f"{source} → {target} ({quarter})", points, blend(colors[source])))
# Widest bands first, so the thin ones stay visible on top of them
for _, name, points, band_color in sorted(bands, key=lambda band: -band[0]):
    series.append((name, points))
    series_colors.append(band_color)
for k, stage in enumerate(stages):
    for plan in plan_order:
        mid = (block_top[(stage, plan)] + block_bottom[(stage, plan)]) / 2
        # pygal prints a value left-aligned, one font size right of and below its point: offset the point
        text_px = value_px * 0.6 * len(str(plan))
        labels.append(
            (
                f"{plan} label ({stage})",
                [
                    {
                        "value": (k - (value_px + text_px / 2) / unit_px, mid + value_px * 0.95 / y_unit_px),
                        "formatter": lambda _, plan=plan: plan,
                    }
                ],
            )
        )
        # a zigzag of vertical strokes fills the block
        points = []
        for j in range(block_slices):
            x = k - half_block + (j + 0.5) / block_slices * 2 * half_block
            points += [(x, block_top[(stage, plan)]), (x, block_bottom[(stage, plan)])]
        series.append((f"{plan} ({stage})", points))
        series_colors.append(colors[plan])
# Labels last, on top of the blocks
for name, points in labels:
    series.append((name, points))
    series_colors.append(PAGE_BG)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(series_colors),
    title_font_size=66,
    label_font_size=52,
    major_label_font_size=52,
    value_font_size=value_px,
    value_colors=tuple(INK if i < len(bands) else BLOCK_LABEL_INK for i in range(len(series))),
    stroke_width=slice_px * 1.3,
    stroke_width_hover=slice_px * 1.3,
    stroke_opacity="1",
    stroke_opacity_hover="1",
)

chart = pygal.XY(
    width=chart_width,
    height=chart_height,
    style=custom_style,
    title="alluvial-basic · python · pygal · anyplot.ai",
    x_title=QUARTER,
    y_title=CUSTOMERS,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    dots_size=0,
    range=(0, total),
    xrange=(-x_pad, len(stages) - 1 + x_pad),
    margin=margin_side,
    print_values=True,
    x_labels=list(range(len(stages))),
    x_value_formatter=lambda v: stages[int(round(v))],
    value_formatter=lambda v: f"{v:g}",
    truncate_label=-1,
)
for name, points in series:
    # the series formatter blanks every value; only the label point carries its own formatter
    chart.add(name, points, stroke_style={"linecap": "butt"}, formatter=lambda v: "")

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
