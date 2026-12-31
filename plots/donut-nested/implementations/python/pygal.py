"""anyplot.ai
donut-nested: Nested Donut Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import math
import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


def lerp_hex(c0, c1, t):
    """Interpolate between two hex colors (see default-style-guide.md continuous-data lerp)."""
    r0, g0, b0 = (int(c0[i : i + 2], 16) for i in (1, 3, 5))
    r1, g1, b1 = (int(c1[i : i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(round(a + (b - a) * t)) for a, b in ((r0, r1), (g0, g1), (b0, b1)))
    return f"#{r:02X}{g:02X}{b:02X}"


def luminance(color):
    """Relative luminance (WCAG) of a hex color."""
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ink_on(fill):
    """Dark or light ink, whichever has the higher contrast on the given fill."""
    dark, light = "#1A1A17", "#F0EFE8"
    lum = luminance(fill)
    dark_contrast = (lum + 0.05) / (luminance(dark) + 0.05)
    light_contrast = (luminance(light) + 0.05) / (lum + 0.05)
    return dark if dark_contrast >= light_contrast else light


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
TINT_TARGET = "#FFFDF6"  # same in both themes so child colors do not change with the page
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, canonical order; one hue family per
# department (abstract organizational units, no semantic color cue).
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABELED_RANKS = 2  # the largest categories per department are labeled on the ring, the rest go to the callout legend

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
CATEGORY = "Expense category"  # role: level_2
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Annual budget by department (inner ring) and expense category (outer ring).
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering"] * 4 + ["Marketing"] * 4 + ["Operations"] * 4 + ["Sales"] * 4,
        CATEGORY: [
            "Salaries",
            "Cloud Infrastructure",
            "Software Licenses",
            "R&D Equipment",
            "Digital Advertising",
            "Events & Trade Shows",
            "Content Production",
            "Marketing Analytics",
            "Facilities",
            "Logistics",
            "Equipment Maintenance",
            "Safety & Compliance",
            "Commissions",
            "Travel",
            "CRM Tools",
            "Sales Training",
        ],
        BUDGET: [850, 220, 90, 140, 280, 150, 90, 60, 260, 150, 80, 50, 380, 120, 60, 40],
    }
)

# Plot: reads only df and the constants above
# Each department's categories get a shared hue tinted toward the elevated
# surface color, lightest-first by descending value — consistent color
# families per parent, varying lightness for children (spec requirement).
# Cap at 0.60 (not 0.75) so even the lightest tint keeps enough contrast
# against the page background to stay legible in its own legend swatch.
TINT_STEPS = (0.28, 0.42, 0.52, 0.60)  # tint of the 1st, 2nd, ... largest category; the last repeats

# Only the largest categories per department (LABELED_RANKS) are labeled directly on
# the ring; the others are "smaller" and are surfaced via a callout legend
# below the chart instead (spec: "labels on larger segments, legend for
# smaller ones"). pygal's own per-slice text draw silently drops any slice
# whose angle is < 0.3 rad, which is what dropped 9/16 child labels before —
# so this script never asks pygal to draw slice text at all (print_values /
# print_labels are both off) and places every label itself from the exact
# angles it computes, which guarantees every department total and every
# larger-category label is drawn, with no dependency on that cutoff.
# Plot — pygal's Pie renders a native two-level "dual" donut when a series
# carries multiple values: each department becomes a full inner wedge, and
# its categories become a thin outer ring aligned to the same angular span.
title = "donut-nested · python · pygal · anyplot.ai"
title_font_size = round(66 * min(1.0, 67 / len(title)))

CANVAS = 2400
BASE_MARGIN = 90
# Extra bottom margin reserved for the manual "smaller categories" callout
# legend: one column per department, one row per unlabeled category.
departments = [
    (department, group.sort_values(BUDGET, ascending=False)) for department, group in df.groupby(DEPARTMENT, sort=False)
]
CALLOUT_ROWS = max(1, max(len(group) - LABELED_RANKS for _, group in departments))
CALLOUT_ROW_HEIGHT = 135
CALLOUT_TOP_PAD = 50
CALLOUT_HEIGHT = CALLOUT_TOP_PAD + CALLOUT_ROWS * CALLOUT_ROW_HEIGHT

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_font_size,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=44,  # hover boxes use the legend's type size
    stroke_width=2.5,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.Pie(
    width=CANVAS,
    height=CANVAS,
    style=custom_style,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(departments),
    print_values=False,
    print_labels=False,
    margin=BASE_MARGIN,
    margin_bottom=BASE_MARGIN + CALLOUT_HEIGHT,
    css=[
        "file://style.css",
        "file://graph.css",
        # Department, category and amount lines of a hover box all at the legend's size
        "inline:.tooltip .legend, .tooltip .label, .tooltip .x_label, .tooltip .value { font-size: 1em !important; }",
    ],
)

for i, (department, group) in enumerate(departments):
    base = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    values = [
        {
            "value": amount,
            "label": category,
            "color": lerp_hex(base, TINT_TARGET, TINT_STEPS[min(rank, len(TINT_STEPS) - 1)]),
        }
        for rank, (category, amount) in enumerate(zip(group[CATEGORY], group[BUDGET], strict=True))
    ]
    # Hover box: department (series title), category (label) and amount; the
    # formatter also gives the department's own wedge its total, e.g. "$1300K"
    chart.add(department, values, formatter=lambda amount: f"${amount:g}K")

# Save — pygal has no native donut hole for the inner ring of a dual pie, and
# its own slice-label placement silently skips any slice whose angle is
# < 0.3 rad (the actual root cause of last review's missing child labels).
# So every piece of on-chart text is authored here instead, from the exact
# same start-angle/radius math pygal's Pie graph uses internally (see
# pygal/graph/pie.py Pie.slice + pygal/util.py coord_project), applied to
# the data in df — never scraped from already-rendered text.
svg_markup = chart.render().decode("utf-8")

# Pie.slice centers the pie in the plot area left after the title and legend,
# so the center and radius are measured from the render. The inner ring's wedge
# path ends on the true center: 'M<pt0> A<radius> ... <pt1> L<center> A0 ... z'.
# With a single department pygal draws a plain pie, whose slices have that shape.
wedge_path = r'<path d="M[\d.]+ [\d.]+ A([\d.]+) [\d.]+ 0 \d \d [\d.]+ [\d.]+ L([\d.]+) ([\d.]+)'
center_match = re.search(r'class="big_slice"[^>]*>' + wedge_path, svg_markup) or re.search(
    r'class="slice"[^>]*>(?:<desc[^>]*>[^<]*</desc>)*' + wedge_path, svg_markup
)
dept_wedge_radius, center_x, center_y = (float(g) for g in center_match.groups())
outer_radius = dept_wedge_radius / 0.9
# The slices live inside <g transform="translate(ox, oy)" class="plot">, so
# the coordinates above are in that local space — our overlay is appended at
# the SVG root (untranslated), so the plot's own offset must be added back.
offset_match = re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">', svg_markup)
plot_offset_x, plot_offset_y = (float(g) for g in offset_match.groups())
center_x += plot_offset_x
center_y += plot_offset_y

hole_radius = dept_wedge_radius * 0.42
dept_label_radius = (hole_radius + dept_wedge_radius) / 2
child_label_radius = (dept_wedge_radius + outer_radius) / 2
ring_gap_stroke = max(6.0, outer_radius * 0.012)


def polar_to_xy(radius, theta):
    """Same projection pygal's coord_abs_project uses: angle 0 = top, clockwise."""
    return (center_x + radius * math.sin(theta), center_y - radius * math.cos(theta))


