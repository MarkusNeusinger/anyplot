""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per component in stacking order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
RELEASE = "Release"  # role: category
PLATFORM = "Build platform"  # role: group
STAGE = "Pipeline stage"  # role: component
MINUTES = "CI wall-clock time (minutes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("ci_times.csv")
releases = ["v4.0", "v4.1", "v4.2", "v4.3"]
minutes_per_stage = {
    "Linux": {
        "Compile": [12, 11, 10, 9],
        "Unit tests": [8, 9, 10, 11],
        "Integration tests": [14, 16, 13, 12],
        "Code signing": [0, 0, 0, 0],
    },
    "macOS": {
        "Compile": [16, 15, 13, 12],
        "Unit tests": [9, 10, 11, 12],
        "Integration tests": [18, 20, 16, 15],
        "Code signing": [6, 6, 5, 5],
    },
    "Windows": {
        "Compile": [20, 18, 17, 15],
        "Unit tests": [11, 12, 13, 14],
        "Integration tests": [22, 25, 19, 18],
        "Code signing": [4, 4, 4, 3],
    },
}
df = pd.DataFrame(
    [
        {RELEASE: release, PLATFORM: platform, STAGE: stage, MINUTES: values[i]}
        for platform, stages in minutes_per_stage.items()
        for stage, values in stages.items()
        for i, release in enumerate(releases)
    ]
)

# Plot: one bar slot per (release, platform) stack, an empty slot between releases
table = df.pivot_table(index=[RELEASE, PLATFORM], columns=STAGE, values=MINUTES, sort=False, aggfunc="sum")
categories = df[RELEASE].drop_duplicates().tolist()
groups = df[PLATFORM].drop_duplicates().tolist()
components = df[STAGE].drop_duplicates().tolist()

slots = []
for c, category in enumerate(categories):
    if c > 0:
        slots.append(None)
    slots.extend((category, group) for group in groups)

stack_totals = table.sum(axis=1, min_count=1)
top = stack_totals.max()

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    opacity_hover="0.85",
    title_font_size=50,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=34,
    # Value text per palette position: white on the deep hues, near-black on the light ones
    value_colors=("#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17", "#FAF8F1", "#1A1A17"),
    tooltip_font_size=36,
    stroke_width=2.5,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="CI Build Time by Release and Platform · bar-stacked-grouped · python · pygal · anyplot.ai",
    x_title=f"\n{PLATFORM} within each {RELEASE.lower()}",
    y_title=MINUTES,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(components),
    legend_box_size=40,
    show_x_guides=False,
    show_y_guides=True,
    print_values=True,
    print_zeroes=False,
    spacing=6,
    margin=40,
    margin_bottom=20,
    range=(0, top * 1.08),
    include_x_axis=True,
    truncate_label=-1,
    truncate_legend=-1,
    value_formatter=lambda v: f"{v:.0f}",
)

chart.x_labels = ["" if slot is None else slot[1] for slot in slots]
for component in components:
    values = []
    for slot in slots:
        v = None if slot is None else table[component].get(slot)
        # A zero or missing segment leaves no bar and no value label
        values.append(
            None if v is None or pd.isna(v) or v == 0 else {"value": float(v), "label": f"{slot[1]} · {slot[0]}"}
        )
    chart.add(component, values)


def add_category_tier(root):
    """Centre each release name under its cluster of stack labels."""
    axis = root.find(".//{*}g[@class='axis x']")
    labels = axis.findall("{*}g[@class='guides']/{*}text")
    positions = [float(t.get("x")) for t in labels]
    baseline = float(labels[0].get("y")) + 72
    for category in categories:
        xs = [positions[i] for i, slot in enumerate(slots) if slot is not None and slot[0] == category]
        tier = axis.makeelement("{http://www.w3.org/2000/svg}text", {})
        tier.set("x", f"{sum(xs) / len(xs):.1f}")
        tier.set("y", f"{baseline:.1f}")
        tier.set("style", f"font-size:52px;font-weight:bold;fill:{INK};text-anchor:middle")
        tier.text = category
        axis.append(tier)
    return root


chart.add_xml_filter(add_category_tier)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
