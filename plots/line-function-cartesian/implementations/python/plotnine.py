"""anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    annotate,
    arrow,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_abline,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the curve is one series

# Constants: the profit model P(n) = MARGIN − CROWDING·n − fixed/n of a milking-robot dairy
MARGIN = 2400  # milk margin per cow and year (€)
CROWDING = 8  # extra cost per cow for each further cow in the barn (€)
FIXED_TWO_ROBOTS = 60000  # yearly fixed cost with two milking robots (€)
FIXED_PARLOUR = 90000  # yearly fixed cost of a milking parlour, which serves up to 300 cows (€)
CAPACITY = 140  # cows two robots can milk; one more cow needs the parlour
HERD_MAX = 300  # largest herd shown (cows)
TICK_STEP = 100  # x ticks every 100 cows
MINUS = "−"
ROOT, MAXIMUM, MINIMUM = "root", "maximum", "minimum"
OPEN_END, FILLED_END = "open end", "filled end"  # the two ends at a jump


def coord_text(value):
    """Round to two decimals (two significant digits below that), no decimals for whole numbers."""
    if not np.isfinite(value):
        return "?"
    digits = 2 if abs(value) >= 0.01 or value == 0 else 1 - int(np.floor(np.log10(abs(value))))
    text = f"{round(value, digits):.{digits}f}".rstrip("0").rstrip(".")
    return text.replace("-", MINUS) if text not in ("-0", "") else "0"


# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
HERD = "Herd size n (cows)"  # role: x
PROFIT = "Profit per cow P (€/year)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
pieces = [(1.0, CAPACITY, FIXED_TWO_ROBOTS, FILLED_END), (CAPACITY, HERD_MAX, FIXED_PARLOUR, OPEN_END)]
frames = []
for segment, (lo, hi, fixed, end_name) in enumerate(pieces, start=1):
    keys = {CAPACITY: end_name}
    for root in np.roots([-CROWDING, MARGIN, -fixed]):
        if np.isreal(root) and lo < root.real < hi:
            keys[root.real] = ROOT
    peak = np.sqrt(fixed / CROWDING)
    if lo < peak < hi:
        keys[peak] = f"{keys[peak]} and {MAXIMUM}" if peak in keys else MAXIMUM
    sample = np.geomspace(lo, hi, 400) if segment == 1 else np.linspace(lo, hi, 400)
    herd = np.union1d(sample, list(keys))
    frames.append(
        pd.DataFrame(
            {
                SEGMENT: segment,
                HERD: herd,
                PROFIT: MARGIN - CROWDING * herd - fixed / herd,
                POINT: [keys.get(n, "") for n in herd],
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
curve = df.dropna(subset=[SEGMENT, HERD, PROFIT]).astype({HERD: float, PROFIT: float}).sort_values([SEGMENT, HERD])
names = curve[POINT].fillna("").astype(str).str.strip()
slope = curve.groupby(SEGMENT)[PROFIT].diff().bfill().fillna(0)
first_in_segment = curve[SEGMENT].ne(curve[SEGMENT].shift()).fillna(True).astype(bool)
key = curve[names != ""].assign(name=names, slope=slope, first=first_in_segment)
is_open = key["name"].str.contains(OPEN_END, regex=False)
is_end = is_open | key["name"].str.contains(FILLED_END, regex=False)

# Vertical range from the key points, so turning points and ends stay clear
key_lo = min(key[PROFIT].min(), 0) if len(key) else curve[PROFIT].quantile(0.1)
key_hi = max(key[PROFIT].max(), 0) if len(key) else curve[PROFIT].quantile(0.9)
key_span = max(key_hi - key_lo, 1e-9)
y_lo, y_hi = key_lo - 1.2 * key_span, key_hi + 0.35 * key_span
x_min, x_max = min(curve[HERD].min(), 0), curve[HERD].max()
x_span = x_max - x_min
x_lo, x_hi = x_min - 0.09 * x_span, x_max + 0.30 * x_span
x_arrow = x_hi - 0.19 * (x_hi - x_lo)  # axis arrowhead; its name stands to the right of it
dx, dy = 0.012 * (x_hi - x_lo), 0.045 * (y_hi - y_lo)

# Point labels: names and coordinates; the two ends of a jump show only coordinates
labels = []
for (_, row), end in zip(key.iterrows(), is_end, strict=True):
    coords = f"({coord_text(row[HERD])}, {coord_text(row[PROFIT])})"
    text = coords if end else f"{row['name']} {coords}"
    if end and row["first"]:
        place = (row[HERD] - 1.6 * dx, row[PROFIT] - 0.5 * dy, "right")
    elif end:
        place = (row[HERD], row[PROFIT] + 1.6 * dy, "center")
    elif MAXIMUM in row["name"]:
        place = (row[HERD], row[PROFIT] + dy, "center")
    elif MINIMUM in row["name"]:
        place = (row[HERD], row[PROFIT] - dy, "center")
    elif row["slope"] > 0:
        place = (row[HERD] + dx, row[PROFIT] - 2 * dy, "left")
    else:
        place = (row[HERD] - 0.6 * dx, row[PROFIT] - 2.2 * dy, "right")
    labels.append({HERD: place[0], PROFIT: place[1], "ha": place[2], "label": text})
labels = pd.DataFrame(labels, columns=[HERD, PROFIT, "ha", "label"])
filled = key[~is_open]
hollow = key[is_open]

# Axes through the origin, with ticks and tick labels beside the axis lines
x_ticks = [t for t in np.arange(TICK_STEP, x_hi, TICK_STEP) if t < x_arrow]
y_ticks = [t for t in breaks_extended(n=6)((y_lo, y_hi)) if y_lo < t < y_hi - dy and t != 0]
axes = pd.DataFrame({"x": [x_lo, 0], "y": [0, y_lo], "xend": [x_arrow, 0], "yend": [0, y_hi]})
x_tick_df = pd.DataFrame({"t": x_ticks, "label": [f"{t:,.0f}" for t in x_ticks]})
y_tick_df = pd.DataFrame({"t": y_ticks, "label": [f"{t:,.0f}".replace("-", MINUS) for t in y_ticks]})

# Asymptotes: n = 0 lies on the y-axis; the oblique one is dashed, labeled where it is visible
asym_in = max(x_lo, (MARGIN - y_hi) / CROWDING)
asym_out = min(x_hi, (MARGIN - y_lo) / CROWDING)
asym_x = asym_in + 0.5 * (asym_out - asym_in)
asym_y = MARGIN - CROWDING * asym_x

formula = (
    f"P = {MARGIN} {MINUS} {CROWDING}n {MINUS} {FIXED_TWO_ROBOTS}/n   for 0 < n ≤ {CAPACITY}\n"
    f"P = {MARGIN} {MINUS} {CROWDING}n {MINUS} {FIXED_PARLOUR}/n   for n > {CAPACITY}"
)
title = "Dairy Profit per Cow · line-function-cartesian · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * min(1.0, 67 / len(title))))

plot = (
    ggplot(curve, aes(x=HERD, y=PROFIT))
    + geom_abline(intercept=MARGIN, slope=-CROWDING, linetype="dashed", color=INK_MUTED, size=0.7)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=axes,
        inherit_aes=False,
        color=INK_SOFT,
        size=0.6,
        arrow=arrow(length=0.09, type="closed", angle=22),
    )
    + geom_segment(
        aes(x="t", xend="t"), data=x_tick_df, y=-0.25 * dy, yend=0.25 * dy, inherit_aes=False, color=INK_SOFT
    )
    + geom_segment(aes(y="t", yend="t"), data=y_tick_df, x=-0.4 * dx, xend=0.4 * dx, inherit_aes=False, color=INK_SOFT)
    + geom_text(
        aes(x="t", label="label"), data=x_tick_df, y=-0.9 * dy, va="top", size=8, color=INK_SOFT, inherit_aes=False
    )
    + geom_text(aes(y="t", label="label"), data=y_tick_df, x=-dx, ha="right", size=8, color=INK_SOFT, inherit_aes=False)
    + annotate("text", x=x_arrow + 1.5 * dx, y=0, label=HERD, ha="left", va="center", size=10, color=INK)
    + annotate("text", x=1.4 * dx, y=y_hi, label=PROFIT, ha="left", va="top", size=10, color=INK)
    + annotate("text", x=-dx, y=y_hi - 0.2 * dy, label="n = 0", ha="right", va="top", size=9, color=INK_MUTED)
    + annotate(
        "text",
        x=asym_x + dx,
        y=asym_y + 1.2 * dy,
        label=f"P = {MARGIN} {MINUS} {CROWDING}n",
        ha="left",
        va="bottom",
        size=9,
        color=INK_MUTED,
    )
    + geom_line(aes(group=SEGMENT), color=BRAND, size=1.4)
    + geom_point(data=filled, color=PAGE_BG, fill=BRAND, size=4.2, stroke=0.6)
    + geom_point(data=hollow, color=BRAND, fill=PAGE_BG, size=4.2, stroke=1.4)
    + geom_text(aes(ha="ha", label="label"), data=labels, size=9, color=INK, va="center")
    + annotate(
        "text",
        x=x_lo + 0.6 * (x_hi - x_lo),
        y=y_lo + 0.2 * (y_hi - y_lo),
        label=formula,
        ha="center",
        va="center",
        size=10,
        color=INK,
    )
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(xlim=(x_lo, x_hi), ylim=(y_lo, y_hi))
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_size, color=INK, margin={"b": 8}),
        plot_margin=0.03,
        legend_position="none",
        panel_grid=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
