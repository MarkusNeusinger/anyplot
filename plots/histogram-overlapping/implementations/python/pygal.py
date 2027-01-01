"""anyplot.ai
histogram-overlapping: Overlapping Histograms
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import sys


sys.path = [p for p in sys.path if not p.endswith("python")]

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series is always brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
CHECKOUT_TIME = "Checkout Time (seconds)"  # role: values
FLOW = "Flow"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("checkout.csv")
# Checkout completion time (seconds) for an A/B test on a streamlined checkout
# flow. Control keeps the current multi-step form; Treatment trims it to one
# page. Times are clipped at 5s — a real checkout can't complete faster.
np.random.seed(42)
df = pd.DataFrame(
    {
        CHECKOUT_TIME: np.concatenate(
            [np.clip(np.random.normal(52, 14, 200), 5, None), np.clip(np.random.normal(41, 11, 200), 5, None)]
        ),
        FLOW: ["Control (current flow)"] * 200 + ["Treatment (streamlined flow)"] * 200,
    }
)

# Plot: reads only df and the constants above
# Shared bin edges for a fair overlap comparison: 20 bins from 0 to the next ten above the data
n_bins = 20
bin_edges = np.linspace(0, np.ceil(df[CHECKOUT_TIME].max() / 10) * 10, n_bins + 1)

# Pygal Histogram expects (count, start, end); a dict value adds the hover text: the bin
# (tooltip line 2) and the count "n = 34" (tooltip line 3 and the label shown on legend hover)
series = {}
for flow, times in df.groupby(FLOW, sort=False)[CHECKOUT_TIME]:
    counts, _ = np.histogram(times, bins=bin_edges)
    series[flow] = (
        [
            {
                "value": (int(c), float(bin_edges[i]), float(bin_edges[i + 1])),
                "label": f"{CHECKOUT_TIME}: {bin_edges[i]:g}–{bin_edges[i + 1]:g}",
                "formatter": lambda _, n=int(c): f"n = {n}",
            }
            for i, c in enumerate(counts)
        ],
        float(times.mean()),
    )

# Style — theme-adaptive chrome, Imprint palette, sizing tuned for 3200x1800
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    # pygal's graph.css ships guide_stroke_color="black" and layers it over
    # style.css's foreground_subtle rule for the same selector, so gridlines
    # render pure black regardless of theme unless overridden here — nearly
    # invisible against the near-black dark-theme background.
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
    opacity=0.55,
    opacity_hover=0.75,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    tooltip_font_size=36,
)

# Hover styling (HTML only; the tooltip and the counts are hidden in the PNG): the box lets the
# pointer through to the bars under it, its count line is as large as the axis numbers, and the
# counts shown on legend hover take the page's text color
hover_css = (
    "inline:.tooltip { pointer-events: none; } "
    ".tooltip .value { font-size: 44px !important; } "
    f".text-overlay text.value {{ fill: {INK} !important; }}"
)

# Chart — semi-transparent overlapping bars on shared bins, y-axis grid only,
# bottom legend to keep the plot area uncluttered.
chart = pygal.Histogram(
    width=3200,
    height=1800,
    style=custom_style,
    title="histogram-overlapping · python · pygal · anyplot.ai",
    x_title=CHECKOUT_TIME,
    y_title="Frequency",
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=36,
    show_y_guides=True,
    show_x_guides=False,
    x_label_rotation=0,
    margin=60,
    value_formatter=lambda x: f"{x:.0f}",
    css=["file://style.css", "file://graph.css", hover_css],
    tooltip_border_radius=10,
    tooltip_fancy_mode=True,
    rounded_bars=4,
    # Pygal-native interactivity: counts stay hidden in the static PNG and
    # reveal per-bar on hover in the exported HTML, instead of a plain tooltip.
    print_values=True,
    dynamic_print_values=True,
    print_values_position="top",
)

# Add data series - mean shift folded into the legend labels tells the A/B
# story directly
for flow, (data, mean) in series.items():
    chart.add(f"{flow.removesuffix(')')}, mean {mean:.0f}s)", data)

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
