""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
TICK_EVERY_DAYS = 14  # spacing of the date ticks
AXIS_PAD_DAYS = 2  # empty days left of the first bar
AXIS_TAIL_DAYS = 7  # empty days right of the last bar
DEPENDENCY_SEP = ";"  # separates the predecessor names inside one depends_on cell
LINK_OFFSET_DAYS = 2.5  # horizontal run of an arrow out of a bar end and into a bar start

# Columns: set these to your table's column names
TASK = "task"  # role: task
START = "start"  # role: start
END = "end"  # role: end
GROUP = "group"  # role: group
DEPENDS_ON = "depends_on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("tasks.csv")
tasks_data = [
    # Requirements Phase
    {TASK: "Requirements Gathering", START: "2024-01-01", END: "2024-01-14", GROUP: "Requirements", DEPENDS_ON: ""},
    {
        TASK: "Requirements Review",
        START: "2024-01-15",
        END: "2024-01-21",
        GROUP: "Requirements",
        DEPENDS_ON: "Requirements Gathering",
    },
    {
        TASK: "Requirements Sign-off",
        START: "2024-01-22",
        END: "2024-01-25",
        GROUP: "Requirements",
        DEPENDS_ON: "Requirements Review",
    },
    # Design Phase
    {
        TASK: "System Architecture",
        START: "2024-01-26",
        END: "2024-02-08",
        GROUP: "Design",
        DEPENDS_ON: "Requirements Sign-off",
    },
    {
        TASK: "Database Design",
        START: "2024-02-09",
        END: "2024-02-20",
        GROUP: "Design",
        DEPENDS_ON: "System Architecture",
    },
    {TASK: "UI/UX Design", START: "2024-02-09", END: "2024-02-22", GROUP: "Design", DEPENDS_ON: "System Architecture"},
    {
        TASK: "Design Review",
        START: "2024-02-23",
        END: "2024-02-28",
        GROUP: "Design",
        DEPENDS_ON: "Database Design;UI/UX Design",
    },
    # Development Phase
    {TASK: "Backend Core", START: "2024-02-29", END: "2024-03-18", GROUP: "Development", DEPENDS_ON: "Design Review"},
    {TASK: "API Development", START: "2024-03-19", END: "2024-04-05", GROUP: "Development", DEPENDS_ON: "Backend Core"},
    {
        TASK: "Frontend Components",
        START: "2024-04-06",
        END: "2024-04-22",
        GROUP: "Development",
        DEPENDS_ON: "UI/UX Design;API Development",
    },
    {
        TASK: "Integration",
        START: "2024-04-23",
        END: "2024-05-06",
        GROUP: "Development",
        DEPENDS_ON: "API Development;Frontend Components",
    },
    # Testing Phase
    {TASK: "Unit Testing", START: "2024-03-19", END: "2024-04-05", GROUP: "Testing", DEPENDS_ON: "Backend Core"},
    {
        TASK: "Integration Testing",
        START: "2024-05-07",
        END: "2024-05-17",
        GROUP: "Testing",
        DEPENDS_ON: "Integration;Unit Testing",
    },
    {TASK: "UAT", START: "2024-05-20", END: "2024-05-31", GROUP: "Testing", DEPENDS_ON: "Integration Testing"},
    {TASK: "Bug Fixes", START: "2024-06-03", END: "2024-06-14", GROUP: "Testing", DEPENDS_ON: "UAT"},
]

df = pd.DataFrame(tasks_data)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
ref_date = df[START].min()
start_num = (df[START] - ref_date).dt.days
end_num = (df[END] - ref_date).dt.days

# Y positions: group header row, then individual task rows
groups = list(df[GROUP].unique())
phase_colors = {group: IMPRINT_PALETTE[i] for i, group in enumerate(groups)}

y_positions = {}
task_to_y = {}
y_counter = 0

