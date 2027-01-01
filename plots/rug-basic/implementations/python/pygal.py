"""anyplot.ai
rug-basic: Basic Rug Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Pop script directory so local pygal.py doesn't shadow the installed package
_script_dir = sys.path.pop(0)
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (position 1 is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
TICK_LENGTH = 0.003  # rug tick height in y units (the y axis spans 0 to 0.05)
TICK_WIDTH = 6  # px
TICK_OPACITY = 0.6  # per tick, so overlapping ticks read darker
AXIS_WIDTH = 4  # px, the x axis line the ticks stand on

# Columns: set this to your table's column name
RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("responses.csv")
# API response times (ms) with a realistic multi-modal distribution
np.random.seed(42)
values = np.concatenate(
    [
        np.random.normal(150, 20, 60),  # Typical fast responses
        np.random.normal(250, 30, 25),  # Medium responses
        np.random.normal(400, 15, 10),  # Slow outlier cluster
        np.random.uniform(50, 100, 5),  # Very fast cache hits
    ]
)
values = np.sort(np.clip(values, 30, 500))
df = pd.DataFrame({RESPONSE_TIME: values})

# Plot: reads only df and the constants above
# Each rug tick is its own series (pygal has no native rug mark), so the color
# tuple repeats brand green once per point; otherwise pygal auto-darkens colors
# when the list runs out and the ticks would fade toward black.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK,
    major_guide_stroke_color=INK,
    colors=(BRAND,) * len(df),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=TICK_WIDTH,
    stroke_opacity=str(TICK_OPACITY),
)

span = df[RESPONSE_TIME].max() - df[RESPONSE_TIME].min()
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="rug-basic · python · pygal · anyplot.ai",
    x_title=RESPONSE_TIME,
    y_title=None,
    show_legend=False,
    show_dots=True,
    stroke=True,
    show_x_guides=False,
    show_y_guides=True,
    y_labels=[0],  # a single horizontal guide at y=0 is the x axis line the ticks stand on
    print_values=False,
    explicit_size=True,
    margin=60,
    margin_top=100,
    margin_bottom=200,
    spacing=40,
    xrange=(df[RESPONSE_TIME].min() - 0.05 * span, df[RESPONSE_TIME].max() + 0.05 * span),
    range=(0, 0.05),
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { display: none; }",
        f"inline:.axis.y path.axis.line {{ stroke: {INK} !important; stroke-width: {AXIS_WIDTH}px !important; stroke-opacity: 1 !important; }}",
        "inline:.graph .plot .background { stroke: none !important; }",
        "inline:.axis.x > path.line { stroke: none !important; }",
        "inline:.series .line { stroke-linecap: butt; }",
        "inline:.series .dots circle { opacity: 0 !important; }",
    ],
)

# Rug ticks: identical vertical marks from the baseline at y=0; the dots carry the
# native hover tooltip with the exact value and are invisible.
for val in df[RESPONSE_TIME]:
    chart.add(
        f"{val:.1f} ms",
        [{"value": (float(val), 0), "node": {"r": 9, "opacity": 0}}, (float(val), TICK_LENGTH)],
        stroke_style={"width": TICK_WIDTH},
        formatter=lambda p: f"{p[0]:.1f} ms",
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
