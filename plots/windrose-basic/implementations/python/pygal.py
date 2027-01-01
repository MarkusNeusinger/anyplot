"""anyplot.ai
windrose-basic: Wind Rose Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-25
"""

import math
import os
import sys
from itertools import pairwise

import numpy as np
import pandas as pd


# Avoid import shadowing: remove script directory and cwd from path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_cwd = os.getcwd()
sys.path = [p for p in sys.path if os.path.abspath(p) not in (_script_dir, _cwd, "")]

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Restore path for later operations
sys.path.insert(0, _cwd)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the speed bins are ordered, so they take steps of the imprint_seq marks ramp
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
# Compass sectors clockwise from north, each 45 degrees wide and centered on its bearing
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
# pygal's Radar places point 0 at the top and the rest counter-clockwise. A sector is drawn
# as consecutive points holding one value; the points in the gap between sectors hold 0, which
# pulls the outline straight to the center, so every wedge has radial sides
POINTS_PER_SECTOR = 90  # half a degree per point
SECTOR_GAP = 5  # degrees of page color between neighboring sectors
SPEED_EDGES = [0, 5, 10, 15, np.inf]  # m/s
SPEED_LABELS = ["0-5 m/s", "5-10 m/s", "10-15 m/s", "15+ m/s"]

# Columns: set these to your table's column names
DIRECTION = "Wind direction (deg)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed
FREQUENCY = "Wind from each direction (% of hours)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# One invented year of hourly winds on a mountain pass, where the wind comes mainly from SW and W
np.random.seed(42)
n_observations = 8760  # one year of hourly measurements
# Share of all hours per compass sector (N, NE, E, SE, S, SW, W, NW) and the Weibull scale of its speeds (m/s)
sector_share = [0.03, 0.05, 0.07, 0.03, 0.13, 0.33, 0.23, 0.13]
sector_scale = [4.4, 4.4, 4.4, 4.4, 4.6, 8.3, 8.3, 4.4]
counts = np.round(np.array(sector_share) * n_observations).astype(int)

directions = np.concatenate([np.random.uniform(-22.5, 22.5, n) + 45 * i for i, n in enumerate(counts)])
speeds = np.concatenate([scale * np.random.weibull(2.0, n) for scale, n in zip(sector_scale, counts, strict=True)])
df = pd.DataFrame({DIRECTION: directions % 360, SPEED: np.round(np.minimum(speeds, 27.5), 1)})

# Plot
sector_width = 360 / len(COMPASS)
sector = ((df[DIRECTION] + sector_width / 2) % 360) // sector_width
speed_bin = pd.Series(np.searchsorted(SPEED_EDGES[1:-1], df[SPEED], side="right"), index=df.index).where(
    df[SPEED].notna()
)

# Frequency (% of all observations) per speed bin and sector
share = pd.crosstab(speed_bin, sector).reindex(
    index=range(len(SPEED_LABELS)), columns=range(len(COMPASS)), fill_value=0
)
share = share / share.to_numpy().sum() * 100
share.index = SPEED_LABELS

# Radar point k sits k steps counter-clockwise from north; it takes the value of the sector its bearing lies in
n_points = POINTS_PER_SECTOR * len(COMPASS)
point_bearing = (-np.arange(n_points) * 360 / n_points) % 360
point_sector = (((point_bearing + sector_width / 2) % 360) // sector_width).astype(int)
# Angle of each point from the center of its sector; points inside the gap between sectors draw nothing
offset = (point_bearing + sector_width / 2) % sector_width - sector_width / 2
in_sector = np.abs(offset) <= sector_width / 2 - SECTOR_GAP / 2
# Label only the middle point of each sector, which lies exactly on the compass bearing
direction_labels = [COMPASS[s] if k % POINTS_PER_SECTOR == 0 else "" for k, s in enumerate(point_sector)]

# Cumulative values (calmest bin innermost) for stacked rendering, one value per radar point
cumulative = share.cumsum().round(2)
by_point = cumulative.to_numpy()[:, point_sector] * in_sector

# Round the radial max up to a clean multiple of 5 for a tidier axis
radial_max = math.ceil(np.nanmax(by_point) / 5) * 5
# Rings every 10 % up to the longest spoke
ring_labels = [{"value": r, "label": f"{r}%"} for r in range(10, int(np.nanmax(by_point)) + 1, 10)]

# Strongest bin is drawn first (outermost), so its color comes first
bin_colors = [ramp_color(SEQ_MARKS, i / (len(SPEED_LABELS) - 1)) for i in reversed(range(len(SPEED_LABELS)))]

# Custom style — sizing tuned for the 2400x2400 square canvas (see
# prompts/library/pygal.md "Sizing + Theme for 3200x1800 px"; same pixel
# area as the square format, so the same unitless values apply)
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=bin_colors,
    title_font_size=66,
    label_font_size=50,
    major_label_font_size=50,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.95,
    guide_stroke_width=1,
)

# Create radar chart (wind rose)
chart = pygal.Radar(
    width=2400,
    height=2400,
    style=custom_style,
    title="windrose-basic · python · pygal · anyplot.ai",
    x_title=FREQUENCY,
    x_label_rotation=0.01,  # pygal turns the compass letters with their spoke unless a rotation is set
    css=[
        "file://style.css",
        "file://graph.css",
        # A page-colored outline gives the thin gap between speed ranges
        f"inline:.series .line {{ stroke: {PAGE_BG}; stroke-width: 5px; stroke-opacity: 1; }}",
        # A hidden inner range would leave its outer neighbor drawn as a running total from the center
        "inline:.legends .legend { pointer-events: none; }",
        # Axis labels would answer the pointer with their raw position: only the data answers
        "inline:.axis { pointer-events: none; }",
    ],
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=40,
    fill=True,
    stroke=True,
    show_dots=False,
    inner_radius=0.05,
    truncate_legend=-1,
    margin=90,
    margin_top=120,
    margin_bottom=120,
    margin_left=28,
    margin_right=28,
    spacing=30,
    show_y_guides=True,
    show_x_guides=False,
    range=(0, radial_max),
)

# Set direction labels
chart.x_labels = direction_labels
# Only the compass labels are major; pygal draws a spoke and a label for major labels alone
chart.x_labels_major = COMPASS
chart.show_minor_x_labels = False
chart.y_labels = ring_labels

# Add series from strongest to calmest (drawing order)
# This creates proper visual stacking with each layer visible
#
# pygal hangs its tooltip on dots, so each point of a sector carries an invisible one whose text
# names the direction and the bin's own share; points in the gap between sectors get none
own_share = share.to_numpy()[:, point_sector]
for i in reversed(range(len(SPEED_LABELS))):
    points = [
        {
            "value": float(total),
            "label": f"{COMPASS[s]}: {own:.1f} % of hours, running total",
            "node": {"r": 9 if inside else 0, "opacity": 0},
        }
        for total, own, s, inside in zip(by_point[i], own_share[i], point_sector, in_sector, strict=True)
    ]
    chart.add(SPEED_LABELS[i], points, show_dots=True)

# Save outputs
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
