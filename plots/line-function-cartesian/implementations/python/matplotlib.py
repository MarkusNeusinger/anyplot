"""anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, MultipleLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the curve and all its markers

# Constants: f(x) = (x² − 8x) / (x − 9) as numerator and denominator polynomials (highest power first)
NUMERATOR = [1.0, -8.0, 0.0]
DENOMINATOR = [1.0, -9.0]
X_WINDOW = (-7.0, 21.0)  # plotted range of x
Y_WINDOW = (-9.0, 23.0)  # plotted range of y; the curve leaves it beside the vertical asymptote
QUOTIENT, _ = np.polydiv(NUMERATOR, DENOMINATOR)  # the oblique asymptote y = QUOTIENT(x)
FORMULA = "f(x) = (x² − 8x) / (x − 9)"


def fmt(value):
    """Round to two decimals (two significant digits below 0.01), whole numbers without decimals."""
    if abs(value - round(value)) < 1e-9:
        text = f"{round(value):d}"
    elif abs(value) < 0.01:
        text = f"{value:.2g}"
    else:
        text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text.replace("-", "−")


def f(t):
    """The function value, for the sampled grid and for the turning-point test."""
    return np.polyval(NUMERATOR, t) / np.polyval(DENOMINATOR, t)


# Columns: set these to your table's column names
SEGMENT = "segment"  # role: segment
X = "x"  # role: x
Y = "y"  # role: y
POINT = "point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("function.csv")
poles = np.roots(DENOMINATOR).real  # vertical asymptotes, where the curve breaks
slope_numerator = np.polysub(
    np.polymul(np.polyder(NUMERATOR), DENOMINATOR), np.polymul(NUMERATOR, np.polyder(DENOMINATOR))
)
keys = {}
for root in np.roots(NUMERATOR).real:
    keys.setdefault(root, []).append("y-intercept, root" if abs(root) < 1e-9 else "root")
for turn in np.roots(slope_numerator).real:
    side = f(turn + 0.01) - f(turn)
    keys.setdefault(turn, []).append("local minimum" if side > 0 else "local maximum")
# Each piece runs from the window edge toward its asymptote with ever finer steps, so y leaves the window
edges = [X_WINDOW[0], *poles, X_WINDOW[1]]
frames = []
for number, (start, stop) in enumerate(zip(edges[:-1], edges[1:], strict=True), start=1):
    gap = np.geomspace(1e-4, stop - start, 500)
    grid = stop - gap if stop in poles else start + gap
    grid = np.union1d(grid, [value for value in keys if start <= value <= stop])
    frames.append(
        pd.DataFrame(
            {
                SEGMENT: number,
                X: grid,
                Y: f(grid),
                POINT: [", ".join(keys[value]) if value in keys else "" for value in grid],
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.04, right=0.95, top=0.9, bottom=0.05)
ax.set_xlim(df[X].min(), df[X].max())
ax.set_ylim(*Y_WINDOW)

# Each unbroken piece is its own line, never joined across the asymptote
pieces = [piece for _, piece in df.groupby(SEGMENT, sort=True)]
for piece in pieces:
    ax.plot(piece[X], piece[Y], color=BRAND, linewidth=2.5, solid_capstyle="round", zorder=3)
# A vertical asymptote lies where one piece ends and the next begins
breaks = [(left[X].max() + right[X].min()) / 2 for left, right in zip(pieces[:-1], pieces[1:], strict=True)]

# Asymptotes: dashed, lighter than the curve, each with its equation beside its own line
for position in breaks:
    ax.axvline(position, color=INK_MUTED, linestyle=(0, (6, 4)), linewidth=1.3, zorder=1)
    ax.annotate(
        f"x = {fmt(position)}",
        xy=(position, Y_WINDOW[0]),
        xytext=(6, 22),
        textcoords="offset points",
        ha="left",
        va="bottom",
        fontsize=9,
        color=INK_SOFT,
    )
oblique = np.poly1d(QUOTIENT)
ax.plot(df[X], oblique(df[X]), color=INK_MUTED, linestyle=(0, (6, 4)), linewidth=1.3, zorder=1)
screen = ax.transData.transform([(0, oblique(0)), (1, oblique(1))])
angle = np.degrees(np.arctan2(*(screen[1] - screen[0])[::-1]))
sign = "+" if QUOTIENT[1] >= 0 else "−"
x_text = X_WINDOW[0] + 0.86 * (X_WINDOW[1] - X_WINDOW[0])  # right end, below the line, where the curve is above it
ax.annotate(
    f"y = {'' if QUOTIENT[0] == 1 else fmt(QUOTIENT[0])}x {sign} {fmt(abs(QUOTIENT[1]))}",
    xy=(x_text, oblique(x_text)),
    xytext=(10, -8),
    textcoords="offset points",
    ha="center",
    va="top",
    rotation=angle,
    rotation_mode="anchor",
    fontsize=9,
    color=INK_SOFT,
)

# Key points: filled markers on the curve, labeled with name and coordinates
LABELS = {
    "local maximum": {"xytext": (-10, -10), "va": "top"},  # under its arch
    "local minimum": {
        "xytext": (32, 34),
        "va": "bottom",
        "arrowprops": {"arrowstyle": "-", "color": INK_MUTED, "lw": 0.8},
    },
    "root": {"xytext": (-6, -12), "va": "top", "ha": "right"},  # below the axis, clear of the falling branch
}
marked = df[df[POINT].fillna("").astype(str) != ""].dropna(subset=[X, Y])
for _, row in marked.iterrows():
    names = str(row[POINT])
    vx, vy = row[X], row[Y]
    ax.scatter(vx, vy, s=70, color=BRAND, edgecolors=BRAND, linewidths=2, zorder=5, clip_on=False)
    if abs(vx) < 1e-9:  # on the y axis: label to its upper left, clear of the axis and the curve
        place = {"xytext": (-10, 4), "va": "bottom", "ha": "right"}
    else:
        place = {"ha": "center"} | next((v for k, v in LABELS.items() if k in names), LABELS["root"])
    label = f"{names} ({fmt(vx)}, {fmt(vy)})"
    if len(label) > 15:  # long labels take two lines, which fit under the arch and inside the bowl
        label = label.replace(" (", "\n(")
    ax.annotate(label, xy=(vx, vy), textcoords="offset points", fontsize=8.5, color=INK, zorder=6, **place)

# Formula, once, in the free space right of the vertical asymptote below the curve
ax.text(
    df[X].max() - 0.2 * (df[X].max() - df[X].min()),
    Y_WINDOW[0] + 0.5 * (Y_WINDOW[1] - Y_WINDOW[0]) - 3,
    FORMULA,
    ha="center",
    va="center",
    fontsize=10,
    color=INK,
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
    X,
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
    Y,
    xy=(0, 1),
    xycoords=ax.get_xaxis_transform(),
    xytext=(10, -2),
    textcoords="offset points",
    ha="left",
    va="top",
    fontsize=10,
    color=INK,
)

# Ticks beside the axis lines; no 0 at the origin, and none where a root marker already names the place
hidden = marked.loc[(marked[Y].abs() < 1e-9) & (marked[X].abs() > 1e-9), X].tolist()  # roots off the origin
no_zero = FuncFormatter(lambda value, _: "" if abs(value) < 1e-9 else fmt(value))
no_root = FuncFormatter(lambda value, _: "" if min(abs(value - h) for h in [0.0, *hidden]) < 1e-9 else fmt(value))
ax.xaxis.set_major_locator(MultipleLocator(4))
ax.yaxis.set_major_locator(MultipleLocator(4))
ax.xaxis.set_major_formatter(no_root)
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
