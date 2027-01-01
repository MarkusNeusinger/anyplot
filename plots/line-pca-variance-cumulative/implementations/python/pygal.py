""" anyplot.ai
line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = (
    "#009E73",  # brand green — always first series
    "#C475FD",  # lavender
    "#4467A3",  # blue
    "#BD8233",  # ochre
    "#AE3030",
    "#2ABCCD",
    "#954477",
    "#99B314",
)

# Constants
THRESHOLDS = (90, 95)  # common variance thresholds the spec asks for, in percent
LIFT = (4, 4.5, 5)  # percentage points the first individual-variance labels ride above their dots

# Columns: set these to your table's column names
N_COMPONENTS = "Number of Components"  # role: n_components
VARIANCE_RATIO = "Explained Variance Ratio"  # role: explained_variance_ratio

# Data: replace this block with your own table, for example df = pd.read_csv("pca.csv")
# Realistic PCA eigenvalues for a 13-feature Wine-like dataset
eigenvalues = np.array([4.73, 2.51, 1.45, 0.92, 0.85, 0.64, 0.55, 0.35, 0.29, 0.21, 0.17, 0.13, 0.08])
df = pd.DataFrame({N_COMPONENTS: np.arange(1, len(eigenvalues) + 1), VARIANCE_RATIO: eigenvalues / eigenvalues.sum()})

# Plot: reads only df and the constants above
individual_variance = df[VARIANCE_RATIO].to_numpy() * 100
cumulative_variance = np.nancumsum(df[VARIANCE_RATIO].to_numpy()) * 100
n_components = len(df)
component_labels = [str(n) for n in df[N_COMPONENTS]]

# Detect elbow: the point farthest above the straight line joining the curve's first and last points
chord = np.linspace(cumulative_variance[0], cumulative_variance[-1], n_components)
elbow_idx = int(np.argmax(cumulative_variance - chord))

# Threshold crossings
cross_90 = int(np.searchsorted(cumulative_variance, THRESHOLDS[0]))
cross_95 = int(np.searchsorted(cumulative_variance, THRESHOLDS[1]))

# Style — Imprint palette, theme-adaptive tokens, 3200×1800 canvas sizing
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,  # INK_SOFT (not INK_MUTED) for legible tick labels against green fill
    colors=IMPRINT_PALETTE,
    value_colors=(INK, INK_SOFT, INK_SOFT, INK, INK),  # theme ink for value labels and annotations
    opacity=0.38,  # semi-transparent fill so y-axis labels remain legible beneath the green area
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    stroke_width=2.5,
    dot_opacity=1.0,
    guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="2,12",  # longer gap — guides recede behind data
    major_guide_stroke_color=INK_SOFT,
    major_guide_stroke_dasharray="8,12",  # longer gap for major guides at 90%/95%
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=34,
    font_family="Helvetica, Arial, sans-serif",
    title_font_family="Helvetica, Arial, sans-serif",
    label_font_family="Helvetica, Arial, sans-serif",
    legend_font_family="Helvetica, Arial, sans-serif",
    value_font_family="Helvetica, Arial, sans-serif",
    major_label_font_family="Helvetica, Arial, sans-serif",
    transition="200ms",
)

# Chart
chart = pygal.Line(
    width=3200,
    height=1800,
    title="line-pca-variance-cumulative · python · pygal · anyplot.ai",
    x_title=N_COMPONENTS,
    y_title="Cumulative Explained Variance (%)",
    style=custom_style,
    show_dots=True,
    dots_size=10,
    show_only_major_dots=False,
    show_y_guides=True,
    show_x_guides=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=26,
    truncate_legend=-1,
    range=(0, 105),
    margin=30,
    margin_bottom=90,
    margin_left=220,  # wider left margin so y-axis labels sit clearly outside the green fill
    margin_right=120,
    margin_top=40,
    print_values=True,
    print_values_position="top",
    value_formatter=lambda x: "",
    spacing=20,
    show_minor_x_labels=True,
    tooltip_fancy_mode=True,
    tooltip_border_radius=10,
    human_readable=False,
    no_data_text="No variance data",
)

# Axes — custom y-tick positions highlight the decision thresholds
chart.x_labels = component_labels
# Mark the three decision-point components as major x-labels (bold, guided)
chart.x_labels_major = [str(elbow_idx + 1), str(cross_90 + 1), str(cross_95 + 1)]
chart.y_labels = [{"value": v, "label": str(v)} for v in (0, 20, 40, 60, 80, *THRESHOLDS, 100)]
chart.y_labels_major = list(THRESHOLDS)  # major guide lines drawn at the two decision thresholds

# Annotations at key decision points
annotations = {elbow_idx: lambda x: f"Elbow: n={elbow_idx + 1} ({x:.0f}%)"}

# Cumulative variance — brand green filled area, thick primary stroke for visual hierarchy
cumulative_values = [
    {"value": round(v, 1), "label": f"PC{i + 1}: {v:.1f}%", "formatter": annotations.get(i, lambda x: "")}
    for i, v in enumerate(cumulative_variance)
]
chart.add(
    "Cumulative Variance",
    cumulative_values,
    stroke_style={"width": 10, "linecap": "round", "linejoin": "round"},
    fill=True,
)

# 90% threshold — lavender dashed, thinner to reinforce secondary role
chart.add(
    f"{THRESHOLDS[0]}% Threshold",
    [
        {"value": THRESHOLDS[0], "label": f"{THRESHOLDS[0]}% variance threshold", "formatter": lambda x: ""}
        for _ in range(n_components)
    ],
    show_dots=False,
    fill=False,
    stroke_style={"width": 3, "dasharray": "22, 12", "linecap": "round"},
)

# 95% threshold — blue dotted, thinner for visual hierarchy
chart.add(
    f"{THRESHOLDS[1]}% Threshold",
    [
        {"value": THRESHOLDS[1], "label": f"{THRESHOLDS[1]}% variance threshold", "formatter": lambda x: ""}
        for _ in range(n_components)
    ],
    show_dots=False,
    fill=False,
    stroke_style={"width": 3, "dasharray": "8, 10", "linecap": "round"},
)

# Individual variance on the same percent axis — ochre with larger dots for salience
# Per-point formatters serve as secondary-axis labels for components with meaningful variance
individual_values = [
    {
        "value": None if np.isnan(v) else round(v, 1),
        "label": f"PC{i + 1}: {v:.1f}%",
        # the first components are labelled by the carrier series below; the rest print their share here
        "formatter": lambda x, lifted=i < len(LIFT): "" if lifted or x <= 3 else f"{x:.1f}%",
    }
    for i, v in enumerate(individual_variance)
]
chart.add(
    "Individual Variance (%)",
    individual_values,
    stroke_style={"width": 8, "linecap": "round", "linejoin": "round"},
    show_dots=True,
    dots_size=11,
    fill=False,
)

# Label carrier (no legend entry, no stroke, zero-size dots): pygal prints a line chart's value label below-right of its
# point, so the first three labels ride on invisible points lifted between the two lines, clear of both
label_carrier = [
    {"value": round(v + LIFT[i], 2), "formatter": lambda _x, share=v: f"{share:.1f}%"} if i < len(LIFT) else None
    for i, v in enumerate(individual_variance)
]
chart.add(None, label_carrier, stroke=False, show_dots=True, dots_size=0, fill=False)

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
