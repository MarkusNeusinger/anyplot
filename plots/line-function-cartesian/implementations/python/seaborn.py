""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the curve is a single series

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
    },
)

# Constants: the profit model, P(x) = c0 + c1·x + c2·x² on each piece of the capacity range
UPGRADE_AT = 40.0  # MW: the grid connection is full, a second transformer adds a fixed yearly cost
PIECES = [(0.0, UPGRADE_AT, (-8.0, 1.0, -0.015)), (UPGRADE_AT, 60.0, (-13.0, 1.0, -0.015))]
OPEN_END, FILLED_END = "open end", "filled end"  # the ends of a jump: labelled with coordinates only


def fmt(v):
    """Round to two decimals (two significant digits below 0.01); whole numbers show no decimals."""
    if abs(v - round(v)) < 1e-9:
        return f"{round(v):d}".replace("-", "−")
    text = f"{v:.2g}" if abs(v) < 0.01 else f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
CAPACITY = "Installed capacity (MW)"  # role: x
PROFIT = "Annual profit (million €)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("profit.csv")
rows = []
for seg, (lo, hi, coef) in enumerate(PIECES, start=1):
    poly = np.polynomial.Polynomial(coef)
    xs = np.linspace(lo, hi, 400)
    rows += [{SEGMENT: seg, CAPACITY: x, PROFIT: poly(x), POINT: None} for x in xs[1:-1]]
    key = {}
    key.setdefault(lo, []).append(FILLED_END if seg > 1 else "")
    key.setdefault(hi, []).append(OPEN_END if seg < len(PIECES) else "")
    for r in poly.roots():
        if abs(r.imag) < 1e-12 and lo <= r.real <= hi:
            key.setdefault(float(r.real), []).append("root")
    vertex = -coef[1] / (2 * coef[2])
    if lo < vertex < hi:
        key.setdefault(vertex, []).append("maximum" if coef[2] < 0 else "minimum")
    if lo <= 0 < hi:
        key.setdefault(0.0, []).append("y-intercept")
    for x, names in key.items():
        label = " and ".join(n for n in dict.fromkeys(names) if n)
        rows.append({SEGMENT: seg, CAPACITY: x, PROFIT: poly(x), POINT: label or None})
df = pd.DataFrame(rows).sort_values([SEGMENT, CAPACITY], ignore_index=True)

# Plot: reads only df and the constants above — see default-style-guide.md "Visual Sizing Defaults"
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

x_lo, x_hi = min(df[CAPACITY].min(), 0), max(df[CAPACITY].max(), 0)
y_lo, y_hi = min(df[PROFIT].min(), 0), max(df[PROFIT].max(), 0)
x_pad, y_pad = (x_hi - x_lo) * 0.07, (y_hi - y_lo) * 0.16
ax.set_xlim(x_lo - x_pad, x_hi + x_pad * 0.8)
ax.set_ylim(y_lo - y_pad, y_hi + y_pad)

# Each segment is its own line: units= keeps seaborn from joining the pieces across the jump
sns.lineplot(
    data=df, x=CAPACITY, y=PROFIT, units=SEGMENT, estimator=None, sort=True, color=BRAND, linewidth=2.6, ax=ax, zorder=3
)

# Key points: filled markers, a page-coloured ring for the open end of a jump
keys = df[df[POINT].notna() & (df[POINT].astype(str) != "")].dropna(subset=[CAPACITY, PROFIT])
is_open = keys[POINT].astype(str).str.contains(OPEN_END)
sns.scatterplot(
    data=keys[~is_open],
    x=CAPACITY,
    y=PROFIT,
    color=BRAND,
    s=70,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    legend=False,
    ax=ax,
    zorder=5,
)
ax.scatter(
    keys.loc[is_open, CAPACITY],
    keys.loc[is_open, PROFIT],
    s=70,
    facecolor=PAGE_BG,
    edgecolor=BRAND,
    linewidth=2.0,
    zorder=5,
)

