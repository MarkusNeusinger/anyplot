"""anyplot.ai
bar-feature-importance: Feature Importance Bar Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
"""

import math
import os
import sys
from itertools import pairwise


# Avoid shadowing the pygal package by temporarily removing this directory from path during import
_original_path = sys.path.copy()
sys.path = [
    p
    for p in sys.path
    if not p.endswith(("implementations/python", "plots/bar-feature-importance/implementations/python"))
]

try:
    import pandas as pd
    import pygal
    from pygal.style import Style
finally:
    sys.path = _original_path

# Theme tokens from prompts/default-style-guide.md
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (bars on the page), weakest bar to strongest bar
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature
IMPORTANCE = "Importance Score"  # role: importance

# Data: replace this block with your own table, for example df = pd.read_csv("importances.csv")
# Feature importances from a customer churn prediction model
df = pd.DataFrame(
    {
        FEATURE: [
            "ContractLength",
            "MonthlyCharges",
            "TotalCharges",
            "InternetServiceType",
            "TenureMonths",
            "OnlineSecurity",
            "TechSupport",
            "AutomaticPayment",
            "DeviceProtection",
            "StreamingService",
            "PhoneService",
        ],
        IMPORTANCE: [0.287, 0.231, 0.154, 0.112, 0.087, 0.062, 0.038, 0.019, 0.008, 0.003, 0.001],
    }
)


# Plot: reads only df and the constants above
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


# pygal draws the first label at the bottom, so ascending order puts the highest bar on top
table = df.sort_values(IMPORTANCE, ascending=True, kind="stable")
low, high = table[IMPORTANCE].min(), table[IMPORTANCE].max()
span = (high - low) or 1.0
bar_data = [
    {
        "value": None if pd.isna(v) else float(v),
        "color": ramp_color(SEQ_MARKS, float("nan") if pd.isna(v) else (v - low) / span),
    }
    for v in table[IMPORTANCE]
]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    value_colors=(INK,),
    value_label_colors=(INK,),
    font_family="sans-serif",
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=40,
    stroke_width=2.5,
    opacity="1",
    stroke_opacity="1",
)

chart = pygal.HorizontalBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="bar-feature-importance · python · pygal · anyplot.ai",
    x_title=IMPORTANCE,
    show_legend=False,
    show_y_guides=False,
    show_x_guides=True,
    print_values=True,
    print_values_position="top",
    value_formatter=lambda x: f"{x:.3f}",
    range=(0, high * 1.15),
    margin=50,
    spacing=40,
    truncate_label=-1,
    css=[
        "file://style.css",
        "file://graph.css",
        # value labels start just right of the bar end (the text x is already 20 px past it)
        "inline:.text-overlay text.value { text-anchor: start; }",
        # guide lines go; the zero line and the bottom axis line stay
        "inline:.axis .guide.line { display: none; }",
        # value-axis numbers clear of the axis line
        "inline:.axis.x text { transform: translate(0, 15px); }",
    ],
)
chart.x_labels = table[FEATURE].tolist()
chart.add(IMPORTANCE, bar_data)

# Save outputs for both themes
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
