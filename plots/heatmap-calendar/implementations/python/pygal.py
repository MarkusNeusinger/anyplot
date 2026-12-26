"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-06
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
N_BINS = 4  # training levels above zero in the color key
MONTH_ROW_HEIGHT = 1.0  # height of the month-label row above each grid, in cell rows
TITLE = "Training Minutes per Day · heatmap-calendar · python · pygal · anyplot.ai"
UNIT = "min"
ZERO_LABEL = "Rest day"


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


def hover(day, v):
    """The tooltip text of one day cell, None for a day outside the data."""
    text = f"{day:%a, %b} {day.day}, {day:%Y}"
    return None if not np.isfinite(v) else f"{text}: {ZERO_LABEL.lower()}" if v <= 0 else f"{text}: {v:g} {UNIT}"


# Columns: set these to your table's column names
DATE = "Date"  # role: date
MINUTES = "Training minutes"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("training.csv", parse_dates=["Date"])
# An invented habit tracker, January 2024 to December 2025: a build-up to a race each late April,
# rest days on Mondays and Fridays, and two ill weeks in February 2025
rng = np.random.default_rng(42)
dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
race_days = {y: max(d for d in pd.date_range(f"{y}-04-01", f"{y}-04-30") if d.weekday() == 5) for y in (2024, 2025)}
minutes = []
for day in dates:
    race = race_days[day.year]
    build = np.clip((day - pd.Timestamp(day.year, 1, 1)).days / (race - pd.Timestamp(day.year, 1, 1)).days, 0, 1)
    level = 38 + 62 * build**1.3  # slow build-up to the race
    days_after = (day - race).days
    if 0 < days_after <= 7:
        level = 22  # recovery week
    elif days_after > 7:
        level = 46 - 6 * np.cos(2 * np.pi * (day.day_of_year - race.day_of_year) / 365)  # steady year, easier in winter
    elif -7 <= days_after < 0:
        level *= 0.65  # taper
    level *= {0: 0, 1: 1.0, 2: 0.9, 3: 1.1, 4: 0, 5: 1.3, 6: 1.0}[day.weekday()]  # long sessions on Saturday
    value = int(np.clip(round(rng.normal(level, 7)), 6, 120)) if level > 0 else 0
    minutes.append(120 if days_after == 0 else value)
minutes = np.array(minutes)
ill = (dates >= "2025-02-10") & (dates <= "2025-02-23")
minutes = np.where(ill, 0, minutes)
df = pd.DataFrame({DATE: dates, MINUTES: minutes})

# Plot: reads only df and the constants above
days = pd.to_datetime(df[DATE]).dt.normalize()
daily = df[MINUTES].groupby(days).sum(min_count=1)
years = sorted(daily.index.year.unique())

# One calendar per year, each from the Monday of its first day to the Sunday of its last day;
# days outside the year (and days without data) stay NaN, so their cells are blank
grids = []
month_labels = []
for year in years:
    in_year = daily[daily.index.year == year]
    start = in_year.index.min() - pd.Timedelta(days=in_year.index.min().weekday())
    end = in_year.index.max() + pd.Timedelta(days=6 - in_year.index.max().weekday())
    grid = pd.DataFrame({DATE: pd.date_range(start, end, freq="D")})
    grid["value"] = grid[DATE].map(in_year).astype(float)
    grid["week"] = (grid[DATE] - start).dt.days // 7
    grid["weekday"] = grid[DATE].dt.day_of_week
    grids.append(grid)
n_weeks = max(int(g["week"].max()) + 1 for g in grids)

# Non-overlapping value bins above zero, each colored by its midpoint on the ramp
hi = float(max(g["value"].max() for g in grids))
step = math.ceil(hi / N_BINS / 5) * 5
edges = np.arange(N_BINS + 1) * float(step)
bin_labels = [f"{math.floor(a) + 1}-{math.floor(b)} {UNIT}" for a, b in pairwise(edges)]
# The lowest level starts at 0.3 on the ramp so it stays clear of the neutral rest-day cells in both themes
BIN_COLORS = [ramp_color(SEQ_FIELDS, 0.3 + 0.7 * i / max(N_BINS - 1, 1)) for i in range(N_BINS)]

# Rest days: a neutral tint between page and muted ink, distinct from the lowest bin
bg_rgb = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)])
muted_rgb = np.array([int(INK_MUTED[i : i + 2], 16) for i in (1, 3, 5)])
EMPTY_COLOR = "#" + "".join(f"{c:02X}" for c in np.round(bg_rgb + (muted_rgb - bg_rgb) * 0.28).astype(int))
BLANK_STYLE = "fill: transparent; stroke: transparent; pointer-events: none"  # no hover on blank cells

