""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-25
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential marks ramp for the render's theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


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


# Constants
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
CLASS_SHAPES = [21, 24, 22, 23]  # filled circle, triangle, square, diamond
PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.13, 0.31, 0.49, 0.73]  # limits between the five phases along the time axis


def hype_curve(t):
    """Expectations along the time axis: a narrow bell for the peak plus a slow logistic rise to the plateau."""
    t = np.asarray(t, dtype=float)
    return 0.04 + 0.92 * np.exp(-(((t - 0.2) / 0.075) ** 2)) + 0.5 / (1 + np.exp(-(t - 0.62) / 0.065))


def two_lines(name, width=16):
    """A name longer than width, broken once at the space that balances its two lines."""
    words = str(name).split()
    if len(str(name)) <= width or len(words) < 2:
        return " ".join(words)
    cuts = [(" ".join(words[:k]), " ".join(words[k:])) for k in range(1, len(words))]
    return "\n".join(min(cuts, key=lambda c: max(len(c[0]), len(c[1]))))


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position along the curve"  # role: position
YEARS_TO_PLATEAU = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("assessment.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Gene drives for invasive rodents",
            "Cloned endangered species",
            "Assisted coral evolution",
            "AI camera-trap identification",
            "eDNA biodiversity surveys",
            "Satellite whale counting",
            "Drone anti-poaching patrols",
            "Acoustic bat deterrents",
            "Bioacoustic bird monitoring",
            "Thermal drone census",
            "GPS wildlife collars",
            "Radio telemetry",
        ],
        POSITION: [0.06, 0.10, 0.155, 0.20, 0.245, 0.28, 0.36, 0.45, 0.56, 0.665, 0.80, 0.92],
        YEARS_TO_PLATEAU: [
            "Over 10 years",
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "Under 2 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
grid = np.linspace(0, 1, 801)
heights = hype_curve(grid)
peak_t = grid[np.argmax(heights)]
after_peak = grid > peak_t
trough_t = grid[after_peak][np.argmin(heights[after_peak])]
peak_h, trough_h = heights.max(), heights[after_peak].min()
curve = pd.DataFrame({POSITION: grid, "Expectations": heights})

step = peak_h * 0.062  # height of one label line in data units
char_w = 0.0084  # width of one label character in time-axis units
gap_x = 0.03  # distance between a marker and a label beside it
edge = 0.012  # clearance between a label and the ends of the time axis
pad = 0.008  # a leader line stops this far short of its label's letters

# A technology without a position has no place on the curve
points = df.dropna(subset=[POSITION]).reset_index(drop=True)
points[POSITION] = points[POSITION].astype(float).clip(0, 1)
points["height"] = hype_curve(points[POSITION])
x = points[POSITION].to_numpy()
height = points["height"].to_numpy()

# Labels move to the side with room; markers stay on the curve:
# left of a rising flank, right of the falling flank, above the peak, below the trough and the plateau
on_plateau = x >= PHASE_LIMITS[-1]
at_peak = ~on_plateau & (np.abs(x - peak_t) <= 0.02)
on_rise = ~on_plateau & ~at_peak & (x < peak_t)
on_recovery = ~on_plateau & (x > trough_t) & (height > trough_h + 0.08 * (peak_h - trough_h))
on_fall = ~at_peak & (x > peak_t) & (x < trough_t) & (height > trough_h + 0.25 * (peak_h - trough_h))
left = on_rise | on_recovery


def set_names(mask, wrap):
    """Break the labels of the masked rows with wrap(name) and measure their lines and width."""
    points.loc[mask, "name"] = points.loc[mask, TECHNOLOGY].map(wrap)
    points["lines"] = (points["name"].str.count("\n") + 1).astype(float)
    points["width"] = points["name"].map(lambda s: max(len(part) for part in s.split("\n"))) * char_w


points["name"] = ""
set_names(points.index == points.index, two_lines)
# A label left of its marker that would leave the time axis is broken once, at its balanced space;
# one that still does not fit goes right of its marker and below the curve instead
too_wide = left & (points["width"].to_numpy() > x - gap_x - edge)
set_names(too_wide, lambda s: two_lines(s, width=0))
lowright = left & (points["width"].to_numpy() > x - gap_x - edge)
set_names(lowright, two_lines)
left = left & ~lowright
right = on_fall
above = at_peak
below = ~(left | right | above | lowright)
width = points["width"].to_numpy()
lines = points["lines"].to_numpy()

# A label below the curve extends toward the nearer end of the plot unless that end is too close
below_left = np.where(x < trough_t, x - 0.012 - width >= edge, x + 0.012 + width > 1 - edge)

points["label_x"] = x
points["label_y"] = height
points["hjust"] = 0.5
points.loc[left, "label_x"] = x[left] - gap_x
points.loc[left, "hjust"] = 1.0
points.loc[right, "label_x"] = x[right] + gap_x
points.loc[right, "hjust"] = 0.0
points.loc[above, "label_y"] = height[above] + step * (lines[above] / 2 + 0.9)
points.loc[below, "label_x"] = (x + np.where(below_left, -0.012, 0.012))[below]
points.loc[below, "hjust"] = np.where(below_left, 1.0, 0.0)[below]
points.loc[below, "label_y"] = height[below] - step * (lines[below] / 2 + 1.1)
points.loc[lowright, "label_x"] = x[lowright] + 0.016
points.loc[lowright, "hjust"] = 0.0
points.loc[lowright, "label_y"] = height[lowright] - step * (lines[lowright] / 2 + 1.1)
points["x_from"] = points["label_x"] - points["width"] * points["hjust"]
points["x_to"] = points["label_x"] + points["width"] * (1 - points["hjust"])

# A label left of a rising flank sits clear above the curve under it
lifted = points[left].apply(
    lambda r: hype_curve(np.linspace(r["x_from"], r["x_to"], 60)).max() + step * (r["lines"] / 2 + 0.3), axis=1
)
points.loc[left, "label_y"] = np.maximum(points.loc[left, "label_y"], lifted)

# A label right of an early marker sits clear below the curve over it, the peak's falling flank included
sunk = points[lowright].apply(
    lambda r: hype_curve(np.linspace(r["x_from"], r["x_to"], 60)).min() - step * (r["lines"] / 2 + 0.3), axis=1
)
points.loc[lowright, "label_y"] = np.minimum(points.loc[lowright, "label_y"], sunk)

# Labels of one flank keep apart: upward along a rise, downward along the fall and below the curve;
# the labels right of the early markers are placed from the highest marker down, under the labels below the curve
for mask, sign, ascending, obstacles in [
    (on_rise & left, 1, True, None),
    (on_recovery, 1, True, None),
    (on_fall, -1, True, None),
    (below, -1, True, None),
    (lowright, -1, False, below),
]:
    placed = [] if obstacles is None else [row for _, row in points[obstacles].iterrows()]
    for idx, row in points[mask].sort_values(POSITION, ascending=ascending).iterrows():
        y = row["label_y"]
        for other in placed:
            if row["x_from"] < other["x_to"] and other["x_from"] < row["x_to"]:
                gap = step * ((other["lines"] + row["lines"]) / 2 + 0.4)
                y = max(y, other["label_y"] + gap) if sign > 0 else min(y, other["label_y"] - gap)
        points.loc[idx, "label_y"] = y
        placed.append(points.loc[idx])

# Leader lines start just outside the label's letters, on the side that faces the marker
points["lead_x"] = points["label_x"] + np.where(points["hjust"] == 1.0, pad, np.where(points["hjust"] == 0.0, -pad, 0))

top = max(peak_h * 1.12, (points["label_y"] + points["lines"] * step / 2).max() + step * 0.5) + step * 1.2
bottom = min(0.0, (points["label_y"] - points["lines"] * step / 2).min() - step * 0.5)

# The four classes of the spec keep their ramp steps whatever the data holds; other class names
# take even steps in the order they appear
present = list(dict.fromkeys(points[YEARS_TO_PLATEAU].dropna().astype(str)))
classes = YEAR_CLASSES if set(present) <= set(YEAR_CLASSES) else present
points[YEARS_TO_PLATEAU] = points[YEARS_TO_PLATEAU].astype(str)
class_colors = [ramp_color(SEQ_MARKS, k / max(len(classes) - 1, 1)) for k in range(len(classes))]
class_shapes = [CLASS_SHAPES[k % len(CLASS_SHAPES)] for k in range(len(classes))]
phase_bounds = [0.0, *PHASE_LIMITS, 1.0]
phase_centers = [(a + b) / 2 for a, b in pairwise(phase_bounds)]

title = "Hype Curve of Wildlife Conservation · curve-hype-maturity · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

plot = (
    ggplot()
    + geom_vline(
        aes(xintercept="limit"), data=pd.DataFrame({"limit": PHASE_LIMITS}), color=INK_MUTED, size=0.5, tooltips="none"
    )
    + geom_line(aes(x=POSITION, y="Expectations"), data=curve, color=INK, size=1.4, tooltips="none")
    + geom_segment(
        aes(x="lead_x", y="label_y", xend=POSITION, yend="height"),
        data=points[~above],
        color=INK_MUTED,
        size=0.5,
        tooltips="none",
    )
    + geom_point(
        aes(x=POSITION, y="height", fill=YEARS_TO_PLATEAU, shape=YEARS_TO_PLATEAU),
        data=points,
        size=6.5,
        color=PAGE_BG,
        stroke=1.0,
        tooltips=layer_tooltips().title(f"@{{{TECHNOLOGY}}}").line(f"@|@{{{YEARS_TO_PLATEAU}}}"),
    )
    + geom_text(
        aes(x="label_x", y="label_y", label="name", hjust="hjust"),
        data=points,
        color=INK,
        size=5.2,
        lineheight=1.0,
        tooltips="none",
    )
    + geom_text(
        x=1.0 - edge,
        y=top - step * 0.4,
        label="Positions are illustrative assessments",
        hjust=1,
        vjust=1,
        color=INK_MUTED,
        size=4.5,
        fontface="italic",
        tooltips="none",
    )
    + scale_fill_manual(values=class_colors, limits=classes, name=YEARS_TO_PLATEAU)
    + scale_shape_manual(values=class_shapes, limits=classes, name=YEARS_TO_PLATEAU)
    + scale_x_continuous(breaks=phase_centers, labels=PHASES, limits=[0, 1], expand=[0, 0])
    + scale_y_continuous(limits=[bottom, top], expand=[0, 0])
    + labs(title=title, x="Time", y="Expectations")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_ticks=element_blank(),
        axis_text_y=element_blank(),
        axis_text_x=element_text(color=INK, size=11, margin=[6, 0, 4, 0]),
        axis_title=element_text(color=INK, size=12),
        axis_line=element_line(color=INK_SOFT, size=0.8),
        axis_tooltip=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
        legend_position="right",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
