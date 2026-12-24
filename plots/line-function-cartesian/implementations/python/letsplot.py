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
    layer_tooltips,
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
# f(x) = NUM(x) / (x - POLE)^2 with a monic double pole, so the horizontal asymptote is the leading coefficient of NUM
NUM = [1.0, -4.0, 0.0]  # x² − 4x
POLE = 1.0  # vertical asymptote
XLIM = (-9.0, 11.0)  # plotted x range
YLIM = (-5.6, 2.6)  # plotted y range; the curve leaves it next to the pole
# Names of the key points, as the point column holds them
ROOT, Y_INTERCEPT, MAXIMUM, MINIMUM = "root", "y-intercept", "local maximum", "local minimum"


def fmt_num(v):
    """A number rounded to two decimals, whole numbers without decimals, with a real minus sign."""
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−") if text not in ("-0", "") else "0"


# Columns: set these to your table's column names
SEGMENT = "segment"  # role: segment
X = "x"  # role: x
Y = "y"  # role: y
POINT = "point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("function.csv")
num = np.poly1d(NUM)
critical = np.roots(np.polysub(np.polymul(num.deriv(), [1.0, -POLE]), 2 * num))  # zeros of f'
rows = []
for seg, side in enumerate((-1, 1), start=1):
    lo, hi = (XLIM[0], POLE) if side < 0 else (POLE, XLIM[1])
    dist = np.geomspace(0.02, abs(XLIM[0 if side < 0 else 1] - POLE), 500)
    xs = POLE + side * dist
    names = {}
    if lo <= 0.0 <= hi:
        names.setdefault(0.0, []).append(Y_INTERCEPT)
    for r in np.roots(NUM):
        if np.isreal(r) and lo < r.real < hi:
            names.setdefault(round(float(r.real), 9), []).append(ROOT)
    for r in critical:
        if np.isreal(r) and lo < r.real < hi:
            x0 = round(float(r.real), 9)
            around = [num(x0 + e) / (x0 + e - POLE) ** 2 for e in (-0.01, 0.01)]
            at = num(x0) / (x0 - POLE) ** 2
            names.setdefault(x0, []).append(MAXIMUM if at > max(around) else MINIMUM)
    xs = np.unique(np.concatenate([xs, list(names)]))
    ys = num(xs) / (xs - POLE) ** 2
    keep = ys >= YLIM[0] - 0.5  # stop just beyond the bottom edge; the panel cuts the line there
    for x, y in zip(xs[keep], ys[keep], strict=True):
        rows.append({SEGMENT: seg, X: x, Y: y, POINT: " and ".join(names.get(x, []))})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
df = df.sort_values([SEGMENT, X]).reset_index(drop=True)
x_lo, x_hi = XLIM
y_lo, y_hi = YLIM
x_span, y_span = x_hi - x_lo, y_hi - y_lo
dx, dy = 0.012 * x_span, 0.03 * y_span
h_asym = NUM[0]

keys = df[df[POINT] != ""].copy()
keys["label"] = [
    f"{name} ({fmt_num(x)}, {fmt_num(y)})" for name, x, y in zip(keys[POINT], keys[X], keys[Y], strict=True)
]

# Label placement from the kind of key point: (x, y, hjust, leader)
place = []
for name, x, y in zip(keys[POINT], keys[X], keys[Y], strict=True):
    if MAXIMUM in name:
        place.append((x, y + 1.6 * dy, 0.5, False))
    elif Y_INTERCEPT in name:  # the curve leaves the axes' crossing steeply, so the label goes to the free quadrant
        place.append((x - 5 * dx, y - 4.2 * dy, 1.0, True))
    else:
        place.append((x + dx, y - 3.4 * dy, 0.0, False))
keys = keys.join(pd.DataFrame(place, columns=["lx", "ly", "hj", "leader"], index=keys.index))
leaders = keys[keys["leader"].astype(bool)]
leader_df = pd.DataFrame(
    {
        "gx": leaders["lx"] + 0.6 * dx,
        "gy": leaders["ly"] + 0.5 * dy,
        "gxend": leaders[X] - 0.5 * dx,
        "gyend": leaders[Y] - 0.4 * dy,
    }
)

