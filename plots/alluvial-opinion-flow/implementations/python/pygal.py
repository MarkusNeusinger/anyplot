"""anyplot.ai
alluvial-opinion-flow: Opinion Flow Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import math
import os
import re
from itertools import pairwise

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Ordered Likert levels: steps of the imprint_div marks ramp, green pole (favor) to red pole (oppose), grey midpoint
LIKERT_RAMP = [(0.0, "#009E73"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#AE3030")]


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
FONT = "'DejaVu Sans', 'Segoe UI', sans-serif"
NODE_WIDTH = 130  # width of a wave column's blocks in pixels
LABEL_MIN_NET = 25  # net transfers between two categories from this size on get a count label
CANVAS_W, CANVAS_H = 3200, 1800
# One bar block in pygal's SVG: its rectangle, then the value and the x center of its column
BAR_PATTERN = re.compile(
    "".join(
        [
            r'<rect x="[\d.]+" y="([\d.]+)" rx="[\d.]+" ry="[\d.]+" width="[\d.]+" height="([\d.]+)" ',
            r'class="rect reactive tooltip-trigger" />',
            r'(<desc class="value">[^<]*</desc><desc class="x centered">([\d.]+)</desc>)',
        ]
    )
)

# Columns: set these to your table's column names
WAVE = "Wave"  # role: wave
NEXT_WAVE = "Next wave"  # role: extra
SOURCE = "Opinion in wave"  # role: source_category
TARGET = "Opinion in next wave"  # role: target_category
FLOW = "Respondents"  # role: flow_count

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# Survey scenario: renewable energy policy, 1,000 respondents tracked over four quarters.
# Each matrix row is a source opinion, each column a target opinion of the next wave.
wave_names = ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024"]
opinions = ["Strongly Favor", "Favor", "Neutral", "Oppose", "Strongly Oppose"]
transitions = [
    [[150, 25, 5, 0, 0], [45, 170, 25, 10, 0], [15, 25, 190, 40, 10], [0, 10, 15, 140, 25], [0, 0, 5, 10, 85]],
    [[180, 20, 10, 0, 0], [55, 145, 20, 10, 0], [15, 40, 140, 40, 5], [0, 15, 10, 150, 25], [0, 0, 0, 10, 110]],
    [[225, 15, 10, 0, 0], [35, 170, 15, 0, 0], [10, 45, 105, 20, 0], [0, 10, 15, 165, 20], [0, 0, 5, 15, 120]],
]
df = pd.DataFrame(
    [
        (wave_names[w], wave_names[w + 1], opinions[s], opinions[t], n)
        for w, matrix in enumerate(transitions)
        for s, row in enumerate(matrix)
        for t, n in enumerate(row)
        if n > 0
    ],
    columns=[WAVE, NEXT_WAVE, SOURCE, TARGET, FLOW],
)

# Plot
waves = list(dict.fromkeys([*df[WAVE], df[NEXT_WAVE].iloc[-1]]))
categories = list(dict.fromkeys([*df[SOURCE], *df[TARGET]]))
cat_colors = {cat: ramp_color(LIKERT_RAMP, i / max(len(categories) - 1, 1)) for i, cat in enumerate(categories)}
# Count text on each block: the ink that reads on that fill
def_light, def_dark = "#1A1A17", "#F0EFE8"
value_inks = [
    def_dark if sum(int(c[i : i + 2], 16) * w for i, w in ((1, 0.299), (3, 0.587), (5, 0.114))) < 150 else def_light
    for c in cat_colors.values()
]

# Respondents per category and wave: outgoing flows for every wave but the last, incoming for the last
outgoing = df.pivot_table(index=SOURCE, columns=WAVE, values=FLOW, aggfunc="sum").reindex(index=categories)
incoming = df.pivot_table(index=TARGET, columns=NEXT_WAVE, values=FLOW, aggfunc="sum").reindex(index=categories)
totals = pd.concat([outgoing[waves[:-1]], incoming[[waves[-1]]]], axis=1).fillna(0)

# Biggest swing between the first and the last wave, for the subtitle
swing = totals[waves[-1]] - totals[waves[0]]
swing_cat = swing.abs().idxmax()

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    opacity=".85",
    opacity_hover=".95",
    colors=tuple(cat_colors.values()),
    title_font_size=66,
    label_font_size=52,
    major_label_font_size=52,
    legend_font_size=44,
    value_colors=tuple(value_inks),
    value_font_size=34,
    value_label_font_size=34,
    stroke_width=2.5,
    font_family=FONT,
    label_font_family=FONT,
    title_font_family=FONT,
    legend_font_family=FONT,
    value_font_family=FONT,
    tooltip_font_size=28,
    tooltip_font_family=FONT,
)

# StackedBar as the node columns of the alluvial diagram
chart = pygal.StackedBar(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title="alluvial-opinion-flow · python · pygal · anyplot.ai",
    x_title="Renewable Energy Policy Survey · 1,000 Respondents Tracked Quarterly",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(categories),
    legend_box_size=24,
    show_y_guides=False,
    show_x_guides=False,
    show_y_labels=False,
    print_values=True,
    print_values_position="center",
    value_formatter=lambda x: f"{int(x)}",
    x_label_rotation=0,
    rounded_bars=5,
    margin_bottom=40,
    margin_top=150,
    js=[],
)
chart.x_labels = waves
for cat in categories:
    chart.add(cat, [{"value": int(totals.loc[cat, w]), "label": f"{cat}: {int(totals.loc[cat, w])}"} for w in waves])

# pygal draws bars only: read the bar rectangles from its SVG text and add the flows to it
svg_str = chart.render(is_unicode=True)

# Block positions: pygal writes the bars series by series, wave by wave
bar_positions = {}  # (category index, wave index) -> (y_top, y_bottom, center_x)
for k, (y, h, _tail, cx) in enumerate(BAR_PATTERN.findall(svg_str)):
    bar_positions[divmod(k, len(waves))] = (float(y), float(y) + float(h), float(cx))
all_y_top = min(top for top, _, _ in bar_positions.values())
all_y_bottom = max(bottom for _, bottom, _ in bar_positions.values())

# Narrow the bars to node columns, separated from each other by a page-colored stroke
svg_str = BAR_PATTERN.sub(
    lambda m: (
        f'<rect x="{float(m[4]) - NODE_WIDTH / 2:.2f}" y="{m[1]}" rx="5" ry="5" width="{NODE_WIDTH}" height="{m[2]}" '
        f'stroke="{PAGE_BG}" stroke-width="3" class="rect reactive tooltip-trigger" />{m[3]}'
    ),
    svg_str,
)

# Drop pygal's lone vertical axis line at the plot's left edge, and center the legend row under the chart
svg_str = re.sub(r'(<g class="axis x">)<path d="M0\.0+ 0\.0+ v[\d.]+" class="line" />', r"\1", svg_str, count=1)
svg_str = re.sub(r"translate\(30, (\d+)\)", lambda m: f"translate({CANVAS_W * 0.044:.0f}, {m[1]})", svg_str, count=1)

# Wave column panels behind the blocks, alternating tint of the ink color
layers = []
panel_padding = 25
for wave_idx in range(len(waves)):
    center_x = bar_positions[(0, wave_idx)][2]
    layers.append(
        f'<rect x="{center_x - NODE_WIDTH / 2 - panel_padding:.1f}" y="{all_y_top - panel_padding:.1f}" '
        f'width="{NODE_WIDTH + 2 * panel_padding}" height="{all_y_bottom - all_y_top + 2 * panel_padding:.1f}" '
        f'rx="8" ry="8" fill="{INK}" fill-opacity="{0.05 if wave_idx % 2 == 0 else 0.09}" />'
    )

# Flow bands: each wave pair stacks its flows down the source and target blocks in category order
pills = []
for wave_idx in range(len(waves) - 1):
    pair = df[df[WAVE] == waves[wave_idx]]
    source_cursor = {i: bar_positions[(i, wave_idx)][0] for i in range(len(categories))}
    target_cursor = {i: bar_positions[(i, wave_idx + 1)][0] for i in range(len(categories))}
    for src, tgt, count in pair.sort_values(FLOW, ascending=False)[[SOURCE, TARGET, FLOW]].itertuples(index=False):
        src_idx, tgt_idx = categories.index(src), categories.index(tgt)
        src_top, src_bottom, src_x = bar_positions[(src_idx, wave_idx)]
        tgt_top, tgt_bottom, tgt_x = bar_positions[(tgt_idx, wave_idx + 1)]
        y0_top, y1_top = source_cursor[src_idx], target_cursor[tgt_idx]
        y0_bottom = y0_top + count / totals.loc[src, waves[wave_idx]] * (src_bottom - src_top)
        y1_bottom = y1_top + count / totals.loc[tgt, waves[wave_idx + 1]] * (tgt_bottom - tgt_top)
        x0, x1 = src_x + NODE_WIDTH / 2, tgt_x - NODE_WIDTH / 2
        cx0, cx1 = x0 + 0.4 * (x1 - x0), x0 + 0.6 * (x1 - x0)

        opacity = 0.75 if src == tgt else 0.25  # stable respondents solid, changers faded
        net = count - int(pair[(pair[SOURCE] == tgt) & (pair[TARGET] == src)][FLOW].sum())  # net transfer src -> tgt

        layers.append(
            f'<path d="M {x0:.1f},{y0_top:.1f} C {cx0:.1f},{y0_top:.1f} {cx1:.1f},{y1_top:.1f} {x1:.1f},{y1_top:.1f} '
            f'L {x1:.1f},{y1_bottom:.1f} C {cx1:.1f},{y1_bottom:.1f} {cx0:.1f},{y0_bottom:.1f} {x0:.1f},{y0_bottom:.1f} Z" '
            f'fill="{cat_colors[src]}" fill-opacity="{opacity:.2f}" stroke="none" />'
        )
        if src != tgt and net >= LABEL_MIN_NET:
            mid_x, mid_y = (x0 + x1) / 2, (y0_top + y0_bottom + y1_top + y1_bottom) / 4
            pills.append(
                f'<rect x="{mid_x - 40:.1f}" y="{mid_y - 21:.1f}" width="80" height="42" rx="8" ry="8" '
                f'fill="{ELEVATED_BG}" fill-opacity="0.92" stroke="{cat_colors[src]}" stroke-width="1.5" />'
                f'<text x="{mid_x:.1f}" y="{mid_y + 11:.1f}" text-anchor="middle" font-size="34" font-weight="bold" '
                f'font-family="{FONT}" fill="{INK}">{net}</text>'
            )
        source_cursor[src_idx], target_cursor[tgt_idx] = y0_bottom, y1_bottom

# Panels, flows and count pills go into the plot group, below the first series so the blocks stay on top
first_series = '<g class="series serie-0 color-0"><g class="bars">'
svg_str = svg_str.replace(first_series, f"<g>{''.join(layers)}{''.join(pills)}</g>{first_series}", 1)

# Subtitle below the title: how to read the opacity and the biggest swing, computed from the table
subtitle = (
    f'<text x="{CANVAS_W // 2}" y="140" text-anchor="middle" font-size="36" font-style="italic" '
    f'font-family="{FONT}" fill="{INK_MUTED}">Solid = stable opinion · Faded = changed · Labels = net transfer · '
    f"Biggest shift: {swing_cat} {int(totals.loc[swing_cat, waves[0]])}→{int(totals.loc[swing_cat, waves[-1]])}</text>"
)
svg_str = svg_str.replace("</svg>", f"{subtitle}</svg>")

# Save
cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>alluvial-opinion-flow · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; padding: 20px; background: {PAGE_BG}; }}
        svg {{ width: 100%; height: auto; }}
    </style>
</head>
<body>
{svg_str}
</body>
</html>"""
    )