for group in groups:
    y_positions[group] = y_counter
    y_counter += 1
    for task in df[df[GROUP] == group][TASK].tolist():
        task_to_y[task] = y_counter
        y_counter += 1

# Canvas: 3200 × 1800 px (landscape 16:9) — bbox_inches must stay default (None)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Build lineplot data: two endpoints per task (sns.lineplot + units draws one bar per task)
bars = pd.concat(
    [
        pd.DataFrame({"x": start_num, "y": df[TASK].map(task_to_y), TASK: df[TASK], GROUP: df[GROUP]}),
        pd.DataFrame({"x": end_num, "y": df[TASK].map(task_to_y), TASK: df[TASK], GROUP: df[GROUP]}),
    ]
).reset_index(drop=True)

# Task bars via sns.lineplot with units — idiomatic seaborn approach for Gantt charts
sns.lineplot(
    data=bars,
    x="x",
    y="y",
    hue=GROUP,
    units=TASK,
    estimator=None,
    palette=phase_colors,
    linewidth=7,
    alpha=0.85,
    solid_capstyle="butt",
    ax=ax,
    legend=False,
)

# Phase aggregate bars: semi-transparent span across all tasks in each group
for group in groups:
    in_group = df[GROUP] == group
    ax.plot(
        [start_num[in_group].min(), end_num[in_group].max()],
        [y_positions[group], y_positions[group]],
        color=phase_colors[group],
        linewidth=7,
        alpha=0.35,
        solid_capstyle="butt",
    )

# Phase completion milestones via sns.scatterplot — diamond markers sized for 3200×1800
milestone_df = pd.DataFrame([{"x": end_num[df[GROUP] == g].max(), "y": y_positions[g], GROUP: g} for g in groups])

sns.scatterplot(
    data=milestone_df,
    x="x",
    y="y",
    hue=GROUP,
    palette=phase_colors,
    marker="D",
    s=280,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    zorder=6,
    ax=ax,
    legend=False,
)

# Dependency arrows: predecessor end → successor start, routed through the gaps between rows.
# Each link leaves the predecessor's right edge, runs along the half-row gap next to it, drops
# in a column that no bar of the rows in between occupies, and enters the successor from the left.
task_end = dict(zip(df[TASK], end_num, strict=True))
# Each depends_on cell is text naming the predecessors; an empty or missing cell has none
predecessors = [
    [] if pd.isna(cell) else [name.strip() for name in str(cell).split(DEPENDENCY_SEP) if name.strip()]
    for cell in df[DEPENDS_ON]
]
row_span = {task_to_y[t]: (s, e) for t, s, e in zip(df[TASK], start_num, end_num, strict=True)}
for group in groups:
    in_group = df[GROUP] == group
    row_span[y_positions[group]] = (start_num[in_group].min(), end_num[in_group].max())

drop_columns = []  # vertical drop columns already used, so every link keeps its own
for i in range(len(df)):
    succ_y = task_to_y[df[TASK].iloc[i]]
    succ_x = start_num.iloc[i]
    for dep in predecessors[i]:
        if dep not in task_end:  # a dependency that names no row of the table draws no arrow
            continue
        pred_x, pred_y = task_end[dep], task_to_y[dep]
        step = 1 if succ_y > pred_y else -1
        gap_y = pred_y + step * 0.5
        leave_x = pred_x + LINK_OFFSET_DAYS
        between = [row_span[y] for y in range(pred_y + step, succ_y, step) if y in row_span]
        # The drop column sits left of the successor's start; when the two bars nearly touch it
        # lies left of leave_x and the link runs back along the gap before dropping.
        # A column clear of the bars in between wins; where every nearby column crosses one (a group
        # header spanning the whole phase), the link keeps a column of its own next to the successor.
        candidates = np.arange(succ_x - LINK_OFFSET_DAYS, min(leave_x, succ_x - LINK_OFFSET_DAYS) - 5, -0.5)
        own_columns = [c for c in candidates if all(abs(c - used) >= 1.5 for used in drop_columns)]
        clear_columns = [c for c in own_columns if all(not (lo - 0.5 <= c <= hi + 0.5) for lo, hi in between)]
        drop_x = (clear_columns or own_columns or [succ_x - LINK_OFFSET_DAYS])[0]
        drop_columns.append(drop_x)
        route = [
            (pred_x, pred_y),
            (leave_x, pred_y),
            (leave_x, gap_y),
            (drop_x, gap_y),
            (drop_x, succ_y),
            (succ_x, succ_y),
        ]
        ax.add_patch(
            FancyArrowPatch(
                path=Path(route),
                arrowstyle="-|>",
                mutation_scale=11,
                color=INK_SOFT,
                linewidth=1.0,
                alpha=0.9,
                zorder=5,
            )
        )

