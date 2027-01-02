"""anyplot.ai
contour-density: Density Contour Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from contourpy import contour_generator
from pygal.style import Style
from scipy.stats import gaussian_kde


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# imprint_seq (fields), the sequential Imprint colormap: the bands fill the plot, so they take the fields stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0] or b[0] == stops[-1][0])
    share = min(max((t - p0) / (p1 - p0), 0.0), 1.0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants: contour levels as shares of the peak density, outermost first
LEVELS = [0.08, 0.18, 0.3, 0.45, 0.62, 0.8]

# Columns: set these to your table's column names
AREA = "Living area (sq ft)"  # role: x
PRICE = "Sale price (USD)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("home_sales.csv")
# Three segments of a housing market: starter, mid-range and premium homes
np.random.seed(42)
df = pd.DataFrame(
    {
        AREA: np.concatenate(
            [np.random.normal(1200, 150, 140), np.random.normal(2000, 200, 160), np.random.normal(3200, 250, 100)]
        ),
        PRICE: np.concatenate(
            [
                np.random.normal(250000, 40000, 140),
                np.random.normal(450000, 60000, 160),
                np.random.normal(750000, 100000, 100),
            ]
        ),
    }
)

# Plot: Gaussian KDE on a grid padded past the data, so every contour closes inside the plot
sample = df[[AREA, PRICE]].dropna().astype(float)
x_lo, x_hi = sample[AREA].min(), sample[AREA].max()
y_lo, y_hi = sample[PRICE].min(), sample[PRICE].max()
x_pad, y_pad = 0.12 * (x_hi - x_lo), 0.12 * (y_hi - y_lo)
gx = np.linspace(x_lo - x_pad, x_hi + x_pad, 160)
gy = np.linspace(y_lo - y_pad, y_hi + y_pad, 160)
# per-axis standardised scales with a narrow kernel keep the segments apart instead of one diagonal blob
scale = sample.std().to_numpy()
kde = gaussian_kde((sample.to_numpy() / scale).T, bw_method=0.32)
grid_x, grid_y = np.meshgrid(gx / scale[0], gy / scale[1])
# density[row, col] is the estimate at (gx[col], gy[row])
density = kde(np.vstack([grid_x.ravel(), grid_y.ravel()])).reshape(grid_x.shape)
peak = density.max()

# Iso-density rings per level from contourpy, matplotlib's non-plotting contour engine (closed rings repeat their start)
contours = contour_generator(x=gx, y=gy, z=density)
rings_by_level = [[list(map(tuple, ring.tolist())) for ring in contours.lines(share * peak)] for share in LEVELS]

# One series per level: its rings filled opaque in the ramp color, drawn outermost first so each band lies on the last
corner = (gx[0], gy[0])  # a fill path starts and ends on pygal's zero line; anchored here those stubs have no length
level_colors = [ramp_color(SEQ_FIELDS, t) for t in np.linspace(0, 1, len(LEVELS))]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=(*level_colors, INK_SOFT),
    guide_stroke_color=RULE,
    major_guide_stroke_color=RULE,
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
    title_font_size=66,
    label_font_size=46,
    major_label_font_size=46,
    legend_font_size=44,
    value_font_size=36,
    opacity=1,
    opacity_hover=1,
    stroke_opacity=1,
    stroke_opacity_hover=1,
    stroke_width=4,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="contour-density · python · pygal · anyplot.ai",
    x_title=AREA,
    y_title=PRICE,
    xrange=(gx[0], gx[-1]),
    range=(gy[0], gy[-1]),
    zero=gy[0],
    show_x_guides=True,
    show_y_guides=True,
    show_dots=False,
    allow_interruptions=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=40,
    truncate_legend=-1,
    spacing=24,
    margin=40,
    x_value_formatter=lambda area: f"{area:,.0f}",
    value_formatter=lambda price: f"${price / 1e6:.1f}M" if abs(price) >= 1e6 else f"${price / 1000:,.0f}k",
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.serie-{len(LEVELS)} .dot {{ fill-opacity: 0.7 !important; stroke: {PAGE_BG}; stroke-width: 1; }}",
    ],
)

for i, (share, rings) in enumerate(zip(LEVELS, rings_by_level, strict=True)):
    values = [corner, (None, None)]
    for ring in rings:
        values += [*ring, (None, None)]
    values.append(corner)
    side = " (outer)" if i == 0 else " (inner)" if i == len(LEVELS) - 1 else ""
    chart.add(f"{share:.0%} of peak density{side}", values, fill=True)
# Scatter overlay, drawn last so the opaque bands do not hide it: every observation as a small point at its exact value
chart.add(None, list(zip(sample[AREA], sample[PRICE], strict=True)), stroke=False, show_dots=True, dots_size=5)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
