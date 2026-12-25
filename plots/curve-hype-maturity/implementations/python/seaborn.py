""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.text import Text


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential marks ramp: ordered year classes take even steps of it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.11, 0.29, 0.45, 0.72]  # positions where one phase ends and the next begins
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
CLASS_MARKERS = dict(zip(YEAR_CLASSES, ["o", "s", "^", "D"], strict=True))


def hype_curve(t):
    """Expectations: a narrow bell for the peak plus a slow logistic rise to the plateau."""
    return np.exp(-(((t - 0.2) / 0.065) ** 2)) + 0.12 + 0.48 / (1 + np.exp(-(t - 0.6) / 0.065))


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position along the curve"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("city_services.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Robotic street sweepers",
            "Autonomous refuse trucks",
            "Urban air taxis",
            "Drone parcel lockers",
            "City digital twins",
            "Autonomous shuttle buses",
            "Smart waste bin sensors",
            "Blockchain land registry",
            "Shared e-scooters",
            "Adaptive traffic signals",
            "Air quality sensor network",
            "Smart water meters",
            "Contactless transit fares",
            "Online building permits",
        ],
        POSITION: [0.04, 0.08, 0.15, 0.18, 0.22, 0.26, 0.32, 0.36, 0.41, 0.51, 0.58, 0.66, 0.79, 0.91],
        YEARS: [
            "Over 10 years",
            "5 to 10 years",
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "Over 10 years",
            "Under 2 years",
            "2 to 5 years",
            "Under 2 years",
            "2 to 5 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
# The full ordered scale when the data speaks its terms (absent classes keep their step); otherwise the data's own order
present = list(df[YEARS].dropna().unique())
scale = YEAR_CLASSES if set(present) & set(YEAR_CLASSES) else []
classes = scale + [c for c in present if c not in scale]
steps = np.linspace(0, 1, len(classes))
class_colors = {c: imprint_seq(s) for c, s in zip(classes, steps, strict=True)}
class_markers = {c: CLASS_MARKERS.get(c, "P") for c in classes}

points = df.assign(Expectations=hype_curve(df[POSITION].astype(float)))
grid = np.linspace(0, 1, 600)
curve = hype_curve(grid)
y_top = curve.max() * 1.12

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
ax.set_xlim(0, 1)
ax.set_ylim(0, y_top)

for limit in PHASE_LIMITS:
    ax.axvline(limit, color=MUTED, linewidth=0.7, alpha=0.7, zorder=1)
sns.lineplot(x=grid, y=curve, color=INK_SOFT, linewidth=2.6, ax=ax, zorder=2)
sns.scatterplot(
    data=points,
    x=POSITION,
    y="Expectations",
    hue=YEARS,
    hue_order=classes,
    palette=class_colors,
    style=YEARS,
    style_order=classes,
    markers=class_markers,
    s=150,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    legend=False,
    ax=ax,
    zorder=4,
)

# Phase names in one row below the time axis, centred under each phase
bounds = [0.0, *PHASE_LIMITS, 1.0]
for name, left, right in zip(PHASES, bounds[:-1], bounds[1:], strict=True):
    ax.text(
        (left + right) / 2,
        -0.03,
        name,
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="top",
        fontsize=9,
        color=INK_SOFT,
    )

# Legend: every class keeps its step and entry, whatever the data holds
handles = [
    Line2D(
        [],
        [],
        marker=class_markers[c],
        linestyle="",
        markersize=8,
        markerfacecolor=class_colors[c],
        markeredgecolor=PAGE_BG,
        label=c,
    )
    for c in classes
]
legend = ax.legend(handles=handles, title=YEARS, loc="upper right", fontsize=8, title_fontsize=9, frameon=True)
legend.get_frame().set_linewidth(0.6)
note = ax.text(
    0.99,
    0.03,
    "Positions are illustrative assessments",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=7.5,
    color=MUTED,
    style="italic",
)

# Style
title = "Hype Curve of City Services · curve-hype-maturity · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), color=INK)
ax.set_xlabel("Time", fontsize=10, labelpad=18)
ax.set_ylabel("Expectations", fontsize=10)
ax.set_xticks([])
ax.set_yticks([])
sns.despine(ax=ax)
plt.tight_layout()

# Labels: try spots around each marker, nearest first, and keep the first that touches no curve,
# marker, label, leader line, legend or note; markers themselves never move
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
to_px = ax.transData.transform
curve_px = to_px(np.column_stack([np.linspace(0, 1, 1500), hype_curve(np.linspace(0, 1, 1500))]))
drawn = points.dropna(subset=[POSITION, "Expectations"])
marker_px = to_px(drawn[[POSITION, "Expectations"]].to_numpy(float))
radius = np.sqrt(150) / 2 * fig.dpi / 72
axes_box = ax.get_window_extent()
blocked = [legend.get_window_extent(renderer).padded(6), note.get_window_extent(renderer).padded(6)]
leaders = []
leader_paths = []  # sampled leader segments, so later label boxes keep clear of them
angles = np.deg2rad(np.arange(0, 360, 15))
angles = angles[np.argsort(np.abs(np.sin(2 * angles)), kind="stable")]  # beside, above, below first
ring = [(d, a) for d in (0, 1, 2, 3, 4, 5, 6, 8, 10, 12) for a in angles]
# Chosen spots for three names: (text, angle in degrees, distance steps); they are placed first so the rest keep clear
CHOSEN = {
    "Autonomous refuse trucks": ("Autonomous refuse\ntrucks", [0, 15, -15], (0, 1)),
    "Smart waste bin sensors": ("Smart waste\nbin sensors", [50, 40, 60, 70], (2, 3, 4, 5)),
    "Blockchain land registry": ("Blockchain land registry", [270, 285, 255], (0, 1)),
}
order = sorted(range(len(drawn)), key=lambda i: drawn[TECHNOLOGY].iloc[i] not in CHOSEN)

for k in order:
    row = drawn.iloc[k]
    mx, my = marker_px[k]
    text = row[TECHNOLOGY]
    spots = ring
    if text in CHOSEN:
        text, degrees, steps_allowed = CHOSEN[text]
        spots = [(d, np.deg2rad(a)) for d in steps_allowed for a in degrees]
    for step, angle in spots:
        reach = radius + 6 + step * 22
        dx, dy = np.cos(angle) * reach, np.sin(angle) * reach
        ha = "left" if dx > 0.35 * reach else "right" if dx < -0.35 * reach else "center"
        va = "bottom" if dy > 0.35 * reach else "top" if dy < -0.35 * reach else "center"
        leader = step > 1
        label = ax.annotate(
            text,
            xy=(row[POSITION], row["Expectations"]),
            xytext=(dx * 72 / fig.dpi, dy * 72 / fig.dpi),
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=8,
            color=INK,
            zorder=5,
            arrowprops={
                "arrowstyle": "-",
                "color": MUTED,
                "linewidth": 0.7,
                "shrinkA": 2,
                "shrinkB": radius * 72 / fig.dpi + 1,
            }
            if leader
            else None,
        )
        label.update_positions(renderer)
        box = Text.get_window_extent(label, renderer).padded(4)  # the text alone, without its leader
        inside = box.x0 > axes_box.x0 and box.x1 < axes_box.x1 and box.y0 > axes_box.y0 and box.y1 < axes_box.y1
        hits_curve = np.any(
            (curve_px[:, 0] > box.x0)
            & (curve_px[:, 0] < box.x1)
            & (curve_px[:, 1] > box.y0)
            & (curve_px[:, 1] < box.y1)
        )
        near_x = np.clip(marker_px[:, 0], box.x0, box.x1)
        near_y = np.clip(marker_px[:, 1], box.y0, box.y1)
        gaps = np.hypot(marker_px[:, 0] - near_x, marker_px[:, 1] - near_y)
        hits_marker = np.any(gaps < radius + 2)
        hits_box = any(box.overlaps(other) for other in blocked) or any(
            np.any((s[:, 0] > box.x0) & (s[:, 0] < box.x1) & (s[:, 1] > box.y0) & (s[:, 1] < box.y1))
            for s in leader_paths
        )
        start = np.array([(box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2])
        # a label without a leader must sit closer to its own marker than to any other
        hits_marker = hits_marker or (not leader and gaps[k] > np.min(gaps) + 1)
        crosses = False
        if leader:
            seg = np.linspace(start, (mx, my), 60)[:-8]
            others = np.delete(marker_px, k, axis=0)
            crosses = (
                bool(len(others))
                and np.min(np.hypot(seg[:, None, 0] - others[None, :, 0], seg[:, None, 1] - others[None, :, 1]))
                < radius + 3
            )
            for p0, p1 in leaders:
                d1, d2 = p1 - p0, seg[-1] - seg[0]
                denom = d1[0] * d2[1] - d1[1] * d2[0]
                if abs(denom) > 1e-9:
                    u = ((seg[0] - p0)[0] * d2[1] - (seg[0] - p0)[1] * d2[0]) / denom
                    v = ((seg[0] - p0)[0] * d1[1] - (seg[0] - p0)[1] * d1[0]) / denom
                    crosses = crosses or (0 < u < 1 and 0 < v < 1)
            crosses = crosses or any(
                np.any((seg[:, 0] > b.x0) & (seg[:, 0] < b.x1) & (seg[:, 1] > b.y0) & (seg[:, 1] < b.y1))
                for b in blocked
            )
        if inside and not (hits_curve or hits_marker or hits_box or crosses):
            if leader:
                leaders.append((start, np.array([mx, my])))
                leader_paths.append(seg)
            blocked.append(box)
            break
        label.remove()
    else:  # no free spot: keep the name right beside its marker rather than lose it
        ax.annotate(
            row[TECHNOLOGY],
            xy=(row[POSITION], row["Expectations"]),
            xytext=(radius * 72 / fig.dpi + 4, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=8,
            color=INK,
            zorder=5,
        )

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