def svg_text(x, y, font_size, fill, anchor, weight, content):
    text = content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{font_size}" font-family="sans-serif" '
        f'fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{text}</text>'
    )


def label_pill(x, y, width, height):
    """Light rounded plate behind a ring label, the same in both themes so dark text always reads."""
    return (
        f'<rect x="{x - width / 2:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height}" rx="14" '
        f'fill="{TINT_TARGET}" fill-opacity="0.62"/>'
    )


overlay = [
    f'<circle cx="{center_x}" cy="{center_y}" r="{dept_wedge_radius + ring_gap_stroke / 2}" '
    f'fill="none" stroke="{PAGE_BG}" stroke-width="{ring_gap_stroke}"/>',
    f'<circle cx="{center_x}" cy="{center_y}" r="{hole_radius}" fill="{PAGE_BG}" stroke="none"/>',
]

# Callout legend geometry: smaller (unlabeled) categories sit below the chart,
# satisfying the spec's "labels on larger segments, legend for smaller ones".
side_pad = 40
col_width = (CANVAS - 2 * side_pad) / len(departments)
callout_top = CANVAS - (BASE_MARGIN + CALLOUT_HEIGHT) + CALLOUT_TOP_PAD
swatch_r = 14

grand_total = df[BUDGET].sum()
current_angle = 0.0
callout_rows = {}  # department index -> next free callout row

