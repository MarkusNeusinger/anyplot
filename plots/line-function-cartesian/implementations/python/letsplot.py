""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
BRAND = "#009E73"  # Imprint palette position 1 — the curve is a single series

# Constants
# Net result of a bike-share scheme: a·x² + b·x + c per piece, one depot below BREAK, two from BREAK on
BREAK = 6.0  # fleet size (hundred bikes) from which a second depot is needed
PIECES = [(-0.5, 5.0, -6.0), (-0.25, 4.5, -14.0)]  # (a, b, c) for x < BREAK, x ≥ BREAK
FLEET_MAX = 16.0  # largest fleet the scheme considers (hundred bikes)
# Names of the key points, as the point column holds them
ROOT, Y_INTERCEPT, MAXIMUM, MINIMUM = "root", "y-intercept", "maximum", "minimum"
OPEN_END, FILLED_END = "open end", "filled end"


def fmt_num(v):
    """A number rounded to two decimals, whole numbers without decimals, with a real minus sign."""
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−") if text not in ("-0", "") else "0"


# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
FLEET = "Fleet (100 bikes)"  # role: x
NET = "Net result (k€/month)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("function.csv")
bounds = [(0.0, BREAK), (BREAK, FLEET_MAX)]
rows = []
for seg, ((a, b, c), (lo, hi)) in enumerate(zip(PIECES, bounds, strict=True), start=1):
    poly = np.poly1d([a, b, c])
    xs = np.linspace(lo, hi, 500)
    names = {}
    if lo == 0.0:
        names.setdefault(0.0, []).append(Y_INTERCEPT)
    for r in np.roots([a, b, c]):
        if np.isreal(r) and lo <= r.real < hi:
            names.setdefault(float(r.real), []).append(ROOT)
    vertex = -b / (2 * a)
    if lo < vertex < hi:
        names.setdefault(vertex, []).append(MAXIMUM if a < 0 else MINIMUM)
    if seg == 1:
        names.setdefault(hi, []).append(OPEN_END)
    else:
        names.setdefault(lo, []).append(FILLED_END)
    xs = np.unique(np.concatenate([xs, list(names)]))
    for x in xs:
        rows.append({SEGMENT: seg, FLEET: x, NET: poly(x), POINT: " and ".join(names.get(x, []))})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
df = df.sort_values([SEGMENT, FLEET]).reset_index(drop=True)
x_lo_data, x_hi_data = 0.0, df[FLEET].max()
y_lo_data, y_hi_data = min(df[NET].min(), 0.0), max(df[NET].max(), 0.0)
x_span, y_span = x_hi_data - x_lo_data, y_hi_data - y_lo_data
x_lo, x_hi = x_lo_data - 0.09 * x_span, x_hi_data + 0.05 * x_span
y_lo, y_hi = y_lo_data - 0.14 * y_span, y_hi_data + 0.16 * y_span
dx, dy = 0.012 * (x_hi - x_lo), 0.03 * (y_hi - y_lo)

keys = df[df[POINT].fillna("") != ""].copy()
is_end = keys[POINT].str.contains(OPEN_END) | keys[POINT].str.contains(FILLED_END)
keys["label"] = [
    (f"({fmt_num(x)}, {fmt_num(y)})" if end else f"{name} ({fmt_num(x)}, {fmt_num(y)})")
    for name, x, y, end in zip(keys[POINT], keys[FLEET], keys[NET], is_end, strict=True)
]

# Label placement from the shape of the curve at each key point
slope = df.groupby(SEGMENT)[[FLEET, NET]].diff()
keys["slope"] = (slope[NET] / slope[FLEET]).reindex(keys.index).bfill().fillna(0)
place = []
for name, x, y, s in zip(keys[POINT], keys[FLEET], keys[NET], keys["slope"], strict=True):
    if MAXIMUM in name:
        place.append((x, y + 1.6 * dy, 0.5))
    elif MINIMUM in name or Y_INTERCEPT in name:
        place.append((x + dx, y - 1.4 * dy, 0.0))
    elif OPEN_END in name:
        place.append((x + dx, y + 0.9 * dy, 0.0))
    elif FILLED_END in name:
        place.append((x - dx, y - 0.9 * dy, 1.0))
    elif s >= 0:
        place.append((x + dx, y - 2.4 * dy, 0.0))
    else:
        place.append((x - dx, y - 2.4 * dy, 1.0))
keys["lx"], keys["ly"], keys["hj"] = zip(*place, strict=True)

