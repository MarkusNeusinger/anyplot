""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-06
"""

import math
import os
import re
import sys
from itertools import pairwise

import cairosvg


# This file is named pygal.py, so `import pygal` would resolve to it; drop the
# script's own directory from sys.path so the installed pygal package wins.
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"

# Imprint sequential ramp for colored cells that fill the plot, per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
N_BINS = 4  # activity levels above zero in the color key
MONTH_ROW_HEIGHT = 0.45  # height of the month-label row above the grid, in cell rows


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


# Columns: set these to your table's column names
DATE = "Date"  # role: date
COMMITS = "Commits"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv", parse_dates=["Date"])
# Daily coding activity (commits) across calendar year 2025
np.random.seed(42)
dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
base = np.random.choice([0, 0, 1, 2, 3], size=len(dates), p=[0.30, 0.20, 0.25, 0.15, 0.10])
spikes = np.random.randint(5, 15, size=len(dates))
commits = np.where(dates.day_of_week >= 5, 0, base)
commits = np.where(np.random.random(len(dates)) < 0.05, spikes, commits)
commits = np.where(np.random.random(len(dates)) < 0.25, 0, commits)
# Seasonal rhythm: a quieter summer holiday stretch and a near-silent year-end break
season = np.where(dates.month.isin([7, 8]), 0.35, 1.0)
season = np.where((dates.month == 12) & (dates.day >= 20), 0.1, season)
commits = np.where(np.random.random(len(dates)) < season, commits, 0)
df = pd.DataFrame({DATE: dates, COMMITS: commits})

# Plot: reads only df and the constants above
days = pd.to_datetime(df[DATE]).dt.normalize()
daily = df[COMMITS].groupby(days).sum(min_count=1)
# Every calendar day from the first Monday to the last Sunday; days outside the data stay NaN (empty cells)
first_day, last_day = daily.index.min(), daily.index.max()
grid_start = first_day - pd.Timedelta(days=first_day.weekday())
grid_end = last_day + pd.Timedelta(days=6 - last_day.weekday())
calendar = pd.DataFrame({DATE: pd.date_range(grid_start, grid_end, freq="D")})
calendar["value"] = calendar[DATE].map(daily).astype(float)
calendar["week"] = (calendar[DATE] - grid_start).dt.days // 7
calendar["weekday"] = calendar[DATE].dt.day_of_week
n_weeks = int(calendar["week"].max()) + 1
measure = COMMITS.lower()

# Non-overlapping value bins above zero, each colored by its midpoint on the ramp
hi = float(np.nanmax(calendar["value"]))
edges = np.linspace(0.0, max(hi, 1e-9), N_BINS + 1)
integral = bool(np.all(np.mod(calendar["value"].dropna(), 1) == 0))
if integral:
    bin_labels = [
        f"{math.floor(a) + 1}-{math.floor(b)}" if math.floor(b) > math.floor(a) + 1 else f"{math.floor(b)}"
        for a, b in pairwise(edges)
    ]
else:
    bin_labels = [f"{a:.3g}-{b:.3g}" for a, b in pairwise(edges)]
# The lowest level starts at 0.3 on the ramp so it stays clear of the neutral zero-day cells in both themes
BIN_COLORS = [ramp_color(SEQ_FIELDS, 0.3 + 0.7 * i / max(N_BINS - 1, 1)) for i in range(N_BINS)]

# Zero days: a neutral tint between page and muted ink, distinct from the lowest bin and from missing days
bg_rgb = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)])
muted_rgb = np.array([int(INK_MUTED[i : i + 2], 16) for i in (1, 3, 5)])
EMPTY_COLOR = "#" + "".join(f"{c:02X}" for c in np.round(bg_rgb + (muted_rgb - bg_rgb) * 0.28).astype(int))

values = calendar["value"].to_numpy()
bin_idx = np.clip(np.searchsorted(edges, values, side="left") - 1, 0, N_BINS - 1)
calendar["color"] = [
    "transparent" if not np.isfinite(v) else EMPTY_COLOR if v <= 0 else BIN_COLORS[b]
    for v, b in zip(values, bin_idx, strict=True)
]

# Month labels on the week column where each month's first day falls
month_firsts = calendar[(calendar[DATE].dt.day == 1) & calendar["value"].notna()]
week_labels = [""] * n_weeks
for day, week in zip(month_firsts[DATE], month_firsts["week"], strict=True):
    week_labels[week] = day.strftime("%b")
if not month_firsts.empty and month_firsts[DATE].dt.year.nunique() > 1:
    for day, week in zip(month_firsts[DATE], month_firsts["week"], strict=True):
        if day.month == 1:
            week_labels[week] = day.strftime("%b %Y")
N_ROWS = len(WEEKDAY_LABELS) + 1  # seven weekday rows plus the month-label row on top

# Summary under the key: total, active days, the longest run of consecutive active days, and the mean
# per active day; a day without data breaks a run like a day without activity
active = calendar["value"].gt(0)
total = float(np.nansum(calendar["value"]))
active_days = int(active.sum())
longest_streak = int(active.groupby((~active).cumsum()).sum().max())
summary_lines = [
    (f"{total:,.{0 if integral else 1}f} {measure} · {active_days} active days", INK, 700),
    (f"Longest streak: {longest_streak} days · {total / max(active_days, 1):.1f} {measure}/active day", INK_MUTED, 400),
]
SUMMARY_FS = 44
CANVAS_W, CANVAS_H = 3200, 1800
KEY_BOX = 56  # side of a color-key swatch

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    # one slot per weekday row and the month row (their cells carry their own colors),
    # then the swatches of the color key
    colors=(BRAND,) * N_ROWS + (EMPTY_COLOR, *BIN_COLORS),
    value_colors=(INK,) * N_ROWS,
    opacity="1",
    opacity_hover="0.75",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    tooltip_font_size=36,
    font_family="DejaVu Sans, Arial, sans-serif",
)

chart = pygal.StackedBar(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title="heatmap-calendar · python · pygal · anyplot.ai",
    y_labels=[{"value": len(WEEKDAY_LABELS) - i - 0.5, "label": day} for i, day in enumerate(WEEKDAY_LABELS)],
    range=(0, N_ROWS - 1 + MONTH_ROW_HEIGHT),
    print_values=True,
    print_zeroes=False,
    show_x_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=N_BINS + 1,
    legend_box_size=KEY_BOX,
    margin=60,
    margin_bottom=round(SUMMARY_FS * 1.35 * len(summary_lines)),  # the summary under the key fills the margin
    spacing=30,
    # Page-colored gutters around every day cell; !important outranks the 1 px stroke pygal's own
    # stylesheet gives every reactive element, which left only a hairline between two weekday rows
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.rect.reactive {{ stroke: {PAGE_BG}; stroke-width: 7px !important; stroke-opacity: 1 !important; }}"
        ".axis .line { stroke: none !important; }",
    ],
)

# Rows stack bottom-up: Sunday first, Monday on top; the hover text lives in each cell's label
for wd in reversed(range(len(WEEKDAY_LABELS))):
    row = calendar[calendar["weekday"] == wd].sort_values("week")
    chart.add(
        None,
        [
            {
                "value": 1,
                "color": color,
                "label": f"{day:%a %b %d, %Y}: " + (f"{v:g} {measure}" if np.isfinite(v) else "no data"),
                "formatter": lambda _: "",
            }
            for day, v, color in zip(row[DATE], row["value"], row["color"], strict=True)
        ],
    )

# Month row on top of the grid: no fill, pygal prints the month name over the week it begins in
chart.add(
    None,
    [
        {"value": MONTH_ROW_HEIGHT, "color": "transparent", "label": label, "formatter": lambda _, m=label: m}
        for label in week_labels
    ],
)

# Color key: pygal's own legend, one entry per level, using the swatch colors from the Style
chart.add(f"0 {measure}", [])
for label in bin_labels:
    chart.add(label, [])

# Summary lines centered on the canvas, right under pygal's color key
svg = chart.render(is_unicode=True)
key_bottom = float(re.search(r'translate\([\d.]+, ([\d.]+)\)" class="legends"', svg).group(1)) + KEY_BOX
summary_svg = "".join(
    f'<text x="{CANVAS_W / 2:.1f}" y="{key_bottom + 30 + SUMMARY_FS * (1 + 1.35 * k):.1f}" text-anchor="middle" '
    f'style="fill:{color};font-size:{SUMMARY_FS}px;font-weight:{weight};font-family:{custom_style.font_family}">'
    + text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # SVG-safe text
    + "</text>"
    for k, (text, color, weight) in enumerate(summary_lines)
)
svg = svg[: svg.rindex("</svg>")] + summary_svg + "</svg>"

# Save
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
