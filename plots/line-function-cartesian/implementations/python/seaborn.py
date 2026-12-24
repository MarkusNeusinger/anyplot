"""anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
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

# Constants: f(x) = x + 4/x², one piece on each side of the vertical asymptote x = 0
X_VIEW = (-5.5, 6.5)  # shown x range
Y_VIEW = (-5.5, 9.5)  # shown y range: the curve leaves it at the top beside x = 0
PIECES = [(-5.5, -0.15), (0.15, 6.5)]  # x ranges of the pieces; y is far beyond the view at their inner ends
NUMERATOR = [4, 0, 0, 1]  # f(x) = (x³ + 4) / x²: its roots are the roots of the numerator
DERIVATIVE_NUMERATOR = [-8, 0, 0, 1]  # f'(x) = (x³ − 8) / x³: the turning points


def fmt(v):
    """Round to two decimals (two significant digits below 0.01); whole numbers show no decimals."""
    if abs(v - round(v)) < 1e-9:
        return f"{round(v):d}".replace("-", "−")
    text = f"{v:.2g}" if abs(v) < 0.01 else f"{v:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


# Columns: set these to your table's column names
SEGMENT = "segment"  # role: segment
X = "x"  # role: x
Y = "y"  # role: y
POINT = "point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
roots = [r.real for r in np.polynomial.Polynomial(NUMERATOR).roots() if abs(r.imag) < 1e-9]
turns = [r.real for r in np.polynomial.Polynomial(DERIVATIVE_NUMERATOR).roots() if abs(r.imag) < 1e-9]
rows = []
for seg, (lo, hi) in enumerate(PIECES, start=1):
    xs = np.linspace(lo, hi, 800)
    rows += [{SEGMENT: seg, X: x, Y: x + 4 / x**2, POINT: None} for x in xs]
    key = {}
    for r in roots:
        if lo <= r <= hi:
            key.setdefault(r, []).append("root")
    for t in turns:
        if lo <= t <= hi:
            key.setdefault(t, []).append("local minimum")
    for x, names in key.items():
        rows.append({SEGMENT: seg, X: x, Y: x + 4 / x**2, POINT: " and ".join(names)})
df = pd.DataFrame(rows).sort_values([SEGMENT, X], ignore_index=True)

# Plot: reads only df and the constants above — see default-style-guide.md "Visual Sizing Defaults"
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
ax.set_xlim(*X_VIEW)
ax.set_ylim(*Y_VIEW)

# Dashed oblique asymptote y = x across the whole plot, lighter than the curve
asym_x = np.array(X_VIEW)
ax.plot(asym_x, asym_x, color=INK_MUTED, linewidth=1.4, linestyle=(0, (6, 4)), zorder=2)

# Each segment is its own line: units= keeps seaborn from joining the pieces across the asymptote
sns.lineplot(data=df, x=X, y=Y, units=SEGMENT, estimator=None, sort=True, color=BRAND, linewidth=2.6, ax=ax, zorder=3)

# Key points: filled markers on the curve
keys = df[df[POINT].notna()].dropna(subset=[X, Y])
sns.scatterplot(data=keys, x=X, y=Y, color=BRAND, s=70, edgecolor=PAGE_BG, linewidth=1.2, legend=False, ax=ax, zorder=5)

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
    X,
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
    Y,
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
ax.xaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
ax.yaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
ax.tick_params(axis="both", labelsize=8, length=3, colors=INK_SOFT)
ax.xaxis.set_major_formatter(lambda v, _: "" if abs(v) < 1e-9 else fmt(v))
ax.yaxis.set_major_formatter(lambda v, _: "" if abs(v) < 1e-9 else fmt(v))
ax.grid(True, linewidth=0.6)

ax.set_title(
    "line-function-cartesian · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)
plt.tight_layout()
fig.canvas.draw()

# Obstacles in display pixels: the curve, both axis lines, the asymptote and the markers
curve_px = ax.transData.transform(df[[X, Y]].to_numpy(dtype=float))
axis_x = np.linspace(*ax.get_xlim(), 800)
axis_y = np.linspace(*ax.get_ylim(), 800)
axes_px = np.vstack(
    [
        ax.transData.transform(np.column_stack([axis_x, np.zeros_like(axis_x)])),
        ax.transData.transform(np.column_stack([np.zeros_like(axis_y), axis_y])),
    ]
)
asym_px = ax.transData.transform(np.column_stack([axis_x, axis_x]))
marker_px = ax.transData.transform(keys[[X, Y]].to_numpy(dtype=float))


def count_hits(bb, points, pad):
    """Number of points inside a bounding box grown by pad pixels."""
    inside = (points[:, 0] > bb.x0 - pad) & (points[:, 0] < bb.x1 + pad)
    return int(np.sum(inside & (points[:, 1] > bb.y0 - pad) & (points[:, 1] < bb.y1 + pad)))


# A tick label the curve, the asymptote or a marker covers moves to the other side of its axis, or aside
moves = {
    0: [((0, 5), "center", "bottom"), ((8, -4), "left", "top"), ((-8, -4), "right", "top")],
    1: [
        ((5, 0), "left", "center"),
        ((-4, -8), "right", "top"),
        ((-4, 8), "right", "bottom"),
        ((10, 0), "left", "center"),
    ],
}
tick_boxes = [x_name.get_window_extent(), y_name.get_window_extent()]


def blocked(bb):
    """True when a box touches the curve, the asymptote or a marker."""
    return count_hits(bb, curve_px, 3) + count_hits(bb, asym_px, 3) + count_hits(bb, marker_px, 8) > 0


for axis_name, labels in enumerate((ax.get_xticklabels(), ax.get_yticklabels())):
    for lab in labels:
        if not lab.get_text() or not lab.get_visible():
            continue
        bb = lab.get_window_extent()
        if not blocked(bb):
            tick_boxes.append(bb)
            continue
        lab.set_visible(False)
        if count_hits(bb, marker_px, 130):  # a key point stands here: its own label marks the place
            continue
        pos = lab.get_position()
        for offset, ha, va in moves[axis_name]:
            moved = ax.annotate(
                lab.get_text(),
                xy=(pos[0], 0) if axis_name == 0 else (0, pos[1]),
                xytext=offset,
                textcoords="offset points",
                ha=ha,
                va=va,
                fontsize=8,
                color=INK_SOFT,
            )
            mbb = moved.get_window_extent()
            if not blocked(mbb) and not any(mbb.overlaps(o) for o in tick_boxes):
                tick_boxes.append(mbb)
                break
            moved.remove()

placed = []

# The name of the vertical asymptote x = 0 (the y-axis line stands for it), at the lower end of that axis
placed.append(
    ax.annotate(
        "x = 0",
        xy=(0, Y_VIEW[0]),
        xytext=(6, 4),
        textcoords="offset points",
        ha="left",
        va="bottom",
        fontsize=9,
        color=INK_SOFT,
    ).get_window_extent()
)

# The formula, once, above the right piece and without a leader
right = df[df[SEGMENT] == df[SEGMENT].max()]
anchor = right.iloc[int(len(right) * 0.68)]
placed.append(
    ax.annotate(
        "f(x) = x + 4/x²",
        xy=(anchor[X], anchor[Y]),
        xytext=(0, 14),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=10,
        style="italic",
        color=INK_SOFT,
    ).get_window_extent()
)

# Labels: names and coordinates for the key points, the equation for the oblique asymptote
texts = [
    (row[X], row[Y], f"{row[POINT]} ({fmt(row[X])}, {fmt(row[Y])})", 8, "normal", INK) for _, row in keys.iterrows()
]
asym_at = X_VIEW[1] * 0.8
texts.append((asym_at, asym_at, "y = x", 9, "italic", INK_SOFT))

leader_px = np.empty((0, 2))
candidates = [
    (dx * r, dy * r)
    for r in (1, 2.4, 4)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1), (0, 1.4), (0, -1.4), (1.4, 0), (-1.4, 0))
]
for x, y, text, size, style, color in texts:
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
            color=color,
            zorder=6,
        )
        bb = ann.get_window_extent()
        inside = ax.get_window_extent().contains(bb.x0, bb.y0) and ax.get_window_extent().contains(bb.x1, bb.y1)
        reach = abs(dx) + abs(dy)
        crossing = 0
        if reach > 3:
            lead = np.linspace(
                ax.transData.transform((x, y)),
                ax.transData.transform((x, y)) + np.array([dx, dy]) * 7 * fig.dpi / 72,
                40,
            )
            crossing = int(np.sum(np.min(np.hypot(*(lead[:, None] - asym_px[None]).transpose(2, 0, 1)), axis=1) < 6))
        score = (
            30 * crossing
            + 10 * count_hits(bb, curve_px, 4)
            + 10 * count_hits(bb, asym_px, 4)
            + 3 * count_hits(bb, axes_px, 12)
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