# Cartesian axes through the origin, each ending in an arrowhead on its positive side
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.spines["left"].set_position(("data", 0))
ax.spines["bottom"].set_position(("data", 0))
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)
    ax.spines[side].set_linewidth(1.1)
ax.plot(1, 0, ">", color=INK_SOFT, markersize=6, transform=ax.get_yaxis_transform(), clip_on=False)
ax.plot(0, 1, "^", color=INK_SOFT, markersize=6, transform=ax.get_xaxis_transform(), clip_on=False)
ax.set_xlabel("")
ax.set_ylabel("")
x_name = ax.annotate(
    CAPACITY,
    xy=(1, 0),
    xycoords=ax.get_yaxis_transform(),
    xytext=(-2, 16),  # high enough to leave room for a tick label moved above the axis
    textcoords="offset points",
    ha="right",
    va="bottom",
    fontsize=10,
    color=INK,
)
y_name = ax.annotate(
    PROFIT,
    xy=(0, 1),
    xycoords=ax.get_xaxis_transform(),
    xytext=(9, -1),
    textcoords="offset points",
    ha="left",
    va="top",
    fontsize=10,
    color=INK,
)

# Ticks beside the axis lines, the origin without a 0
ax.xaxis.set_major_locator(MaxNLocator(nbins=8))
ax.yaxis.set_major_locator(MaxNLocator(nbins=8))
ax.tick_params(axis="both", labelsize=8, length=3, colors=INK_SOFT)
ax.xaxis.set_major_formatter(lambda v, _: "" if abs(v) < 1e-9 else fmt(v))
ax.yaxis.set_major_formatter(lambda v, _: "" if abs(v) < 1e-9 else fmt(v))
ax.grid(True, linewidth=0.6)

ax.set_title(
    "Solar Park Profit · line-function-cartesian · python · seaborn · anyplot.ai",
    fontsize=round(12 * 67 / 75),
    fontweight="medium",
    color=INK,
    pad=10,
)
plt.tight_layout()
fig.canvas.draw()

# Obstacles in display pixels: the curve, both axis lines and the markers
curve_px = ax.transData.transform(df[[CAPACITY, PROFIT]].to_numpy(dtype=float))
axis_x = np.linspace(*ax.get_xlim(), 800)
axis_y = np.linspace(*ax.get_ylim(), 800)
axes_px = np.vstack(
    [
        ax.transData.transform(np.column_stack([axis_x, np.zeros_like(axis_x)])),
        ax.transData.transform(np.column_stack([np.zeros_like(axis_y), axis_y])),
    ]
)
marker_px = ax.transData.transform(keys[[CAPACITY, PROFIT]].to_numpy(dtype=float))


def count_hits(bb, points, pad):
    """Number of points inside a bounding box grown by pad pixels."""
    inside = (points[:, 0] > bb.x0 - pad) & (points[:, 0] < bb.x1 + pad)
    return int(np.sum(inside & (points[:, 1] > bb.y0 - pad) & (points[:, 1] < bb.y1 + pad)))


# A tick label the curve or a marker covers moves to the other side of its axis, or aside on its own side
moves = {
    "x": [((0, 5), "center", "bottom"), ((8, -4), "left", "top"), ((-8, -4), "right", "top")],
    "y": [((5, 0), "left", "center"), ((-4, -8), "right", "top"), ((-4, 8), "right", "bottom")],
}
tick_boxes = [x_name.get_window_extent(), y_name.get_window_extent()]
for axis_name, labels in (("x", ax.get_xticklabels()), ("y", ax.get_yticklabels())):
    for lab in labels:
        if not lab.get_text() or not lab.get_visible():
            continue
        bb = lab.get_window_extent()
        if count_hits(bb, curve_px, 3) == 0 and count_hits(bb, marker_px, 8) == 0:
            tick_boxes.append(bb)
            continue
        lab.set_visible(False)
        pos = lab.get_position()
        for offset, ha, va in moves[axis_name]:
            moved = ax.annotate(
                lab.get_text(),
                xy=(pos[0], 0) if axis_name == "x" else (0, pos[1]),
                xytext=offset,
                textcoords="offset points",
                ha=ha,
                va=va,
                fontsize=8,
                color=INK_SOFT,
            )
            mbb = moved.get_window_extent()
            clear = not (count_hits(mbb, curve_px, 3) or count_hits(mbb, marker_px, 8))
            if clear and not any(mbb.overlaps(o) for o in tick_boxes):
                tick_boxes.append(mbb)
                break
            moved.remove()