for grid in grids:
    values = grid["value"].to_numpy()
    bin_idx = np.clip(np.searchsorted(edges, values, side="left") - 1, 0, N_BINS - 1)
    grid["color"] = [
        "transparent" if not np.isfinite(v) else EMPTY_COLOR if v <= 0 else BIN_COLORS[b]
        for v, b in zip(values, bin_idx, strict=True)
    ]

    grid["label"] = [hover(day, v) for day, v in zip(grid[DATE], values, strict=True)]
    # Month names on the week column where each month's first day falls
    firsts = grid[(grid[DATE].dt.day == 1) & grid["value"].notna()]
    labels = [""] * n_weeks
    for day, week in zip(firsts[DATE], firsts["week"], strict=True):
        labels[week] = day.strftime("%b")
    month_labels.append(labels)

N_ROWS = len(grids) * (len(WEEKDAY_LABELS) + 1)  # seven weekday rows plus a month row per year
BLOCK = len(WEEKDAY_LABELS) + MONTH_ROW_HEIGHT  # height of one year, in cell rows
CANVAS_W, CANVAS_H = 3200, 1800
KEY_BOX = 56  # side of a color-key swatch
MARGIN_X = 40
MARGIN_LEFT = 120  # room for the year at the left of each calendar
MARGIN_TOP, MARGIN_BOTTOM = 300, 300  # centre the square-tiled calendars vertically on the canvas

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    # one slot per weekday row and month row (their cells carry their own colors),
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
    title=TITLE,
    y_labels=[
        {"value": b * BLOCK + len(WEEKDAY_LABELS) - i - 0.5, "label": day}
        for b in range(len(grids))
        for i, day in enumerate(WEEKDAY_LABELS)
    ],
    range=(0, len(grids) * BLOCK),
    print_values=True,
    print_zeroes=False,
    show_x_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=N_BINS + 1,
    legend_box_size=KEY_BOX,
    margin_left=MARGIN_LEFT,
    margin_right=MARGIN_X,
    margin_top=MARGIN_TOP,
    margin_bottom=MARGIN_BOTTOM,
    spacing=12,
    # Page-colored gutters around every day cell; !important outranks the 1 px stroke pygal's own
    # stylesheet gives every reactive element. The key ignores clicks (no hiding of a level)
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.rect.reactive {{ stroke: {PAGE_BG}; stroke-width: 7px !important; stroke-opacity: 1 !important; }}"
        ".axis .line { stroke: none !important; }"
        ".legends { pointer-events: none; }",
    ],
)

# Rows stack bottom-up: the last year first, within a year Sunday first and Monday on top, then its month row
for grid, labels in zip(reversed(grids), reversed(month_labels), strict=True):
    for wd in reversed(range(len(WEEKDAY_LABELS))):
        row = grid[grid["weekday"] == wd].sort_values("week")
        cells = []
        for color, label in zip(row["color"], row["label"], strict=True):
            cell = {"value": 1, "formatter": lambda _: ""}
            if label is None:
                cell["style"] = BLANK_STYLE
            else:
                cell.update(color=color, label=label)
            cells.append(cell)
        chart.add(None, cells + [{"value": 1, "style": BLANK_STYLE}] * (n_weeks - len(cells)))
    chart.add(
        None, [{"value": MONTH_ROW_HEIGHT, "style": BLANK_STYLE, "formatter": lambda _, m=label: m} for label in labels]
    )

# Color key: pygal's own legend, one entry per level, using the swatch colors from the Style
chart.add(ZERO_LABEL, [])
for label in bin_labels:
    chart.add(label, [])

svg = chart.render(is_unicode=True)

# Each year named at the left of its own calendar, centered on its seven weekday rows
plot_y = float(re.search(r'translate\([\d.]+, ([\d.]+)\)" class="plot"', svg).group(1))
cell_boxes = [
    (float(y), float(h))
    for y, h in re.findall(r'<rect x="[-\d.e]+" y="([-\d.e]+)"[^>]*height="([-\d.e]+)" class="rect reactive', svg)
]
row_h = cell_boxes[0][1]  # the first series is the last year's Sunday row: one unit high
plot_bottom = max(y + h for y, h in cell_boxes)
year_svg = "".join(
    f'<text transform="translate({MARGIN_X + 40}, {plot_y + plot_bottom - (b * BLOCK + 3.5) * row_h:.1f}) rotate(-90)" '
    f'text-anchor="middle" style="fill:{INK};font-size:66px;font-weight:700;font-family:{custom_style.font_family}">'
    f"{year}</text>"
    for b, year in enumerate(reversed(years))
)
svg = svg[: svg.rindex("</svg>")] + year_svg + "</svg>"

# Save
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
