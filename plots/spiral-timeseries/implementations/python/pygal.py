""" anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import importlib
import math
import os
import sys
from itertools import pairwise


# Remove the script's own directory from sys.path so importlib resolves
# "pygal" to the installed package, not this file (same package name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style
cairosvg = importlib.import_module("cairosvg")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: continuous marks ramp (colored lines on the page), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
CYCLE_DAYS = 365.25  # one revolution = one year
SMOOTH_DAYS = 11  # rolling window that assigns each stretch of the spiral its color
N_BUCKETS = 16

DATE = "date"  # role: date
TEMP = "Daily average temperature (°C)"  # role: value
CYCLE = "cycle_period"  # role: cycle_period

# Data: daily average temperatures over 5 years (Northern Hemisphere city)
rng = np.random.default_rng(42)
dates = pd.date_range("2019-01-01", periods=5 * 365, freq="D")
day_of_year = dates.day_of_year.to_numpy()
years_elapsed = (dates - dates[0]).days.to_numpy() / CYCLE_DAYS
temps = (
    12.0
    - 13.0 * np.cos(2 * np.pi * day_of_year / CYCLE_DAYS)
    + 0.4 * years_elapsed  # subtle multi-year warming trend
    + rng.normal(0, 2.5, len(dates))
)
df = pd.DataFrame({DATE: dates, TEMP: temps.round(1), CYCLE: "year"})


# Plot
# Archimedean spiral: radius grows linearly with elapsed time, one revolution per year.
R_START = 2.2
R_STEP = 2.6
revolutions = (df[DATE] - df[DATE].iloc[0]).dt.days.to_numpy() / CYCLE_DAYS
angle = 2 * np.pi * revolutions  # 0 at 12 o'clock, clockwise
radius = R_START + R_STEP * revolutions
x_vals = radius * np.sin(angle)
y_vals = radius * np.cos(angle)

# One color per temperature bucket, assigned from an 11-day rolling mean so a color run is a
# contiguous arc instead of scattered noisy days; consecutive runs share an end point.
t_lo, t_hi = np.percentile(df[TEMP], [1, 99])
smooth = df[TEMP].rolling(SMOOTH_DAYS, center=True, min_periods=1).mean().to_numpy()
bucket = np.clip(((smooth - t_lo) / (t_hi - t_lo) * N_BUCKETS).astype(int), 0, N_BUCKETS - 1)
bucket_colors = [ramp_color(SEQ_MARKS, (b + 0.5) / N_BUCKETS) for b in range(N_BUCKETS)]

date_labels = df[DATE].dt.strftime("%b %d, %Y").to_numpy()
run_starts = [0] + [i for i in range(1, len(df)) if bucket[i] != bucket[i - 1]] + [len(df)]
runs = []
for start, stop in pairwise(run_starts):
    end = min(stop + 1, len(df))  # include the next point so arcs join without a gap
    points = [
        {"value": (float(x_vals[i]), float(y_vals[i])), "label": f"{date_labels[i]}: {df[TEMP].iloc[i]:.1f}°C"}
        for i in range(start, end)
    ]
    runs.append((bucket_colors[bucket[start]], points))

# Month spokes (radial grid) and the labels around the rim
n_cycles = math.ceil(revolutions[-1])
outer_r = R_START + R_STEP * n_cycles
label_r = outer_r + 1.4
month_starts = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
month_angles = [2 * math.pi * d / 365 for d in month_starts]

spoke_points = []
for a in month_angles:
    spoke_points += [(0.0, 0.0), (outer_r * math.sin(a), outer_r * math.cos(a)), None]


# Geometry: a square plot area so one data unit is the same length on both axes
CANVAS = 2400
MARGIN_TOP, MARGIN_BOTTOM = 130, 300
TITLE_BAND = 76  # extra height pygal reserves for the title above the plot area
plot_side = CANVAS - MARGIN_TOP - MARGIN_BOTTOM - TITLE_BAND
margin_side = (CANVAS - plot_side) // 2
half_span = label_r + 1.2

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(color for color, _ in runs) + (INK_MUTED,),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    stroke_width=5,
)

chart = pygal.XY(
    style=custom_style,
    width=CANVAS,
    height=CANVAS,
    title="spiral-timeseries · python · pygal · anyplot.ai",
    show_dots=False,
    stroke=True,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_legend=False,
    xrange=(-half_span, half_span),
    range=(-half_span, half_span),
    margin_top=MARGIN_TOP,
    margin_bottom=MARGIN_BOTTOM,
    margin_left=margin_side,
    margin_right=margin_side,
)

for idx, (_, points) in enumerate(runs):
    chart.add(f"arc {idx}", points)
chart.add("Month grid", spoke_points, stroke_style={"width": 1.5, "dasharray": "4,8"})

# Colorbar and labels below/around the plot, added to pygal's SVG as plain text and rects
svg_parts = []


def add_text(text, x, y, anchor, size, fill, weight="normal"):
    svg_parts.append(
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" dominant-baseline="middle" font-size="{size}" '
        f'font-weight="{weight}" font-family="sans-serif" fill="{fill}">{text}</text>'
    )


# Data units to SVG pixels: the plot area is square and centred on the origin
unit = plot_side / (2 * half_span)
center_x, center_y = CANVAS / 2, MARGIN_TOP + TITLE_BAND + plot_side / 2
for a, name in zip(month_angles, month_names, strict=True):
    add_text(
        name, center_x + label_r * math.sin(a) * unit, center_y - label_r * math.cos(a) * unit, "middle", 42, INK_SOFT
    )
# Cycle start labels: where each revolution crosses 12 o'clock, just right of the axis
for k in range(n_cycles):
    add_text(
        str(df[DATE].dt.year.iloc[0] + k),
        center_x + 0.35 * unit,
        center_y - (R_START + R_STEP * k + 0.55) * unit,
        "start",
        42,
        INK,
        "bold",
    )

BAR_SEGMENTS = 80
bar_w, bar_h = 1300, 44
bar_x0 = (CANVAS - bar_w) / 2
bar_y0 = CANVAS - MARGIN_BOTTOM + 120
seg_w = bar_w / BAR_SEGMENTS
for s in range(BAR_SEGMENTS):
    svg_parts.append(
        f'<rect x="{bar_x0 + s * seg_w:.1f}" y="{bar_y0:.1f}" width="{seg_w + 0.6:.1f}" height="{bar_h}" '
        f'fill="{ramp_color(SEQ_MARKS, s / (BAR_SEGMENTS - 1))}" />'
    )

for text, x_pos, anchor, y_pos, size, fill in (
    (TEMP, CANVAS / 2, "middle", bar_y0 - 24, 40, INK_SOFT),
    (f"{t_lo:.0f}°C", bar_x0, "start", bar_y0 + bar_h + 56, 38, INK),
    (f"{t_hi:.0f}°C", bar_x0 + bar_w, "end", bar_y0 + bar_h + 56, 38, INK),
):
    add_text(text, x_pos, y_pos, anchor, size, fill)

svg_bytes = chart.render().decode("utf-8").replace("</svg>", "".join(svg_parts) + "</svg>").encode("utf-8")

# Save: PNG and interactive HTML from the same SVG (per-day hover tooltips stay on the arcs)
cairosvg.svg2png(bytestring=svg_bytes, write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_bytes)