# Ticks: tick labels sit on the side of the axis the curve leaves free, and none sits on a key point
x_step = np.ceil(x_span / 8)
y_step = np.ceil(y_span / 7)
x_ticks = [t for t in np.arange(x_step, x_hi_data + 1e-9, x_step) if t < x_hi - 0.06 * x_span]
y_ticks = [t for t in np.arange(np.ceil(y_lo / y_step) * y_step, y_hi, y_step) if t != 0 and t < y_hi - 2 * dy]
on_axis = keys.loc[keys[NET].abs() < 1e-9, FLEET].to_numpy()
x_ticks = [t for t in x_ticks if on_axis.size == 0 or np.min(np.abs(on_axis - t)) > 0.04 * x_span]
curve_at = [np.interp(t, df[FLEET], df[NET]) for t in x_ticks]
x_tick_df = pd.DataFrame(
    {"x": x_ticks, "y": [1.2 * dy if v < 0 else -1.2 * dy for v in curve_at], "label": [fmt_num(t) for t in x_ticks]}
)
y_tick_df = pd.DataFrame({"x": [-1.8 * dx] * len(y_ticks), "y": y_ticks, "label": [fmt_num(t) for t in y_ticks]})
origin_df = pd.DataFrame({"x": [-dx], "y": [-1.2 * dy], "label": ["0"]})
tick_marks = pd.concat(
    [
        pd.DataFrame({"x": x_ticks, "xend": x_ticks, "y": -0.35 * dy, "yend": 0.35 * dy}),
        pd.DataFrame({"x": -0.35 * dx, "xend": 0.35 * dx, "y": y_ticks, "yend": y_ticks}),
    ]
)
axes_df = pd.DataFrame({"x": [x_lo, 0.0], "xend": [x_hi, 0.0], "y": [0.0, y_lo], "yend": [0.0, y_hi]})
axis_names = pd.DataFrame(
    {"x": [x_hi - 0.5 * dx, 2 * dx], "y": [1.3 * dy, y_hi - 0.6 * dy], "label": [FLEET, NET], "hj": [1.0, 0.0]}
)

# Formula of each piece, printed below the axis under its own piece
formulas = []
for seg, (a, b, c) in enumerate(PIECES, start=1):
    part = df[df[SEGMENT] == seg]
    rule = f"x < {fmt_num(part[FLEET].max())}" if seg == 1 else f"x ≥ {fmt_num(part[FLEET].min())}"
    terms = f"{fmt_num(a)}x² {'+' if b >= 0 else '−'} {fmt_num(abs(b))}x {'+' if c >= 0 else '−'} {fmt_num(abs(c))}"
    formulas.append({"x": part[FLEET].median(), "y": 0.42 * y_lo, "label": f"P(x) = {terms},  {rule}"})
formula_df = pd.DataFrame(formulas)

opens = keys[keys[POINT].str.contains(OPEN_END)]
filled = keys.drop(opens.index)

title = "Bike-Share Net Result · line-function-cartesian · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=axes_df,
        color=INK_SOFT,
        size=0.9,
        arrow=arrow(angle=22, length=11, ends="last", type="closed"),
    )
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=tick_marks, color=INK_SOFT, size=0.7)
    + geom_line(aes(x=FLEET, y=NET, group=SEGMENT), data=df, color=BRAND, size=2.0)
    + geom_point(aes(x=FLEET, y=NET), data=filled, color=BRAND, fill=BRAND, shape=21, size=5.5, stroke=1.2)
    + geom_point(aes(x=FLEET, y=NET), data=opens, color=BRAND, fill=PAGE_BG, shape=21, size=5.5, stroke=1.8)
    + geom_text(aes(x="lx", y="ly", label="label", hjust="hj"), data=keys, color=INK, size=5.5, vjust=0.5)
    + geom_text(aes(x="x", y="y", label="label"), data=x_tick_df, color=INK_SOFT, size=5)
    + geom_text(aes(x="x", y="y", label="label"), data=y_tick_df, color=INK_SOFT, size=5, hjust=1)
    + geom_text(aes(x="x", y="y", label="label"), data=origin_df, color=INK_SOFT, size=5, hjust=1)
    + geom_text(aes(x="x", y="y", label="label", hjust="hj"), data=axis_names, color=INK, size=6)
    + geom_text(aes(x="x", y="y", label="label"), data=formula_df, color=BRAND, size=5.5, fontface="italic")
    + scale_x_continuous(breaks=x_ticks, expand=[0, 0])
    + scale_y_continuous(breaks=y_ticks, expand=[0, 0])
    + coord_cartesian(xlim=[x_lo, x_hi], ylim=[y_lo, y_hi])
    + labs(title=title, x="", y="")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=title_size, face="bold"),
        legend_position="none",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
