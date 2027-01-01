""" anyplot.ai
bland-altman-basic: Bland-Altman Agreement Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (from prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order (first series = brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
METHOD1 = "Method 1"  # role: method1
METHOD2 = "Method 2"  # role: method2

# Data: replace this block with your own table, for example df = pd.read_csv("readings.csv")
# Paired systolic blood pressure readings (mmHg) from two sphygmomanometers
np.random.seed(42)
n_subjects = 50
true_bp = np.random.normal(125, 15, n_subjects)
df = pd.DataFrame(
    {METHOD1: true_bp + np.random.normal(0, 5, n_subjects), METHOD2: true_bp + np.random.normal(2, 6, n_subjects)}
)

# Plot: reads only df and the constants above
mean_values = (df[METHOD1] + df[METHOD2]) / 2
differences = df[METHOD1] - df[METHOD2]

mean_diff = differences.mean()
std_diff = differences.std(ddof=1)
upper_loa = mean_diff + 1.96 * std_diff
lower_loa = mean_diff - 1.96 * std_diff

x_margin = (mean_values.max() - mean_values.min()) * 0.05
x_range = [mean_values.min() - x_margin, mean_values.max() + x_margin]
x_label_pos = x_range[1] - (x_range[1] - x_range[0]) * 0.2  # where each line's value label sits

# Free space of 8 % of the plot height above the upper limit and below the lowest mark
y_low = min(differences.min(), lower_loa)
y_high = max(differences.max(), upper_loa)
y_pad = (y_high - y_low) * 0.08 / 0.84
y_range = (y_low - y_pad, y_high + y_pad)

# Line looks, as css rules after pygal's own style files (the !important wins over the inline series style)
LINE_WIDTH = 8
LIMIT_COLOR = IMPRINT_PALETTE[3]

# Custom style with theme-adaptive colors (canonical pygal sizing, see
# prompts/library/pygal.md "Sizing + Theme for 3200x1800 px")
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], INK, LIMIT_COLOR, LIMIT_COLOR),  # points, bias, both limits
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=40,
    value_colors=(INK,) * 4,
    value_label_colors=(INK,) * 4,
    dot_opacity=0.65,  # spec: scatter points at moderate transparency to reveal overlap
    stroke_width=3,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="bland-altman-basic · python · pygal · anyplot.ai",
    x_title="Mean of Two Methods (mmHg)",
    y_title="Difference, Method 1 - Method 2 (mmHg)",
    print_labels=True,
    show_legend=True,
    legend_at_bottom=True,
    dots_size=10,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    value_formatter=lambda v: f"{v:.1f} mmHg",
    range=y_range,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.serie-1 .line {{ stroke: {INK} !important; stroke-width: {LINE_WIDTH}px !important;"
        " stroke-opacity: 1 !important; stroke-dasharray: none !important; }",
        f"inline:.serie-2 .line, .serie-3 .line {{ stroke: {LIMIT_COLOR} !important; stroke-width: {LINE_WIDTH}px !important;"
        " stroke-opacity: 1 !important; stroke-dasharray: 32, 20 !important; }",
        f"inline:.axis.y .major.line:not(.guide) {{ stroke: {INK_MUTED} !important; stroke-width: 2px !important;"
        " stroke-opacity: 1 !important; }",
    ],
)

chart.add(
    "Measurements",
    list(zip(mean_values.tolist(), differences.tolist(), strict=True)),
    formatter=lambda p: f"{p[1]:.1f} mmHg (mean {p[0]:.1f} mmHg)",
)

# Bias and limits of agreement: two-point series spanning the plot, values labelled on the plot
chart.add(
    f"Mean Bias ({mean_diff:.1f})",
    [
        (x_range[0], mean_diff),
        {"value": (x_label_pos, mean_diff), "label": f"Bias {mean_diff:.1f}"},
        (x_range[1], mean_diff),
    ],
    stroke=True,
    dots_size=0,
    formatter=lambda p: "",
)
chart.add(
    f"Upper LoA (+1.96 SD: {upper_loa:.1f})",
    [
        (x_range[0], upper_loa),
        {"value": (x_label_pos, upper_loa), "label": f"+1.96 SD {upper_loa:.1f}"},
        (x_range[1], upper_loa),
    ],
    stroke=True,
    dots_size=0,
    formatter=lambda p: "",
)
chart.add(
    f"Lower LoA (-1.96 SD: {lower_loa:.1f})",
    [
        (x_range[0], lower_loa),
        {"value": (x_label_pos, lower_loa), "label": f"-1.96 SD {lower_loa:.1f}"},
        (x_range[1], lower_loa),
    ],
    stroke=True,
    dots_size=0,
    formatter=lambda p: "",
)

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