for i, (department, group) in enumerate(departments):
    base = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    dept_total = group[BUDGET].sum()
    dept_start_angle = current_angle

    for rank, (category, amount) in enumerate(zip(group[CATEGORY], group[BUDGET], strict=True)):
        child_angle = 2 * math.pi * amount / grand_total
        child_mid_angle = current_angle + child_angle / 2
        color = lerp_hex(base, TINT_TARGET, TINT_STEPS[min(rank, len(TINT_STEPS) - 1)])
        if rank < LABELED_RANKS:
            # Two lines (name, then value) keep neighbouring labels from colliding
            x, y = polar_to_xy(child_label_radius, child_mid_angle)
            overlay.append(label_pill(x, y - 44, len(str(category)) * 20 + 24, 96))
            overlay.append(svg_text(x, y - 4, 36, "#1A1A17", "middle", "normal", str(category)))
            overlay.append(svg_text(x, y + 32, 36, "#1A1A17", "middle", "normal", f"${amount:g}K"))
        else:
            # Callout legend entry for a smaller category: one column per department
            row = callout_rows.get(i, 0)
            callout_rows[i] = row + 1
            col_left = side_pad + col_width * i
            row_y = callout_top + row * CALLOUT_ROW_HEIGHT + CALLOUT_ROW_HEIGHT / 2
            text_x = col_left + 2 * swatch_r + 16
            overlay.append(f'<circle cx="{col_left + swatch_r}" cy="{row_y}" r="{swatch_r}" fill="{color}"/>')
            overlay.append(svg_text(text_x, row_y - 6, 40, INK, "start", "normal", str(category)))
            overlay.append(svg_text(text_x, row_y + 40, 40, INK, "start", "normal", f"${amount:g}K"))
        current_angle += child_angle

    dept_mid_angle = (dept_start_angle + current_angle) / 2
    x, y = polar_to_xy(dept_label_radius, dept_mid_angle)
    wedge_ink = ink_on(base)
    overlay.append(svg_text(x, y - 14, 40, wedge_ink, "middle", "bold", str(department)))
    overlay.append(svg_text(x, y + 34, 40, wedge_ink, "middle", "bold", f"${dept_total:g}K"))

# The overlay goes in below pygal's tooltip layer so every hover box lies on top
# of the label plates, and ignores the pointer so a box opens on a plate as on
# the rest of its segment.
overlay_layer = '<g pointer-events="none">' + "".join(overlay) + "</g>"
tooltip_layer = '<g transform="translate(%d, %d)" class="plot tooltip-overlay">' % (plot_offset_x, plot_offset_y)
svg_markup = svg_markup.replace(tooltip_layer, overlay_layer + tooltip_layer, 1)

with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_markup)

cairosvg.svg2png(bytestring=svg_markup.encode("utf-8"), write_to=f"plot-{THEME}.png")
