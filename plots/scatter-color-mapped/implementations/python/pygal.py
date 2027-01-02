""" anyplot.ai
scatter-color-mapped: Color-Mapped Scatter Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import os
import sys
from itertools import pairwise


# Prevent importing local pygal.py file
sys.path = [p for p in sys.path if not p.endswith("/implementations/python")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (categorical; this plot uses the continuous ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not np.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
BAR_LO, BAR_HI = 50, 150  # color bar range (cm)
BAR_STEPS = 50  # thick short lines that draw the color bar, one per ramp step
X_MAX = 114  # the plot extends past the data so the color bar sits inside it, right of the points
BAR_PX = 29  # stroke width: a little more than a step's height (plot height / steps), so neighbours touch
BAR_X0, BAR_X1 = 103, 109  # horizontal extent of the color bar

# Columns: set these to your table's column names
GRID_X = "Distance east (m)"  # role: x
GRID_Y = "Distance north (m)"  # role: y
DEPTH = "Snow depth (cm)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("snow_survey.csv")
np.random.seed(42)
n_points = 100
grid_x = np.random.uniform(0, 100, n_points)
grid_y = np.random.uniform(0, 100, n_points)
# Snow collects in a hollow: about 145 cm in the middle, about 60 cm at the edges, with noise
center_dist = np.sqrt((grid_x - 50) ** 2 + (grid_y - 50) ** 2)
depth = 60 + 85 * np.exp(-((center_dist / 30) ** 2)) + np.random.normal(0, 5, n_points)
df = pd.DataFrame({GRID_X: grid_x, GRID_Y: grid_y, DEPTH: np.clip(depth, BAR_LO, BAR_HI)})

# Plot: reads only df and the constants above
step_values = np.linspace(BAR_LO, BAR_HI, BAR_STEPS, endpoint=False) + (BAR_HI - BAR_LO) / BAR_STEPS / 2
step_colors = [ramp_color(SEQ_MARKS, (v - BAR_LO) / (BAR_HI - BAR_LO)) for v in step_values]

title = "scatter-color-mapped · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], IMPRINT_PALETTE[0], *step_colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    stroke_width=2.5,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=GRID_X,
    y_title=GRID_Y,
    show_dots=True,
    dots_size=16,
    stroke=False,
    show_legend=False,
    print_labels=True,
    show_x_guides=True,
    show_y_guides=True,
    range=(0, 100),
    xrange=(0, X_MAX),
    secondary_range=(BAR_LO, BAR_HI),
    x_labels=list(range(0, 101, 10)),
    y_labels=list(range(0, 101, 10)),
    y_labels_major_every=1,
    show_minor_y_labels=True,
    spacing=40,
    margin_top=110,
    # the page-colored ring keeps the dots at both ends of the ramp visible on either page; the
    # !important is needed because each dot carries its own inline fill and stroke
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.dot {{ stroke: {PAGE_BG} !important; stroke-width: 2px !important; }}",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        "inline:.axis.y2 text { transform: translate(14px, 0); }",
        f"inline:.line.reactive {{ stroke-width: {BAR_PX}px !important; stroke-opacity: 1 !important; }}",
        f"inline:text.label {{ font-size: 44px !important; text-anchor: middle !important; fill: {INK} !important; transform: translate(0px, -70px) !important; }}",
    ],
)

# The points: one series, each dot colored by its own value on the ramp
chart.add(
    DEPTH,
    [
        {
            "value": (x, y),
            "color": ramp_color(SEQ_MARKS, (v - BAR_LO) / (BAR_HI - BAR_LO)),
            "formatter": lambda _, v=v: f"{DEPTH}: {v:.0f}",
        }
        for x, y, v in zip(df[GRID_X], df[GRID_Y], df[DEPTH], strict=True)
    ],
)

# The color bar title: one invisible point on the secondary axis at the bar's top, its label printed above
bar_mid = (BAR_X0 + BAR_X1) / 2
chart.add(
    "",
    [{"value": (bar_mid, BAR_HI), "label": DEPTH, "node": {"r": 0}, "formatter": lambda _: DEPTH}],
    secondary=True,
    show_dots=True,
)

# The color bar: one thick short line per ramp step on the secondary axis, as tall as the y axis
for v in step_values:
    chart.add("", [(BAR_X0, v), (BAR_X1, v)], secondary=True, show_dots=False, stroke=True)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