# Labels: names and coordinates; the ends of a jump give only their coordinates
texts = []
for _, row in keys.iterrows():
    names = str(row[POINT])
    coords = f"({fmt(row[CAPACITY])}, {fmt(row[PROFIT])})"
    texts.append(
        (
            row[CAPACITY],
            row[PROFIT],
            coords if OPEN_END in names or FILLED_END in names else f"{names} {coords}",
            8,
            "normal",
        )
    )

# The formula of each piece, printed next to its piece
for (seg_id, seg), (lo, hi, coef) in zip(df.groupby(SEGMENT, sort=False), PIECES, strict=False):
    c0, c1, c2 = coef
    terms = f"{c1:g}x" if c1 != 1 else "x"
    terms += f" {'−' if c2 < 0 else '+'} {abs(c2):g}x² {'−' if c0 < 0 else '+'} {abs(c0):g}"
    domain = f"{fmt(lo)} ≤ x < {fmt(hi)}" if seg_id < len(PIECES) else f"{fmt(lo)} ≤ x ≤ {fmt(hi)}"
    anchor = seg.iloc[len(seg) // 2]
    texts.append((anchor[CAPACITY], anchor[PROFIT], f"P(x) = {terms},  {domain}", 9, "italic"))

placed = []
leader_px = np.empty((0, 2))
candidates = [
    (dx * r, dy * r)
    for r in (1, 2.4, 4)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1), (0, 1.4), (0, -1.4), (1.4, 0), (-1.4, 0))
]
for x, y, text, size, style in texts:
    best = None
    for dx, dy in candidates:
        ann = ax.annotate(
            text,
            xy=(x, y),
            xytext=(dx * 7, dy * 7),
            textcoords="offset points",
            ha="left" if dx > 0 else ("right" if dx < 0 else "center"),
            va="bottom" if dy > 0 else ("top" if dy < 0 else "center"),
            fontsize=size,
            style=style,
            color=INK if style == "normal" else INK_SOFT,
            zorder=6,
        )
        bb = ann.get_window_extent()
        inside = ax.get_window_extent().contains(bb.x0, bb.y0) and ax.get_window_extent().contains(bb.x1, bb.y1)
        score = (
            10 * count_hits(bb, curve_px, 4)
            + count_hits(bb, axes_px, 3)
            + 2 * count_hits(bb, leader_px, 4)
            + 5 * count_hits(bb, marker_px, 6)
            + 50 * sum(bb.overlaps(o.padded(2 * fig.dpi / 72)) for o in placed + tick_boxes)
            + (0 if inside else 1000)
        )
        if best is None or score < best[0]:
            if best is not None:
                best[1].remove()
            best = (score, ann, abs(dx) + abs(dy))
        else:
            ann.remove()
        if score == 0:
            break
    score, ann, reach = best
    if reach > 3:
        ax.annotate(
            "",
            xy=(x, y),
            xytext=ann.xyann,
            textcoords="offset points",
            arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.7, "shrinkA": 2, "shrinkB": 4},
        )
        start = ax.transData.transform((x, y))
        end = start + np.array(ann.xyann) * fig.dpi / 72
        leader_px = np.vstack([leader_px, np.linspace(start, end, 60)])
    placed.append(ann.get_window_extent())

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # never bbox_inches='tight': it trims the canvas
