"""anyplot.ai
scatter-shot-chart: Basketball Shot Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Prevent self-import: when Python runs plotnine.py its own directory lands on
# sys.path[0], shadowing the real plotnine library.  Remove it before the import.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_rect,
    ggplot,
    labs,
    scale_color_manual,
    scale_shape_manual,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic assignment
MADE_COLOR = "#009E73"  # brand green (made = success)
MISSED_COLOR = "#AE3030"  # matte red (miss = failure)
COURT_COLOR = INK_MUTED
PAINT_FILL = "#DDCC77"  # Imprint amber — subtle hardwood zone tint

# Constants
# NBA half-court dimensions (feet, basket center at origin)
BASELINE_Y = -5.25  # baseline is 5.25 ft behind basket rim
HALFCOURT_Y = 41.75  # half-court line from basket
HALF_WIDTH = 25.0  # the court is 50 ft wide
THREE_R = 23.75  # three-point arc radius
CORNER_X = 22.0  # x where corner three meets the arc
CORNER_BREAK_Y = float(np.sqrt(THREE_R**2 - CORNER_X**2))  # ~8.95 ft
FT_Y = 13.75  # free-throw line distance from basket
FT_R = 6.0  # free-throw circle radius
PAINT_W = 8.0  # half-width of the 16 ft key/paint
BACKBOARD_Y = -1.25  # backboard (4 ft from baseline)
BACKBOARD_HALF_W = 3.0  # the backboard is 6 ft wide
VIEW_Y_MIN = -9.0  # room below the baseline for the corner-three callouts

# Zone callouts: label text and a spot of free floor in or beside each zone
ZONE_LABELS = {
    "paint": ("Paint", 0.0, -3.25),  # behind the backboard
    "mid_l": ("Mid-range", -15.0, -2.5),  # beside the lane, near the baseline
    "mid_r": ("Mid-range", 15.0, -2.5),
    "top3": ("Top 3", 0.0, 33.0),  # above the top-of-the-key shots
    "wing_l": ("Wing 3", -19.0, 24.5),  # above the wing shots
    "wing_r": ("Wing 3", 19.0, 24.5),
    "corner_l": ("Corner 3", -20.5, -7.5),  # below the baseline
    "corner_r": ("Corner 3", 20.5, -7.5),
    "ft": ("Free throws", 0.0, 17.5),  # upper half of the free-throw circle
}

# Columns: set these to your table's column names
X_FT = "x (ft)"  # role: x
Y_FT = "y (ft)"  # role: y
MADE = "made"  # role: made
SHOT_TYPE = "shot_type"  # role: shot_type
ZONE = "zone"  # role: extra
OUTCOME = "outcome"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("shots.csv")
_rng = np.random.default_rng(42)

# (x_center, y_center, x_std, y_std, n, fg_pct, shot_type)
_spot_specs = [
    (0, 4.0, 4.0, 3.0, 90, 0.62, "2-pointer"),
    (-13, 12.0, 2.5, 3.5, 45, 0.41, "2-pointer"),
    (13, 12.0, 2.5, 3.5, 45, 0.41, "2-pointer"),
    (-22.8, 2.0, 0.5, 1.8, 25, 0.44, "3-pointer"),
    (22.8, 2.0, 0.5, 1.8, 25, 0.27, "3-pointer"),
    (0.0, FT_Y, 0.2, 0.2, 20, 0.80, "free-throw"),
]
# (angle_deg, angle_std, radius, radius_std, n, fg_pct, shot_type): three-pointers around the arc
_arc_specs = [
    (90, 13, 25.5, 1.3, 65, 0.37, "3-pointer"),
    (38, 5, 25.5, 1.3, 30, 0.34, "3-pointer"),
    (142, 5, 25.5, 1.3, 30, 0.34, "3-pointer"),
]

_parts = []
for _xc, _yc, _xs, _ys, _n, _fg, _stype in _spot_specs:
    _parts.append((_rng.normal(_xc, _xs, _n), _rng.normal(_yc, _ys, _n), _rng.random(_n) < _fg, _stype, _n))
for _ang, _ang_std, _rad, _rad_std, _n, _fg, _stype in _arc_specs:
    _theta = np.radians(_rng.normal(_ang, _ang_std, _n))
    _r = _rng.normal(_rad, _rad_std, _n)
    _parts.append((_r * np.cos(_theta), _r * np.sin(_theta), _rng.random(_n) < _fg, _stype, _n))

df = pd.DataFrame(
    {
        X_FT: np.concatenate([p[0] for p in _parts]),
        Y_FT: np.concatenate([p[1] for p in _parts]),
        MADE: np.concatenate([p[2] for p in _parts]),
        SHOT_TYPE: np.concatenate([[p[3]] * p[4] for p in _parts]),
    }
)

# Keep only shots that lie on the court, not behind the backboard, and whose place fits their type
_x, _y = df[X_FT], df[Y_FT]
_beyond_line = (_x.abs() >= CORNER_X) | (np.hypot(_x, _y) >= THREE_R)
_fits_type = (df[SHOT_TYPE] == "free-throw") | (df[SHOT_TYPE] == np.where(_beyond_line, "3-pointer", "2-pointer"))
_behind_board = (_x.abs() <= PAINT_W) & (_y < BACKBOARD_Y)
_on_court = _x.between(-HALF_WIDTH, HALF_WIDTH) & _y.between(BASELINE_Y, HALFCOURT_Y)
df = df[_fits_type & ~_behind_board & _on_court].reset_index(drop=True)

# Zone follows from position and shot type
_x, _y = df[X_FT], df[Y_FT]
_two, _three = df[SHOT_TYPE] == "2-pointer", df[SHOT_TYPE] == "3-pointer"
_corner = _three & (_x.abs() >= CORNER_X) & (_y < CORNER_BREAK_Y)
_top = _three & ~_corner & (_x.abs() <= _y)
df[ZONE] = np.select(
    [
        df[SHOT_TYPE] == "free-throw",
        _two & (_x.abs() <= PAINT_W) & (_y <= FT_Y),
        _two & (_x < 0),
        _two,
        _corner & (_x < 0),
        _corner,
        _top,
        _three & (_x < 0),
    ],
    ["ft", "paint", "mid_l", "mid_r", "corner_l", "corner_r", "top3", "wing_l"],
    default="wing_r",
)

# Plot: reads only df and the constants above
df[OUTCOME] = df[MADE].map({True: "Made", False: "Missed"})

# Court geometry — one DataFrame per segment, combined for geom_path
_segs = []

# Outer boundary
_segs.append(pd.DataFrame({"cx": [-HALF_WIDTH, HALF_WIDTH], "cy": [BASELINE_Y] * 2, "seg": "baseline"}))
_segs.append(pd.DataFrame({"cx": [HALF_WIDTH] * 2, "cy": [BASELINE_Y, HALFCOURT_Y], "seg": "side_r"}))
_segs.append(pd.DataFrame({"cx": [-HALF_WIDTH] * 2, "cy": [BASELINE_Y, HALFCOURT_Y], "seg": "side_l"}))
_segs.append(pd.DataFrame({"cx": [-HALF_WIDTH, HALF_WIDTH], "cy": [HALFCOURT_Y] * 2, "seg": "halfcourt"}))

# Paint / key rectangle
_segs.append(pd.DataFrame({"cx": [-PAINT_W] * 2, "cy": [BASELINE_Y, FT_Y], "seg": "paint_l"}))
_segs.append(pd.DataFrame({"cx": [PAINT_W] * 2, "cy": [BASELINE_Y, FT_Y], "seg": "paint_r"}))
_segs.append(pd.DataFrame({"cx": [-PAINT_W, PAINT_W], "cy": [FT_Y] * 2, "seg": "ft_line"}))

# Free-throw circle upper half
_a = np.linspace(0, np.pi, 60)
_segs.append(pd.DataFrame({"cx": FT_R * np.cos(_a), "cy": FT_Y + FT_R * np.sin(_a), "seg": "ft_upper"}))

# Free-throw circle lower half (dashed in real life — drawn here for context)
_a = np.linspace(np.pi, 2 * np.pi, 60)
_segs.append(pd.DataFrame({"cx": FT_R * np.cos(_a), "cy": FT_Y + FT_R * np.sin(_a), "seg": "ft_lower"}))

# Three-point arc (right corner break to left, sweeping through top)
_theta1 = float(np.arctan2(CORNER_BREAK_Y, CORNER_X))
_theta2 = np.pi - _theta1
_a = np.linspace(_theta1, _theta2, 120)
_segs.append(pd.DataFrame({"cx": THREE_R * np.cos(_a), "cy": THREE_R * np.sin(_a), "seg": "three_arc"}))

# Corner three straight sections
_segs.append(pd.DataFrame({"cx": [CORNER_X] * 2, "cy": [BASELINE_Y, CORNER_BREAK_Y], "seg": "corner_r"}))
_segs.append(pd.DataFrame({"cx": [-CORNER_X] * 2, "cy": [BASELINE_Y, CORNER_BREAK_Y], "seg": "corner_l"}))

# Restricted area arc (4 ft radius)
_a = np.linspace(0, np.pi, 60)
_segs.append(pd.DataFrame({"cx": 4.0 * np.cos(_a), "cy": 4.0 * np.sin(_a), "seg": "restricted"}))

# Basket rim circle (0.75 ft radius)
_a = np.linspace(0, 2 * np.pi, 60)
_segs.append(pd.DataFrame({"cx": 0.75 * np.cos(_a), "cy": 0.75 * np.sin(_a), "seg": "basket"}))

# Backboard
_segs.append(pd.DataFrame({"cx": [-BACKBOARD_HALF_W, BACKBOARD_HALF_W], "cy": [BACKBOARD_Y] * 2, "seg": "backboard"}))

# Half-court center circle (6 ft radius) — only the half inside this court is drawn
_a = np.linspace(np.pi, 2 * np.pi, 60)
_segs.append(pd.DataFrame({"cx": 6.0 * np.cos(_a), "cy": HALFCOURT_Y + 6.0 * np.sin(_a), "seg": "hc_circle"}))

court_df = pd.concat(_segs, ignore_index=True)

# Paint area tint for zone context
paint_rect = pd.DataFrame({"xmin": [-PAINT_W], "xmax": [PAINT_W], "ymin": [BASELINE_Y], "ymax": [FT_Y]})

# Per-zone FG% annotations — computed from the data; a zone without shots gets no label
_zone_fg = df.groupby(ZONE)[MADE].mean()
annot_df = pd.DataFrame(
    [
        {"cx": ax, "cy": ay, "label": f"{name} {_zone_fg[zkey]:.0%}"}
        for zkey, (name, ax, ay) in ZONE_LABELS.items()
        if zkey in _zone_fg.index
    ],
    columns=["cx", "cy", "label"],
)

# Plot — square canvas for 1:1 court geometry (2400×2400 at dpi=400)
_title = "scatter-shot-chart · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Paint zone tint — subtle amber for hardwood spatial context
    + geom_rect(
        data=paint_rect,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=PAINT_FILL,
        color="none",
        alpha=0.12,
    )
    # Court lines
    + geom_path(data=court_df, mapping=aes(x="cx", y="cy", group="seg"), color=COURT_COLOR, size=0.6)
    # Shot markers — color + shape redundant encoding for CVD accessibility
    + geom_point(data=df, mapping=aes(x=X_FT, y=Y_FT, color=OUTCOME, shape=OUTCOME), size=2.0, alpha=0.70)
    + scale_color_manual(values={"Made": MADE_COLOR, "Missed": MISSED_COLOR}, name="")
    + scale_shape_manual(values={"Made": "o", "Missed": "x"}, name="")
    # Per-zone FG% callouts via geom_label (plotnine-native background fill)
    + geom_label(
        data=annot_df,
        mapping=aes(x="cx", y="cy", label="label"),
        color=INK,
        fill=ELEVATED_BG,
        size=8,
        ha="center",
        va="center",
        alpha=0.90,
    )
    + coord_fixed(ratio=1, xlim=(-HALF_WIDTH - 1.5, HALF_WIDTH + 1.5), ylim=(VIEW_Y_MIN, HALFCOURT_Y + 1.0))
    + labs(title=_title, x="", y="")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=13),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_blank(),
        legend_key=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="bottom",
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
