""" anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: brand green is reserved for the moving observer's frame,
# ochre for the light lines, the other hues go to the objects in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FRAME_COLOR = IMPRINT_PALETTE[0]
LIGHT_COLOR = IMPRINT_PALETTE[3]
OBJECT_COLORS = [c for c in IMPRINT_PALETTE if c not in (FRAME_COLOR, LIGHT_COLOR)]

# Constants
BETA = 0.6  # speed of the moving observer as a fraction of c, along +x
GAMMA = 1 / np.sqrt(1 - BETA**2)
WORLDLINE = "worldline"  # the spec's kind for one point of a moving object's path
EVENT = "event"  # the spec's kind for a single point


def boost(x, ct):
    """Lorentz transformation into the moving observer's coordinates (x′, ct′)."""
    return GAMMA * (x - BETA * ct), GAMMA * (ct - BETA * x)


# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
X = "Position x (light-minutes)"  # role: x
CT = "Time ct (light-minutes)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("spacetime.csv")
earth_x = 8.3  # Sun–Earth distance in light-minutes
ride = np.linspace(0, 10, 6)  # probe leaves the Sun at the origin event
rest = np.array([-4.0, 10.0])
strike_ct = 7.0
flare_ct = strike_ct - BETA * earth_x  # same probe time ct′ as the lightning strike
df = pd.concat(
    [
        pd.DataFrame({OBJECT: "Solar probe", KIND: WORLDLINE, STEP: range(1, 7), X: BETA * ride, CT: ride}),
        pd.DataFrame({OBJECT: "Sun", KIND: WORLDLINE, STEP: [1, 2], X: [0.0, 0.0], CT: rest}),
        pd.DataFrame({OBJECT: "Earth", KIND: WORLDLINE, STEP: [1, 2], X: [earth_x, earth_x], CT: rest}),
        pd.DataFrame({OBJECT: ["Solar flare"], KIND: [EVENT], STEP: [1], X: [0.0], CT: [round(flare_ct, 2)]}),
        pd.DataFrame({OBJECT: ["Lightning strike"], KIND: [EVENT], STEP: [1], X: [earth_x], CT: [strike_ct]}),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
points = df.dropna(subset=[X, CT])
reach = np.nanmax(np.abs(points[[X, CT]].to_numpy())) if len(points) else 1.0
hi = max(np.nanmax(points[[X, CT]].to_numpy()), 0.5 * reach) + 0.25 * reach
lo = min(np.nanmin(points[[X, CT]].to_numpy()), -0.4 * hi) - 0.06 * reach
span = hi - lo
tol = 1e-6 * span
edge = np.array([lo, hi])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
ax.set_aspect("equal")

# Light cone of the origin event: future and past in one neutral tint
cone_top, cone_bottom = hi, lo
ax.fill([0, -cone_top, cone_top], [0, cone_top, cone_top], color=INK_MUTED, alpha=0.09, lw=0, zorder=0)
ax.fill([0, cone_bottom, -cone_bottom], [0, cone_bottom, cone_bottom], color=INK_MUTED, alpha=0.09, lw=0, zorder=0)
ax.plot(edge, edge, color=LIGHT_COLOR, lw=1.8, zorder=2)
ax.plot(edge, -edge, color=LIGHT_COLOR, lw=1.8, zorder=2)
ax.text(
    0.92 * lo,
    -0.92 * lo,
    "light  x = −ct",
    rotation=-45,
    rotation_mode="anchor",
    transform_rotates_text=True,
    ha="left",
    va="bottom",
    fontsize=8,
    color=LIGHT_COLOR,
    fontweight="bold",
)
ax.text(-0.3 * hi, 0.86 * hi, "FUTURE", ha="center", fontsize=9, color=INK_MUTED, fontweight="bold")
ax.text(-0.35 * lo, 0.82 * lo, "PAST", ha="center", fontsize=9, color=INK_MUTED, fontweight="bold")
ax.text(0.97 * lo, 0.25 * abs(lo), "ELSEWHERE", ha="left", fontsize=9, color=INK_MUTED, fontweight="bold")

# Upright axes of the resting observer, through the origin in neutral ink
ax.axhline(0, color=INK, lw=1.2, zorder=3)
ax.axvline(0, color=INK, lw=1.2, zorder=3)

# Tilted axes of the moving observer: ct′ is x = β·ct, x′ is ct = β·x
ax.plot(BETA * edge, edge, color=FRAME_COLOR, lw=1.4, zorder=3)
ax.plot(edge, BETA * edge, color=FRAME_COLOR, lw=1.4, zorder=3)
ax.text(BETA * hi + 0.02 * span, hi - 0.035 * span, "ct′", fontsize=12, color=FRAME_COLOR, fontweight="bold")
ax.text(hi - 0.035 * span, BETA * hi + 0.02 * span, "x′", fontsize=12, color=FRAME_COLOR, fontweight="bold")

# Tilted ticks: one unit of x′ or ct′ is √((1+β²)/(1−β²)) times longer on the page
step = np.diff(MaxNLocator(nbins=8).tick_values(lo, hi)[:2])[0]
tick_len = 0.011 * span
perp_ct = np.array([1.0, -BETA]) / np.hypot(1.0, BETA)
perp_x = np.array([BETA, -1.0]) / np.hypot(1.0, BETA)
for k in np.arange(np.floor(lo / step) * step, hi + step, step):
    if abs(k) < tol:
        continue
    on_ct = np.array([GAMMA * BETA * k, GAMMA * k])
    on_x = np.array([GAMMA * k, GAMMA * BETA * k])
    for point, perp in ((on_ct, perp_ct), (on_x, perp_x)):
        if lo < point.min() and point.max() < hi:
            ax.plot(*np.c_[point - perp * tick_len, point + perp * tick_len], color=FRAME_COLOR, lw=1.2, zorder=3)
            # Label on the side facing away from the light line x = ct
            away = 1.0 if point[0] > point[1] else -1.0
            ax.text(
                *(point + away * perp * 2.0 * tick_len),
                f"{k:g}".replace("-", "−"),
                ha="left" if away > 0 else "right",
                va="top" if away > 0 else "bottom",
                fontsize=8,
                color=FRAME_COLOR,
            )

ax.text(
    0.04 * span,
    hi - 0.02 * span,
    f"Moving frame (x′, ct′):\nv = {BETA:g}c,  γ = {GAMMA:.2f}",
    va="top",
    linespacing=1.4,
    fontsize=9,
    color=FRAME_COLOR,
    fontweight="bold",
)

# Worldlines in step order, thicker than the axes they may run along
lines = points[points[KIND] == WORLDLINE].sort_values(STEP, kind="stable")
others = iter(OBJECT_COLORS)
for name, path in lines.groupby(OBJECT, sort=False):
    on_frame = np.allclose(path[X], BETA * path[CT], atol=tol * 1e3)
    color = FRAME_COLOR if on_frame else next(others)
    ax.plot(path[X], path[CT], color=color, lw=3.4, solid_capstyle="round", zorder=4)
    top = path.iloc[-1]
    # Labels on the right half sit left of the line's top, clear of the light line
    label_left = on_frame or top[X] > (lo + hi) / 2
    ax.text(
        top[X] + (-0.015 * span if label_left else 0.015 * span),
        top[CT],
        str(name),
        ha="right" if label_left else "left",
        va="bottom" if on_frame else "top",
        fontsize=9,
        color=color,
        fontweight="bold",
        zorder=6,
    )

# Events: lines parallel to the tilted axes lead to their x′ and ct′, a label gives both coordinates
events = points[points[KIND] == EVENT]
for _, row in events.iterrows():
    x, ct = row[X], row[CT]
    xp, ctp = boost(x, ct)
    color = next(others)
    off_axes = min(abs(x), abs(ct), abs(x - BETA * ct), abs(ct - BETA * x)) > tol
    if off_axes:
        feet = np.array([[GAMMA * BETA * ctp, GAMMA * ctp], [GAMMA * xp, GAMMA * BETA * xp]])
        for foot in feet:
            ax.plot([x, foot[0]], [ct, foot[1]], color=FRAME_COLOR, lw=1.8, ls=(0, (4, 2.5)), zorder=5)
        ax.scatter(*feet.T, s=40, color=PAGE_BG, edgecolors=FRAME_COLOR, linewidth=1.6, zorder=6)
        ax.plot([x, x, 0], [0, ct, ct], color=INK_MUTED, lw=0.9, ls=(0, (2, 3)), zorder=2)
    ax.scatter(x, ct, s=150, color=color, edgecolors=INK, linewidth=1.0, zorder=7)
    # Right-half boxes sit lower right of the event, under the x′ axis; left-half boxes up in the future cone
    right_half = x > (lo + hi) / 2
    box_x = x + 0.025 * span
    ax.annotate(
        f"{row[OBJECT]}\n(x, ct) = ({x:.1f}, {ct:.1f})\n(x′, ct′) = ({xp:.1f}, {ctp:.1f})".replace("-", "−"),
        xy=(x, ct),
        xytext=(box_x, BETA * box_x - 0.075 * span) if right_half else (-25, 90),
        textcoords="data" if right_half else "offset points",
        ha="left" if right_half else "right",
        va="top" if right_half else "bottom",
        fontsize=8,
        color=INK,
        arrowprops={"arrowstyle": "-", "color": color, "lw": 1.2, "shrinkB": 7},
        bbox={"boxstyle": "round,pad=0.35", "facecolor": ELEVATED_BG, "edgecolor": color, "alpha": 0.95},
        zorder=8,
    )

# Events simultaneous for the moving observer share one line parallel to the x′ axis
probe_times = np.round(boost(events[X].to_numpy(), events[CT].to_numpy())[1], 6)
for ctp in pd.Series(probe_times).value_counts().loc[lambda c: c > 1].index:
    ax.plot(edge, BETA * edge + ctp / GAMMA, color=FRAME_COLOR, lw=1.2, alpha=0.55, zorder=3)
    # Label right of the Earth line, where the line runs below the light line
    label_x = events[X].max() + 0.07 * span
    ax.text(
        label_x,
        BETA * label_x + ctp / GAMMA + 0.008 * span,
        f"simultaneous,\nct′ = {ctp:.1f}".replace("-", "−"),
        rotation=np.degrees(np.arctan(BETA)),
        rotation_mode="anchor",
        transform_rotates_text=True,
        va="bottom",
        fontsize=8,
        color=FRAME_COLOR,
        fontweight="bold",
    )

# Style
ax.set_title("line-spacetime-minkowski · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(X, fontsize=10, color=INK)
ax.set_ylabel(CT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.xaxis.set_major_locator(MaxNLocator(nbins=8))
ax.yaxis.set_major_locator(MaxNLocator(nbins=8))
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.grid(True, alpha=0.1, linewidth=0.6, color=INK)

fig.subplots_adjust(left=0.1, right=0.97, bottom=0.08, top=0.94)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