# Y-axis: hierarchical labels with bold group headers
all_labels = []
all_y = []
for group in groups:
    all_labels.append(f"▪ {group}")
    all_y.append(y_positions[group])
    for task in df[df[GROUP] == group][TASK].tolist():
        all_labels.append(f"   {task}")
        all_y.append(task_to_y[task])

ax.set_yticks(all_y)
ax.set_yticklabels(all_labels, fontsize=8)
ax.invert_yaxis()

for label in ax.get_yticklabels():
    if label.get_text().startswith("▪"):
        label.set_fontweight("bold")
        label.set_fontsize(9)

# X-axis: biweekly date ticks
max_day = int(end_num.max()) + AXIS_TAIL_DAYS
date_ticks = np.arange(0, max_day, TICK_EVERY_DAYS)
date_labels = [(ref_date + pd.Timedelta(days=int(d))).strftime("%b %d") for d in date_ticks]
ax.set_xticks(date_ticks)
ax.set_xticklabels(date_labels, fontsize=8, rotation=45, ha="right")
ax.set_xlim(-AXIS_PAD_DAYS, max_day)

# Title, subtitle, and axis labels
first_quarter = (df[START].min().month - 1) // 3 + 1
last_quarter = (df[END].max().month - 1) // 3 + 1
span_label = f"Q{first_quarter}–Q{last_quarter} {ref_date.year}"
ax.set_title("gantt-dependencies · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=22)
ax.annotate(
    f"Software Release Plan  ·  {span_label}",
    xy=(0.5, 1.02),
    xycoords="axes fraction",
    ha="center",
    va="bottom",
    fontsize=9,
    color=INK_SOFT,
    style="italic",
)
ax.set_xlabel(f"Project Timeline ({ref_date.year})", fontsize=10, color=INK)
ax.set_ylabel("Tasks by Phase", fontsize=10, color=INK)

# Subtle vertical-only grid
ax.grid(True, axis="x", alpha=0.15, linewidth=0.8, color=INK)
ax.grid(False, axis="y")
ax.set_axisbelow(True)

# Legend: phase color patches, the phase-end diamond, then the dependency arrow
legend_patches = [mpatches.Patch(color=phase_colors[g], alpha=0.85, label=g) for g in groups]
phase_end = plt.Line2D(
    [], [], linestyle="none", marker="D", markersize=6, color=INK_SOFT, markeredgecolor=PAGE_BG, label="Phase end"
)
arrow_legend = plt.Line2D([0], [0], color=INK_SOFT, linewidth=1.5, marker=">", markersize=7, label="Dependency")
ax.legend(
    handles=legend_patches + [phase_end, arrow_legend],
    loc="upper right",
    fontsize=8,
    framealpha=0.9,
    title="Phases & Flow",
    title_fontsize=8,
    handlelength=1.5,
    labelspacing=0.35,
)

# Remove left spine for cleaner look; keep bottom for time axis reference
sns.despine(left=True, bottom=False, ax=ax)

# Manual padding — avoids bbox_inches="tight" canvas drift; bottom raised for x-label clearance
fig.subplots_adjust(left=0.25, right=0.97, top=0.89, bottom=0.17)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