# Ticks: tick labels sit on the side of the axis the curve leaves free, and none sits on a key point or an asymptote
x_step = np.ceil(x_span / 10)
y_step = np.ceil(y_span / 7)
x_ticks = [t for t in np.arange(np.ceil(x_lo / x_step) * x_step, x_hi, x_step) if t < x_hi - 0.06 * x_span]
y_ticks = [t for t in np.arange(np.ceil(y_lo / y_step) * y_step, y_hi, y_step) if t < y_hi - 2 * dy]
on_axis = keys.loc[keys[Y].abs() < 1e-9, X].to_numpy()
x_ticks = [t for t in x_ticks if np.all(np.abs(on_axis - t) > 0.04 * x_span) and abs(t - POLE) > 0.04 * x_span]
y_ticks = [t for t in y_ticks if t != 0 and t != h_asym]
curve_at = [np.interp(t, df[X], df[Y]) for t in x_ticks]
x_tick_df = pd.DataFrame(
    {"gx": x_ticks, "gy": [1.2 * dy if v < 0 else -1.2 * dy for v in curve_at], "label": [fmt_num(t) for t in x_ticks]}
)
y_tick_df = pd.DataFrame({"gx": [-1.8 * dx] * len(y_ticks), "gy": y_ticks, "label": [fmt_num(t) for t in y_ticks]})
tick_marks = pd.concat(
    [
        pd.DataFrame({"gx": x_ticks, "gxend": x_ticks, "gy": -0.35 * dy, "gyend": 0.35 * dy}),
        pd.DataFrame({"gx": -0.35 * dx, "gxend": 0.35 * dx, "gy": y_ticks, "gyend": y_ticks}),
    ]
)
axes_df = pd.DataFrame({"gx": [x_lo, 0.0], "gxend": [x_hi, 0.0], "gy": [0.0, y_lo], "gyend": [0.0, y_hi]})
axis_names = pd.DataFrame(
    {"gx": [x_hi - 1.5 * dx, 2 * dx], "gy": [1.5 * dy, y_hi - 1.2 * dy], "label": [X, Y], "hj": [1.0, 0.0]}
)

# Asymptotes: dashed, muted, each labeled with its own equation beside its line
asym_df = pd.DataFrame({"gx": [POLE, x_lo], "gxend": [POLE, x_hi], "gy": [y_lo, h_asym], "gyend": [y_hi, h_asym]})
asym_labels = pd.DataFrame(
    {
        "gx": [POLE + 1.5 * dx, x_hi - 1.5 * dx],
        "gy": [y_hi - 4 * dy, h_asym + 1.6 * dy],
        "label": [f"x = {fmt_num(POLE)}", f"y = {fmt_num(h_asym)}"],
        "hj": [0.0, 1.0],
    }
)

# Formula, printed once to the right of the lower curve
num_text = f"{fmt_num(NUM[0])}x² {'+' if NUM[1] >= 0 else '−'} {fmt_num(abs(NUM[1]))}x".replace("1x²", "x²")
formula_y = 0.6 * y_lo
right = df[df[SEGMENT] == df[SEGMENT].max()]
formula_df = pd.DataFrame(
    {
        "gx": [np.interp(formula_y, right[Y], right[X]) + 4 * dx],
        "gy": [formula_y],
        "label": [f"f(x) = ({num_text})/(x − {fmt_num(POLE)})²"],
    }
)

title = "line-function-cartesian · python · letsplot · anyplot.ai"
hover_curve = layer_tooltips().line(f"{X}|@{X}").line(f"{Y}|@{Y}")
hover_point = layer_tooltips().line("@label")

plot = (
    ggplot()
    + geom_segment(
        aes(x="gx", y="gy", xend="gxend", yend="gyend"),
        data=asym_df,
        color=INK_SOFT,
        size=0.8,
        linetype="dashed",
        alpha=0.75,
    )
    + geom_segment(
        aes(x="gx", y="gy", xend="gxend", yend="gyend"),
        data=axes_df,
        color=INK_SOFT,
        size=0.9,
        arrow=arrow(angle=22, length=11, ends="last", type="closed"),
    )
    + geom_segment(aes(x="gx", y="gy", xend="gxend", yend="gyend"), data=tick_marks, color=INK_SOFT, size=0.7)
    + geom_segment(aes(x="gx", y="gy", xend="gxend", yend="gyend"), data=leader_df, color=INK_SOFT, size=0.4)
    + geom_line(aes(x=X, y=Y, group=SEGMENT), data=df, color=BRAND, size=2.0, tooltips=hover_curve)
    + geom_point(
        aes(x=X, y=Y), data=keys, color=BRAND, fill=BRAND, shape=21, size=5.5, stroke=1.2, tooltips=hover_point
    )
    + geom_text(aes(x="lx", y="ly", label="label", hjust="hj"), data=keys, color=INK, size=5.5, vjust=0.5)
    + geom_text(aes(x="gx", y="gy", label="label"), data=x_tick_df, color=INK_SOFT, size=5)
    + geom_text(aes(x="gx", y="gy", label="label"), data=y_tick_df, color=INK_SOFT, size=5, hjust=1)
    + geom_text(aes(x="gx", y="gy", label="label", hjust="hj"), data=axis_names, color=INK, size=6, fontface="italic")
    + geom_text(aes(x="gx", y="gy", label="label", hjust="hj"), data=asym_labels, color=INK_SOFT, size=5.5)
    + geom_text(aes(x="gx", y="gy", label="label"), data=formula_df, hjust=0, color=INK, size=5.5, fontface="italic")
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
        plot_title=element_text(color=INK, size=16, face="bold"),
        plot_margin=[28, 10, 8, 10],
        legend_position="none",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
