""" anyplot.ai
scatter-shot-chart: Basketball Shot Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_density2d,
    geom_path,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_alpha_identity,
    scale_color_identity,
    scale_fill_identity,
    scale_shape_identity,
    scale_size_identity,
    theme,
    theme_void,
    xlim,
    ylim,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — made = position 1 (green), missed = position 5 (red, semantic: bad outcome)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MADE_COLOR = IMPRINT_PALETTE[0]
MISSED_COLOR = IMPRINT_PALETTE[4]

# Court visual tokens (domain element — warm hardwood tone, theme-variant)
COURT_COLOR = "#E8DCC8" if THEME == "light" else "#2A2318"
LINE_COLOR = "#5A5048" if THEME == "light" else "#8A7E72"

# Constants: NBA half-court, in feet from the basket center
COURT_HALF_WIDTH = 25  # 50 ft wide
COURT_DEPTH = 47  # baseline to half-court line
THREE_PT_RADIUS = 23.75  # three-point arc at the top
CORNER_THREE_X = 22  # corner three-point sidelines
BASELINE_Y = -5.25  # the rim sits 5.25 ft in front of the baseline; the basket is the origin
BACKBOARD_Y = -1.25  # backboard 4 ft in front of the baseline
PAINT_HALF_WIDTH = 8  # 16 ft wide key
FREE_THROW_Y = 13.75  # free-throw line, 15 ft from the backboard
FREE_THROW_RADIUS = 6
RESTRICTED_RADIUS = 4
RIM_Y = 0.0
THETA_CORNER = np.arccos(CORNER_THREE_X / THREE_PT_RADIUS)  # angle where the corner sidelines meet the arc
ARC_JOIN_Y = THREE_PT_RADIUS * np.sin(THETA_CORNER)
ZONE_ORDER = ["Paint", "Mid-Range", "Above the break 3", "Corner 3"]
ZONE_LABEL_POS = {
    "Paint": (0.0, -4.4),  # behind the backboard, below the lowest contour, where no shot lands
    "Mid-Range": (0.0, 21.7),  # between the free-throw circle and the arc, kept free of shots
    "Above the break 3": (0.0, 35.0),  # between the deepest threes and the headline
    "Corner 3": (-18.5, -7.3),  # just below the baseline
}
TWO_POINTER_TYPE, THREE_POINTER_TYPE, FREE_THROW_TYPE = "2-pointer", "3-pointer", "free-throw"  # the spec's shot_type
MADE_SIZE, MISSED_SIZE = 3.0, 2.5
SHOT_ALPHA = 0.7
CONTOUR_ALPHA = 0.3 if THEME == "light" else 0.55  # the contours need more opacity on the dark court
CIRCLE_SHAPE, CROSS_SHAPE = 21, 4

# Columns: set these to your table's column names
X = "x"  # role: x
Y = "y"  # role: y
MADE = "made"  # role: made
SHOT_TYPE = "shot_type"  # role: shot_type

# Data: replace this block with your own table, for example df = pd.read_csv("shots.csv")
rng = np.random.default_rng(42)
n_oversample = 4000

# Paint: 2-pointers inside the 16 ft lane, piled up toward the rim (64 of 119 made)
paint_x = rng.normal(0, 3.3, n_oversample)
paint_y = np.abs(rng.normal(0, 4.8, n_oversample)) + 0.3
keep = (np.abs(paint_x) < PAINT_HALF_WIDTH - 0.4) & (paint_y < FREE_THROW_Y - 1.5)
paint = (TWO_POINTER_TYPE, paint_x[keep][:119], paint_y[keep][:119], 64)

# Mid-range: 2-pointers outside the lane and inside the arc; the band above the free-throw circle stays empty for its label
mid_x = rng.normal(0, 11, n_oversample)
mid_y = rng.uniform(0, 20, n_oversample)
mid_dist = np.hypot(mid_x, mid_y)
in_lane = (np.abs(mid_x) <= PAINT_HALF_WIDTH) & (mid_y <= FREE_THROW_Y)
keep = (mid_dist < THREE_PT_RADIUS - 1.5) & (np.abs(mid_x) < CORNER_THREE_X - 0.5) & ~in_lane
keep &= ~((np.abs(mid_x) < 7) & (mid_y > 19))
mid = (TWO_POINTER_TYPE, mid_x[keep][:122], mid_y[keep][:122], 49)

# Above the break: 3-pointers beyond the arc, between the corner sections
arc_r = THREE_PT_RADIUS + 0.5 + rng.gamma(2, 1.6, n_oversample)
arc_theta = np.radians(rng.uniform(32, 148, n_oversample))
keep = arc_r < 32.2
above_x, above_y = arc_r * np.cos(arc_theta), arc_r * np.sin(arc_theta)
above = (THREE_POINTER_TYPE, above_x[keep][:81], above_y[keep][:81], 25)

# Corner 3: beyond the 22 ft sidelines, 9 on the left and 8 on the right
corner_x = np.array([-1] * 9 + [1] * 8) * rng.uniform(CORNER_THREE_X + 0.5, COURT_HALF_WIDTH - 0.5, 17)
corner = (THREE_POINTER_TYPE, corner_x, rng.uniform(0, ARC_JOIN_Y - 0.5, 17), 5)

# Free throws: 8 of 11 go in
ft = (FREE_THROW_TYPE, rng.normal(0, 0.15, 11), FREE_THROW_Y + rng.normal(0, 0.15, 11), 8)

rows = []
for shot_kind, gx, gy, n_makes in (paint, mid, above, corner, ft):
    outcome = np.zeros(len(gx), dtype=bool)
    outcome[rng.permutation(len(gx))[:n_makes]] = True
    rows.append(pd.DataFrame({X: gx, Y: gy, MADE: outcome, SHOT_TYPE: shot_kind}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
n_shots = len(df)
made = df[MADE].fillna(False).to_numpy(dtype=bool)
n_made = int(made.sum())
n_missed = n_shots - n_made

# Field goals count 2- and 3-pointers; free throws get a line of their own
is_free_throw = (df[SHOT_TYPE] == FREE_THROW_TYPE).to_numpy()
n_fg, n_fg_made = int((~is_free_throw).sum()), int(made[~is_free_throw].sum())
n_ft, n_ft_made = int(is_free_throw.sum()), int(made[is_free_throw].sum())

# Zone of each shot, derived from position and shot type
is_corner = ((df[X].abs() > CORNER_THREE_X) & (df[Y] < ARC_JOIN_Y)).to_numpy()
is_three = (df[SHOT_TYPE] == THREE_POINTER_TYPE).to_numpy()
is_lane = ((df[X].abs() <= PAINT_HALF_WIDTH) & (df[Y] <= FREE_THROW_Y)).to_numpy()
zone = np.select(
    [is_free_throw, is_three & is_corner, is_three, is_lane],
    ["Free Throw", "Corner 3", "Above the break 3", "Paint"],
    default="Mid-Range",
)

# Pre-mapped visual columns for the identity scales
RESULT, COLOR, SIZE, SHAPE, LABEL, ZONE, POSITION = (
    "result",
    "color",
    "point_size",
    "point_shape",
    "label",
    "zone",
    "position",
)
shots = df.copy()
shots[RESULT] = np.where(made, "Made", "Missed")
shots[COLOR] = np.where(made, MADE_COLOR, MISSED_COLOR)
shots[SIZE] = np.where(made, MADE_SIZE, MISSED_SIZE)
shots[SHAPE] = np.where(made, CIRCLE_SHAPE, CROSS_SHAPE)  # circle vs X
shots[ZONE] = zone
shots[POSITION] = [f"({px:.1f}, {py:.1f})" for px, py in zip(df[X], df[Y], strict=True)]
shots_made = shots[shots[MADE]]

zone_rows = []
for z in ZONE_ORDER:
    in_zone = zone == z
    if in_zone.any():
        pct = made[in_zone].sum() / in_zone.sum() * 100
        zone_rows.append(
            {X: ZONE_LABEL_POS[z][0], Y: ZONE_LABEL_POS[z][1], LABEL: f"{z} {pct:.0f}% ({int(in_zone.sum())})"}
        )
zone_annotations = pd.DataFrame(zone_rows)

# Court geometry
# The arc runs from the right corner sideline over the top to the left one, centred on the rim
theta_three = np.linspace(THETA_CORNER, np.pi - THETA_CORNER, 100)
three_arc = pd.DataFrame({X: THREE_PT_RADIUS * np.cos(theta_three), Y: THREE_PT_RADIUS * np.sin(theta_three)})
theta_upper = np.linspace(0, np.pi, 60)
ft_arc = pd.DataFrame(
    {X: FREE_THROW_RADIUS * np.cos(theta_upper), Y: FREE_THROW_Y + FREE_THROW_RADIUS * np.sin(theta_upper)}
)
theta_lower = np.linspace(np.pi, 2 * np.pi, 60)
ft_dash = pd.DataFrame(
    {X: FREE_THROW_RADIUS * np.cos(theta_lower), Y: FREE_THROW_Y + FREE_THROW_RADIUS * np.sin(theta_lower)}
)
theta_restricted = np.linspace(0, np.pi, 40)
restricted = pd.DataFrame(
    {X: RESTRICTED_RADIUS * np.cos(theta_restricted), Y: RESTRICTED_RADIUS * np.sin(theta_restricted)}
)

XMIN, YMIN, XMAX, YMAX = "xmin", "ymin", "xmax", "ymax"
XEND, YEND = "xend", "yend"
COURT_TOP = BASELINE_Y + COURT_DEPTH
PAD_X, PAD_BOTTOM, PAD_TOP = 1, 7.0, 0.75  # the band below the baseline holds the corner label and the legend
page_rect = pd.DataFrame(
    {
        XMIN: [-COURT_HALF_WIDTH - PAD_X],
        YMIN: [BASELINE_Y - PAD_BOTTOM],
        XMAX: [COURT_HALF_WIDTH + PAD_X],
        YMAX: [COURT_TOP + PAD_TOP],
    }
)
court_rect = pd.DataFrame({XMIN: [-COURT_HALF_WIDTH], YMIN: [BASELINE_Y], XMAX: [COURT_HALF_WIDTH], YMAX: [COURT_TOP]})
paint_rect = pd.DataFrame(
    {XMIN: [-PAINT_HALF_WIDTH], YMIN: [BASELINE_Y], XMAX: [PAINT_HALF_WIDTH], YMAX: [FREE_THROW_Y]}
)
corner_lines = pd.DataFrame(
    {
        X: [-CORNER_THREE_X, CORNER_THREE_X],
        Y: [BASELINE_Y, BASELINE_Y],
        XEND: [-CORNER_THREE_X, CORNER_THREE_X],
        YEND: [ARC_JOIN_Y, ARC_JOIN_Y],
    }
)
backboard = pd.DataFrame({X: [-3], Y: [BACKBOARD_Y], XEND: [3], YEND: [BACKBOARD_Y]})  # 6 ft wide
rim = pd.DataFrame({X: [0], Y: [RIM_Y]})

# Manual legend below the court: made, missed and the density contours of made shots
legend_y = BASELINE_Y - 5.2
legend_marks = pd.DataFrame(
    {
        X: [-23.0, -8.5],
        Y: [legend_y, legend_y],
        COLOR: [MADE_COLOR, MISSED_COLOR],
        SHAPE: [CIRCLE_SHAPE, CROSS_SHAPE],
        SIZE: [MADE_SIZE, MISSED_SIZE],
    }
)
legend_contour = pd.DataFrame({X: [4.5], Y: [legend_y], XEND: [7.5], YEND: [legend_y]})
legend_text = pd.DataFrame(
    {X: [-21.5, -7.0, 8.5], Y: [legend_y] * 3, LABEL: [f"Made ({n_made})", f"Missed ({n_missed})", "Made-shot density"]}
)
fg_line = f"FG: {n_fg_made / max(n_fg, 1) * 100:.1f}% · {n_fg_made}/{n_fg}"
ft_line = f"FT: {n_ft_made / max(n_ft, 1) * 100:.1f}% · {n_ft_made}/{n_ft}"
summary = pd.DataFrame({X: [0], Y: [COURT_TOP - 2.6], LABEL: [f"{fg_line}\n{ft_line}"]})

# Title — 51 chars, under the 67-char baseline so size 16 fits
title = "scatter-shot-chart · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

plot = (
    ggplot()
    # Outer background (page surface)
    + geom_rect(aes(xmin=XMIN, ymin=YMIN, xmax=XMAX, ymax=YMAX), data=page_rect, fill=PAGE_BG, color=PAGE_BG)
    # Court surface
    + geom_rect(
        aes(xmin=XMIN, ymin=YMIN, xmax=XMAX, ymax=YMAX), data=court_rect, fill=COURT_COLOR, color=LINE_COLOR, size=1.2
    )
    # Paint / key area
    + geom_rect(
        aes(xmin=XMIN, ymin=YMIN, xmax=XMAX, ymax=YMAX),
        data=paint_rect,
        fill="rgba(0,0,0,0)",
        color=LINE_COLOR,
        size=1.0,
    )
    # Corner three-point sidelines
    + geom_segment(aes(x=X, y=Y, xend=XEND, yend=YEND), data=corner_lines, color=LINE_COLOR, size=1.0)
    # Three-point arc
    + geom_path(data=three_arc, mapping=aes(x=X, y=Y), color=LINE_COLOR, size=1.0)
    # Free-throw circle (solid top, dashed bottom)
    + geom_path(data=ft_arc, mapping=aes(x=X, y=Y), color=LINE_COLOR, size=1.0)
    + geom_path(data=ft_dash, mapping=aes(x=X, y=Y), color=LINE_COLOR, size=0.6, linetype="dashed")
    # Restricted area arc
    + geom_path(data=restricted, mapping=aes(x=X, y=Y), color=LINE_COLOR, size=1.0)
    # Backboard
    + geom_segment(aes(x=X, y=Y, xend=XEND, yend=YEND), data=backboard, color=LINE_COLOR, size=2.0)
    # Rim
    + geom_point(aes(x=X, y=Y), data=rim, color=LINE_COLOR, size=3, shape=1)
    # Density contours for made shots — shows hot zones
    + geom_density2d(
        data=shots_made,
        mapping=aes(x=X, y=Y),
        color=MADE_COLOR,
        alpha=CONTOUR_ALPHA,
        size=0.7,
        bins=6,
        show_legend=False,
    )
    # Shot data with lets-plot interactive tooltips
    + geom_point(
        data=shots,
        mapping=aes(x=X, y=Y, color=COLOR, fill=COLOR, size=SIZE, shape=SHAPE),
        stroke=0.8,
        alpha=SHOT_ALPHA,
        tooltips=layer_tooltips().line(f"@{RESULT} @{SHOT_TYPE}").line(f"Zone: @{ZONE}").line(f"Position: @{POSITION}"),
    )
    # Zone FG% annotations — positioned in sparse court areas to minimize overlap
    + geom_text(data=zone_annotations, mapping=aes(x=X, y=Y, label=LABEL), size=3.8, color=INK, fontface="bold")
    # Overall FG% summary
    + geom_text(data=summary, mapping=aes(x=X, y=Y, label=LABEL), size=5, color=INK, fontface="bold")
    # Legend markers and labels
    + geom_point(
        aes(x=X, y=Y, color=COLOR, fill=COLOR, shape=SHAPE, size=SIZE),
        data=legend_marks,
        stroke=0.8,
        alpha=SHOT_ALPHA,
        tooltips="none",
    )
    + geom_segment(
        aes(x=X, y=Y, xend=XEND, yend=YEND), data=legend_contour, color=MADE_COLOR, alpha=CONTOUR_ALPHA + 0.15, size=0.9
    )
    + geom_text(data=legend_text, mapping=aes(x=X, y=Y, label=LABEL), size=4, color=INK_SOFT, hjust=0)
    + scale_color_identity()
    + scale_fill_identity()
    + scale_size_identity()
    + scale_shape_identity()
    + scale_alpha_identity()
    + coord_fixed(ratio=1)
    + xlim(-COURT_HALF_WIDTH - PAD_X, COURT_HALF_WIDTH + PAD_X)
    + ylim(BASELINE_Y - PAD_BOTTOM, COURT_TOP + PAD_TOP)
    + labs(title=title)
    + theme_void()
    + theme(
        plot_title=element_text(size=title_size, hjust=0.5, color=INK, face="bold"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[12, 6, 4, 6],
    )
    + ggsize(600, 600)
)
# The fixed aspect leaves the canvas edges transparent: a one-panel grid paints them in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save — square canvas: ggsize(600, 600) × scale=4 → 2400×2400 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
