""" anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import matplotlib.patches as patches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per event type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Pitch-specific surface colors (not chrome: the pitch is the data canvas)
PITCH_BG = "#24512e" if THEME == "light" else "#1e4d2b"
PITCH_LINE = "#F4F1E6" if THEME == "light" else "#e0e0e0"

# Constants
PITCH_LENGTH = 105  # FIFA standard pitch, meters
PITCH_WIDTH = 68
PITCH_MARGIN = 3  # grass beyond the lines on every side, meters
GOAL_WIDTH = 7.32  # distance between the posts, meters
GOAL_DEPTH = 2  # goal frame behind the goal line, meters
MISS_CLEARANCE = 2  # a missed shot passes at least this far outside a post, meters
SUCCESS = "successful"  # outcome value that is drawn bright
# Per event type, by order of appearance: marker, marker area, outline, alpha (successful, unsuccessful)
MARKERS = ["o", "*", "^", "D", "s", "v", "P", "X"]
MARKER_AREAS = [30, 144, 80, 60, 60, 60, 60, 60]
ALPHAS = [(0.75, 0.35), (0.9, 0.3), (0.8, 0.25), (0.85, 0.35), (0.8, 0.3), (0.8, 0.3), (0.8, 0.3), (0.8, 0.3)]

# Columns: set these to your table's column names
X = "Pitch x (m)"  # role: x
Y = "Pitch y (m)"  # role: y
EVENT_TYPE = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
END_X = "End x (m)"  # role: end_x
END_Y = "End y (m)"  # role: end_y

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
rng = np.random.RandomState(42)

n_passes, n_shots, n_tackles, n_interceptions = 70, 25, 40, 35

pass_x = rng.uniform(10, 95, n_passes)
pass_y = rng.uniform(5, 63, n_passes)
pass_end_x = np.clip(pass_x + rng.uniform(-15, 25, n_passes), 0, 105)
pass_end_y = np.clip(pass_y + rng.uniform(-15, 15, n_passes), 0, 68)
pass_success = rng.choice([True, False], n_passes, p=[0.78, 0.22])

shot_x = rng.uniform(70, 104, n_shots)
shot_y = rng.uniform(15, 53, n_shots)
shot_reach = rng.uniform(0.5, 1.0, n_shots)
shot_aim = rng.uniform(-0.3, 0.3, n_shots)
shot_success = rng.choice([True, False], n_shots, p=[0.35, 0.65])
# Successful shots end between the posts, missed ones pass wide of a post, the lowest reaches are blocked short
half_goal = GOAL_WIDTH / 2
shot_blocked = ~shot_success & (shot_reach < 0.625)
shot_wide = np.sign(shot_aim) * (half_goal + MISS_CLEARANCE + np.abs(shot_aim) / 0.3 * 6)
shot_end_x = np.where(shot_blocked, shot_x + (PITCH_LENGTH - shot_x) * shot_reach, PITCH_LENGTH)
shot_end_y = np.where(
    shot_success,
    PITCH_WIDTH / 2 + shot_aim / 0.3 * (half_goal - 0.36),
    np.where(shot_blocked, shot_y + (PITCH_WIDTH / 2 - shot_y) * shot_aim, PITCH_WIDTH / 2 + shot_wide),
)

tackle_x = rng.uniform(5, 80, n_tackles)
tackle_y = rng.uniform(5, 63, n_tackles)
tackle_success = rng.choice([True, False], n_tackles, p=[0.65, 0.35])

intercept_x = rng.uniform(15, 85, n_interceptions)
intercept_y = rng.uniform(5, 63, n_interceptions)
intercept_success = rng.choice([True, False], n_interceptions, p=[0.80, 0.20])

df = pd.DataFrame(
    {
        EVENT_TYPE: ["pass"] * n_passes
        + ["shot"] * n_shots
        + ["tackle"] * n_tackles
        + ["interception"] * n_interceptions,
        X: np.concatenate([pass_x, shot_x, tackle_x, intercept_x]),
        Y: np.concatenate([pass_y, shot_y, tackle_y, intercept_y]),
        OUTCOME: np.where(
            np.concatenate([pass_success, shot_success, tackle_success, intercept_success]),
            "successful",
            "unsuccessful",
        ),
        END_X: np.concatenate([pass_end_x, shot_end_x, np.full(n_tackles + n_interceptions, np.nan)]),
        END_Y: np.concatenate([pass_end_y, shot_end_y, np.full(n_tackles + n_interceptions, np.nan)]),
    }
)

# Plot: reads only df and the constants above
length, width = PITCH_LENGTH, PITCH_WIDTH
mid_x, mid_y = length / 2, width / 2
lw = 1.5

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.add_patch(
    patches.Rectangle(
        (-PITCH_MARGIN, -PITCH_MARGIN),
        length + 2 * PITCH_MARGIN,
        width + 2 * PITCH_MARGIN,
        facecolor=PITCH_BG,
        edgecolor="none",
        zorder=0,
    )
)

# Pitch outline and markings
line_style = {"linewidth": lw, "edgecolor": PITCH_LINE, "facecolor": "none"}
ax.add_patch(patches.Rectangle((0, 0), length, width, **line_style))
ax.plot([mid_x, mid_x], [0, width], color=PITCH_LINE, linewidth=lw)
ax.add_patch(patches.Circle((mid_x, mid_y), 9.15, **line_style))
ax.plot(mid_x, mid_y, "o", color=PITCH_LINE, markersize=3)

# Penalty areas, goal areas, penalty spots and penalty arcs: left end, then right end mirrored
for side in (0, 1):
    sign = 1 - 2 * side
    edge = length * side
    ax.add_patch(patches.Rectangle((edge - 16.5 * side, mid_y - 20.16), 16.5, 40.32, **line_style))
    ax.add_patch(patches.Rectangle((edge - 5.5 * side, mid_y - 9.16), 5.5, 18.32, **line_style))
    spot_x = edge + sign * 11
    ax.plot(spot_x, mid_y, "o", color=PITCH_LINE, markersize=3)
    ax.add_patch(
        patches.Arc(
            (spot_x, mid_y), 18.3, 18.3, theta1=-53 + 180 * side, theta2=53 + 180 * side, color=PITCH_LINE, linewidth=lw
        )
    )
    # Goal frame behind the goal line, as wide as the distance between the posts
    ax.add_patch(
        patches.Rectangle(
            (edge - GOAL_DEPTH * (1 - side), mid_y - GOAL_WIDTH / 2),
            GOAL_DEPTH,
            GOAL_WIDTH,
            edgecolor=PITCH_LINE,
            facecolor=to_rgba(PITCH_LINE, 0.3),
            linewidth=2.5,
        )
    )

# Corner arcs: radius 1 m, each quarter circle curves into the pitch
for corner_x, corner_y, start in [(0, 0, 0), (length, 0, 90), (length, width, 180), (0, width, 270)]:
    ax.add_patch(
        patches.Arc((corner_x, corner_y), 2, 2, theta1=start, theta2=start + 90, color=PITCH_LINE, linewidth=lw)
    )

# Attacking zone highlight (right third): tactical focal point
ax.add_patch(
    patches.FancyBboxPatch(
        (length * 2 / 3, 5),
        length * 0.31,
        width - 10,
        boxstyle="round,pad=2",
        facecolor=PITCH_LINE,
        alpha=0.07,
        edgecolor="none",
        zorder=1,
    )
)
ax.text(
    length * 0.82,
    width - 2,
    "Attacking Third",
    fontsize=7,
    color=PITCH_LINE,
    alpha=0.9,
    ha="center",
    va="top",
    fontweight="bold",
    path_effects=[pe.withStroke(linewidth=1.5, foreground=PITCH_BG)],
)

# Events: one marker shape and color per event type, outcome as opacity, arrows where an end position exists
legend_handles = []
for i, (event, rows) in enumerate(df.groupby(EVENT_TYPE, sort=False)):
    bright, faded = ALPHAS[i % len(ALPHAS)]
    alpha = np.where(rows[OUTCOME].astype(str) == SUCCESS, bright, faded)
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    for (_, row), a in zip(rows.iterrows(), alpha, strict=True):
        if pd.notna(row[[X, Y, END_X, END_Y]]).all():
            arrow = ax.annotate(
                "",
                xy=(row[END_X], row[END_Y]),
                xytext=(row[X], row[Y]),
                arrowprops={
                    "arrowstyle": "-|>" if i == 1 else "->",
                    "color": color,
                    "lw": 1.0,
                    "alpha": a,
                    "mutation_scale": 12 if i == 1 else 10,
                    "shrinkA": 0,
                    "shrinkB": 0,
                },
            )
            # Thin pale halo keeps arrows readable on the green pitch
            arrow.arrow_patch.set_path_effects([pe.withStroke(linewidth=2.2, foreground=PITCH_LINE, alpha=0.35 * a)])
    ax.scatter(
        rows[X],
        rows[Y],
        marker=MARKERS[i % len(MARKERS)],
        s=MARKER_AREAS[i % len(MARKER_AREAS)],
        c=[to_rgba(color, a) for a in alpha],
        edgecolors="white",
        linewidth=0.4,
        zorder=5,
        path_effects=[pe.withStroke(linewidth=0.8, foreground=PITCH_BG)] if i == 1 else None,
    )
    legend_handles.append(
        Line2D(
            [0],
            [0],
            marker=MARKERS[i % len(MARKERS)],
            color="w",
            markerfacecolor=color,
            markersize=7 if i != 1 else 10,
            label=str(event).capitalize(),
            linestyle="None",
        )
    )
for label, shade in [("Successful (bright)", "#aaaaaa"), ("Unsuccessful (faded)", "#555555")]:
    legend_handles.append(
        Line2D([0], [0], marker="s", color="w", markerfacecolor=shade, markersize=7, label=label, linestyle="None")
    )

# Axes
ax.set_xlim(-PITCH_MARGIN, length + PITCH_MARGIN)
ax.set_ylim(-PITCH_MARGIN, width + PITCH_MARGIN)
ax.set_aspect("equal")
ax.axis("off")

# Title: fontsize scales down only when the title is longer than the 67-char baseline
title = "scatter-pitch-events · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(
    title,
    fontsize=title_fontsize,
    fontweight="medium",
    color=INK,
    pad=12,
    path_effects=[pe.withStroke(linewidth=2, foreground=PAGE_BG)],
)

# Legend
ax.legend(
    handles=legend_handles,
    loc="lower center",
    ncol=6,
    fontsize=8,
    framealpha=0.85,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
    bbox_to_anchor=(0.5, -0.1),
)

# Save: no bbox_inches, to keep the exact 3200x1800 canvas
fig.subplots_adjust(top=0.92, bottom=0.10, left=0.02, right=0.98)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
