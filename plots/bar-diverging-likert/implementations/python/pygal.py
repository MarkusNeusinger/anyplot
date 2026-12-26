"""anyplot.ai
bar-diverging-likert: Likert Scale Diverging Bar Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import importlib.util
import os
import re
import sys

import cairosvg
import pandas as pd


# Prevent self-import: this file is named pygal.py, so import the installed package explicitly
_spec = importlib.util.find_spec("pygal")
if _spec and _spec.origin != __file__:
    import pygal
    from pygal.style import Style
else:
    _cwd = os.getcwd()
    sys.path = [p for p in sys.path if os.path.abspath(p) != _cwd]
    try:
        import pygal
        from pygal.style import Style
    finally:
        sys.path.insert(0, _cwd)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order); the diverging Likert scale uses the semantic red and blue anchors
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def lerp_hex(c0, c1, t):
    r0, g0, b0 = (int(c0[i : i + 2], 16) for i in (1, 3, 5))
    r1, g1, b1 = (int(c1[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in ((r0, r1), (g0, g1), (b0, b1)))


# Five even steps of the imprint_div marks ramp (positions 0, 0.25, 0.5, 0.75, 1) with the theme's midpoint
NEUTRAL_GREY = "#6B6A63" if THEME == "light" else "#686762"
SD_COLOR = IMPRINT_PALETTE[4]
D_COLOR = lerp_hex(SD_COLOR, NEUTRAL_GREY, 0.5)
N_COLOR = NEUTRAL_GREY
A_COLOR = lerp_hex(NEUTRAL_GREY, IMPRINT_PALETTE[2], 0.5)
SA_COLOR = IMPRINT_PALETTE[2]


# Column constants
QUESTION = "Survey question"  # role: question
STRONGLY_DISAGREE = "Strongly Disagree"  # role: strongly_disagree
DISAGREE = "Disagree"  # role: disagree
NEUTRAL = "Neutral"  # role: neutral
AGREE = "Agree"  # role: agree
STRONGLY_AGREE = "Strongly Agree"  # role: strongly_agree


# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# Employee engagement survey: 8 questions, 5-point Likert scale, response percentages per question
df = pd.DataFrame(
    {
        QUESTION: [
            "I feel valued at work",
            "My manager provides clear direction",
            "I have opportunities for growth",
            "Work-life balance is supported",
            "I receive fair compensation",
            "Team collaboration is effective",
            "Company vision is inspiring",
            "My contributions are recognized",
        ],
        STRONGLY_DISAGREE: [5, 8, 12, 6, 22, 3, 18, 7],
        DISAGREE: [10, 15, 22, 12, 30, 7, 28, 14],
        NEUTRAL: [15, 20, 18, 22, 18, 10, 22, 16],
        AGREE: [40, 35, 30, 38, 20, 42, 22, 38],
        STRONGLY_AGREE: [30, 22, 18, 22, 10, 38, 10, 25],
    }
)


# Plot
# Sort ascending by net agreement (most positive renders at top in a horizontal chart)
net = df[[AGREE, STRONGLY_AGREE]].sum(axis=1) - df[[STRONGLY_DISAGREE, DISAGREE]].sum(axis=1)
df = df.loc[net.sort_values(kind="stable").index]

# Title scaled for length (long mandated title)
title = "Employee Engagement Survey · bar-diverging-likert · python · pygal · anyplot.ai"
n = len(title)
title_font_size = max(44, round(66 * 67 / n)) if n > 67 else 66

# Colors in series-addition order: N_left, D, SD, N_right, A, SA
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(N_COLOR, D_COLOR, SD_COLOR, N_COLOR, A_COLOR, SA_COLOR),
    title_font_size=title_font_size,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=36,
    tooltip_font_size=40,
    stroke_width=2.5,
    opacity=1,
    opacity_hover=1,
)

# Printed numbers are pygal point labels (light ink on the fills); they never take the pointer, so the hover box
# of the segment underneath stays reachable, and the box itself never blocks the segments around it
chart_css = [
    "file://style.css",
    "file://graph.css",
    "inline:.text-overlay text.label { fill: #F0EFE8 !important; text-anchor: middle; pointer-events: none; }",
    "inline:.tooltip-overlay, .tooltip { pointer-events: none; }",
    f"inline:.tooltip .value, .tooltip .legend, .tooltip .x_label, .tooltip .label {{ fill: {INK} !important; }}",
    "inline:.tooltip .value { font-size: 44px; }",
    "inline:.tooltip .legend, .tooltip .x_label { font-size: 38px; }",
]

# Value axis: a label at every step of its range, 0% at the center line
ticks = list(range(-60, 81, 10))

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    css=chart_css,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=6,
    show_x_guides=False,
    show_y_guides=False,
    print_values=False,
    print_labels=True,
    legend_box_size=36,
    x_title="Response Percentage (%)",
    y_labels=[{"value": t, "label": f"{abs(t)}%"} for t in ticks],
    margin=50,
    spacing=15,
    truncate_label=-1,
    truncate_legend=-1,
)


def points(values, sign, scale, show):
    """Bar values carrying the printed number; the hover box reads the full share through the series formatter."""
    return [{"value": sign * v * scale, "label": f"{v:.0f}%" if show and v >= 8 else None} for v in values]


def share(scale):
    return lambda x: f"{abs(x) / scale:.0f}%"


# Add series in stacking order (center outward); every segment has a hover box with level, question and full share.
# Both neutral halves carry the title Neutral; the right half's legend entry is dropped below, so Neutral is named once.
chart.add(NEUTRAL, points(df[NEUTRAL], -1, 0.5, False), formatter=share(0.5))
chart.add(DISAGREE, points(df[DISAGREE], -1, 1, True), formatter=share(1))
chart.add(STRONGLY_DISAGREE, points(df[STRONGLY_DISAGREE], -1, 1, True), formatter=share(1))
chart.add(NEUTRAL, points(df[NEUTRAL], 1, 0.5, True), formatter=share(0.5))
chart.add(AGREE, points(df[AGREE], 1, 1, True), formatter=share(1))
chart.add(STRONGLY_AGREE, points(df[STRONGLY_AGREE], 1, 1, True), formatter=share(1))

chart.x_labels = df[QUESTION].tolist()


# SVG post-processing: remove residual guide lines and reorder legend to SD, D, N, A, SA
svg_content = chart.render().decode("utf-8")

svg_content = re.sub(r'<path [^>]*class="(?:major )?(?:axis major )?guide line"[^/]*/>', "", svg_content)

# Drop the legend entry of the right neutral half so Neutral appears once
second_neutral = re.search(r'<g id="activate-serie-3".*?</g>', svg_content)
if second_neutral is not None:
    svg_content = svg_content.replace(second_neutral.group(0), "")

# Re-flow the legend entries left to right as SD | D | N | A | SA, spaced by label length
char_width, swatch, gap = 27, 54, 90
cursor = 0.0
for serie, label in ((2, STRONGLY_DISAGREE), (1, DISAGREE), (0, NEUTRAL), (4, AGREE), (5, STRONGLY_AGREE)):
    entry = re.search(rf'<g id="activate-serie-{serie}".*?</g>', svg_content)
    if entry is None:
        continue
    moved = re.sub(r'(<rect x=")[\d.]+', rf"\g<1>{cursor}", entry.group(0))
    moved = re.sub(r'(<text x=")[\d.]+', rf"\g<1>{cursor + 36 + 14}", moved)
    svg_content = svg_content.replace(entry.group(0), moved)
    cursor += swatch + len(label) * char_width + gap


# Save
cairosvg.svg2png(bytestring=svg_content.encode("utf-8"), write_to=f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_content)
