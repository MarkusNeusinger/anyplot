""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the curve and all its markers

# Constants: a special exhibition's weekly net income N(v) in thousand EUR for v thousand visitors.
# Tickets bring 15 EUR each, crowd management grows with the square of the visitors, and from
# 50 thousand visitors on a second gallery must open, which adds 60 thousand EUR of fixed cost.
TICKET = 15.0  # thousand EUR per thousand visitors
CROWD = 0.1  # thousand EUR per (thousand visitors)²
FIXED = 120.0  # thousand EUR
SECOND_GALLERY_AT = 50.0  # thousand visitors
SECOND_GALLERY_COST = 60.0  # thousand EUR
V_MAX = 160.0  # thousand visitors, right end of the plotted range
FORMULA = (
    f"N(v) = {TICKET:g}v − {CROWD:g}v² − {FIXED:g},   0 ≤ v < {SECOND_GALLERY_AT:g}\n"
    f"N(v) = {TICKET:g}v − {CROWD:g}v² − {FIXED + SECOND_GALLERY_COST:g},   v ≥ {SECOND_GALLERY_AT:g}"
)
OPEN_END, FILLED_END = "open end", "filled end"
MAXIMUM, MINIMUM = "maximum", "minimum"
ENDS = (OPEN_END, FILLED_END)


def fmt(value):
    """Round to two decimals (two significant digits below 0.01), whole numbers without decimals."""
    if abs(value - round(value)) < 1e-9:
        text = f"{round(value):d}"
    elif abs(value) < 0.01:
        text = f"{value:.2g}"
    else:
        text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


