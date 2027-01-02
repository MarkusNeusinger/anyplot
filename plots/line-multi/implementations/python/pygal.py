"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
LINES = ["Electronics", "Clothing", "Home Goods", "Sports"]  # role: y
SALES_LABEL = "Sales (thousands USD)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        LINES[0]: [45, 52, 48, 61, 55, 67, 72, 78, 69, 85, 92, 110],
        LINES[1]: [38, 42, 51, 48, 55, 62, 58, 65, 71, 68, 75, 88],
        LINES[2]: [28, 31, 35, 38, 42, 45, 48, 52, 49, 55, 62, 72],
        LINES[3]: [22, 25, 32, 45, 58, 65, 72, 68, 55, 42, 35, 28],
    }
)

# Plot: reads only df and the constants above

# Line weights at 3200 px: the lead series is thicker, the rest share one weight.
# Dash patterns are (dash, gap, ...) lengths in px; butt caps keep the gaps open at this width.
LEAD_WIDTH = 11
LINE_WIDTH = 9
DOT_RADIUS = 12.5
GUIDE_WIDTH = 2
SWATCH_LENGTH = 76  # the outline of a key adds half a line width at each end: about 85 px in all
SWATCH_BOX = 100  # room pygal reserves for a key, so the series name stays clear of it
DASHES = [None, "36, 18", "22, 12", "30, 14, 9, 14"]  # one entry per series; None = solid
DASHES = [DASHES[i % len(DASHES)] for i in range(len(LINES))]

# Custom style with theme-adaptive colors
# Sizing per prompts/library/pygal.md "Sizing + Theme for 3200x1800 px"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family='"Helvetica Neue", Helvetica, Arial, "DejaVu Sans", sans-serif',
    title_font_size=66,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=LINE_WIDTH,
    stroke_opacity="1",
    stroke_opacity_hover="1",
    opacity="1",
    opacity_hover="1",
    dot_opacity="1",
)


def swatch_rule(i, dash):
    """Style rule that turns legend key i into a line sample with its series' weight and dash."""
    width = LEAD_WIDTH if i == 0 else LINE_WIDTH
    rule = f".legends .legend:nth-child({i + 1}) rect {{ stroke-width: {width}px; "
    if dash:
        parts = [float(x) for x in dash.split(",")]
        period, first = sum(parts), parts[0]
        # centre a dash on the middle of the key's outline, so the way back matches the way out
        rule += f"stroke-dasharray: {dash}; stroke-dashoffset: {(first / 2 - SWATCH_LENGTH) % period:.1f}px; "
    return rule + "}"


# A key is a flat rectangle whose outline runs out along the top and back along the bottom;
# its height is not 0 because a zero-height rectangle is not drawn


# Style rules (they work in the PNG and in the HTML): open line ends, thin quiet guides,
# and legend keys drawn as line samples with the weight and dash of their series
STYLE_RULES = " ".join(
    [
        ".line-graph .series path.line { stroke-linecap: butt; stroke-linejoin: round; }",
        f".axis .guide.line {{ stroke-width: {GUIDE_WIDTH}px; stroke-opacity: 0.55; }}",
        f".legends .legend rect {{ width: {SWATCH_LENGTH}px; height: 0.01px; fill: none; "
        f"transform: translate({LEAD_WIDTH // 2}px, {SWATCH_BOX // 2}px); }}",
        *[swatch_rule(i, dash) for i, dash in enumerate(DASHES)],
    ]
)

# Create chart
chart = pygal.Line(
    width=3200,
    height=1800,
    title="line-multi · python · pygal · anyplot.ai",
    x_title=MONTH,
    y_title=SALES_LABEL,
    style=custom_style,
    # Hermite/cardinal interpolation passes through every monthly value
    # exactly (unlike smoothing) while replacing the plain polyline with a
    # gently curved one.
    interpolate="hermite",
    interpolation_parameters={"type": "cardinal", "c": 0.25},
    interpolation_precision=250,
    show_dots=True,
    dots_size=DOT_RADIUS,
    show_legend=True,
    legend_box_size=SWATCH_BOX,
    legend_at_bottom=False,
    x_label_rotation=0,
    show_y_guides=True,
    show_x_guides=False,
    margin_top=140,
    margin_bottom=90,
    margin_left=100,
    margin_right=40,
    spacing=24,
    css=["file://style.css", "file://graph.css", f"inline:{STYLE_RULES}"],
)

# Add data series: the first line leads with a thicker solid stroke; the others use
# distinct dash patterns as a redundant cue to color.
chart.x_labels = df[MONTH].tolist()
for i, line in enumerate(LINES):
    stroke = {"width": LEAD_WIDTH if i == 0 else LINE_WIDTH}
    if DASHES[i]:
        stroke["dasharray"] = DASHES[i]
    chart.add(str(line), df[line].tolist(), stroke_style=stroke, dots_size=DOT_RADIUS)

# Save as PNG and HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