# Columns: set these to your table's column names
SEGMENT = "segment"  # role: segment
VISITORS = "Visitors v (thousand)"  # role: x
NET_INCOME = "Net income N (thousand €)"  # role: y
POINT = "point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("function.csv")
pieces = [(0.0, SECOND_GALLERY_AT, FIXED), (SECOND_GALLERY_AT, V_MAX, FIXED + SECOND_GALLERY_COST)]
frames = []
for number, (start, stop, fixed) in enumerate(pieces, start=1):
    coeffs = [-CROWD, TICKET, -fixed]
    keys = {}
    for root in np.roots(coeffs).real:
        if start <= root < stop:
            keys.setdefault(root, []).append("root")
    vertex = TICKET / (2 * CROWD)
    if start <= vertex < stop:
        keys.setdefault(vertex, []).append(MAXIMUM)
    if start == 0:
        keys.setdefault(0.0, []).append("y-intercept")
    elif number > 1:
        keys.setdefault(start, []).append(FILLED_END)
    if number < len(pieces):
        keys.setdefault(stop, []).append(OPEN_END)
    v = np.union1d(np.linspace(start, stop, 400), list(keys))
    frames.append(
        pd.DataFrame(
            {
                SEGMENT: number,
                VISITORS: v,
                NET_INCOME: np.polyval(coeffs, v),
                POINT: [", ".join(keys.get(value, [])) for value in v],
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
x_lo, x_hi = min(df[VISITORS].min(), 0), max(df[VISITORS].max(), 0)
y_lo, y_hi = min(df[NET_INCOME].min(), 0), max(df[NET_INCOME].max(), 0)
x_span, y_span = x_hi - x_lo, y_hi - y_lo

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.04, right=0.95, top=0.9, bottom=0.05)
ax.set_xlim(x_lo - 0.08 * x_span, x_hi + 0.03 * x_span)
ax.set_ylim(y_lo - 0.08 * y_span, y_hi + 0.2 * y_span)

# Each unbroken piece is its own line, never joined across the jump; its slope places the labels
slopes = pd.Series(0.0, index=df.index)
for _, piece in df.dropna(subset=[VISITORS, NET_INCOME]).groupby(SEGMENT, sort=True):
    piece = piece.sort_values(VISITORS)
    ax.plot(piece[VISITORS], piece[NET_INCOME], color=BRAND, linewidth=2.5, solid_capstyle="round", zorder=3)
    if len(piece) > 1:
        slopes[piece.index] = np.sign(np.diff(piece[NET_INCOME].to_numpy(dtype=float), append=np.nan))
        slopes[piece.index[-1]] = slopes[piece.index[-2]]

# Key points: filled markers, the excluded end of the jump as a ring with a page-coloured centre
marked = df[df[POINT].fillna("").astype(str) != ""].dropna(subset=[VISITORS, NET_INCOME])
for index, row in marked.iterrows():
    names = str(row[POINT])
    vx, vy = row[VISITORS], row[NET_INCOME]
    hollow = OPEN_END in names
    ax.scatter(
        vx, vy, s=70, color=PAGE_BG if hollow else BRAND, edgecolors=BRAND, linewidths=2, zorder=5, clip_on=False
    )

    # Label side: from the curve's direction at the point, so the text stays off the line
    slope = slopes[index]
    if MAXIMUM in names:
        offset, ha, va = (0, 12), "center", "bottom"
    elif MINIMUM in names:
        offset, ha, va = (0, -12), "center", "top"
    elif hollow:
        offset, ha, va = (-10, 8), "right", "bottom"
    elif slope > 0:
        offset, ha, va = (10, -8), "left", "top"
    else:
        offset, ha, va = (-10, -8), "right", "top"
    coords = f"({fmt(vx)}, {fmt(vy)})"
    text = coords if names in ENDS else f"{names} {coords}"
    ax.annotate(
        text,
        xy=(vx, vy),
        xytext=offset,
        textcoords="offset points",
        ha=ha,
        va=va,
        fontsize=8.5,
        color=INK,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.85},
        zorder=6,
    )

# Formula, once, in the empty space below the falling part of the curve
ax.text(
    0.5,
    0.1,
    FORMULA,
    transform=ax.transAxes,
    ha="center",
    va="bottom",
    fontsize=9,
    color=INK,
    linespacing=1.6,
    bbox={"boxstyle": "round,pad=0.5", "facecolor": ELEVATED_BG, "edgecolor": INK_MUTED, "linewidth": 0.6},
)

# Textbook axes: spines through the origin, arrowheads on the positive ends, names beside them
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_position("zero")
    ax.spines[side].set_color(INK_SOFT)
    ax.spines[side].set_linewidth(1.2)
    ax.spines[side].set_zorder(2)
ax.plot(1, 0, ">", color=INK_SOFT, markersize=7, transform=ax.get_yaxis_transform(), clip_on=False)
ax.plot(0, 1, "^", color=INK_SOFT, markersize=7, transform=ax.get_xaxis_transform(), clip_on=False)
ax.annotate(
    VISITORS.replace(" (", "\n("),  # two short lines keep the name clear of a curve crossing near the arrow
    xy=(1, 0),
    xycoords=ax.get_yaxis_transform(),
    xytext=(0, 9),
    textcoords="offset points",
    ha="right",
    va="bottom",
    fontsize=10,
    color=INK,
)
ax.annotate(
    NET_INCOME,
    xy=(0, 1),
    xycoords=ax.get_xaxis_transform(),
    xytext=(10, -2),
    textcoords="offset points",
    ha="left",
    va="top",
    fontsize=10,
    color=INK,
)

# Ticks beside the axis lines, the origin left unlabeled
no_zero = FuncFormatter(lambda value, _: "" if abs(value) < 1e-9 else fmt(value))
ax.xaxis.set_major_locator(MaxNLocator(nbins=4))  # coarse steps leave room for the root labels
ax.yaxis.set_major_locator(MaxNLocator(nbins=8))
ax.xaxis.set_major_formatter(no_zero)
ax.yaxis.set_major_formatter(no_zero)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT, direction="inout", length=5)
for label in ax.get_xticklabels() + ax.get_yticklabels():
    label.set_bbox({"boxstyle": "round,pad=0.15", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.85})
ax.grid(True, alpha=0.1, color=INK, linewidth=0.6)
ax.set_axisbelow(True)

ax.set_title(
    "line-function-cartesian · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=14
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
