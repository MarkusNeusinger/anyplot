""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
from functools import cache

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch
from matplotlib.path import Path


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: positions 1-4 for phases, position 5 (semantic red) for the critical path
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRITICAL_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
TASK = "Project Tasks"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
# A task that other rows name in GROUP is a phase header; DEPENDS_ON holds its predecessor task names, separated by ";".
df = pd.DataFrame(
    {
        TASK: [
            "Requirements Phase",
            "Gather Requirements",
            "Document Specs",
            "Review Requirements",
            "Design Phase",
            "System Architecture",
            "Database Design",
            "UI/UX Design",
            "Design Review",
            "Development Phase",
            "Backend Development",
            "Frontend Development",
            "API Integration",
            "Code Review",
            "Testing Phase",
            "Unit Testing",
            "Integration Testing",
            "User Acceptance Testing",
        ],
        START: pd.to_datetime(
            [
                "2024-01-01",
                "2024-01-01",
                "2024-01-08",
                "2024-01-15",
                "2024-01-22",
                "2024-01-22",
                "2024-02-05",
                "2024-02-05",
                "2024-02-19",
                "2024-02-26",
                "2024-02-26",
                "2024-03-11",
                "2024-03-25",
                "2024-04-08",
                "2024-04-15",
                "2024-04-15",
                "2024-04-22",
                "2024-04-29",
            ]
        ),
        END: pd.to_datetime(
            [
                "2024-01-19",
                "2024-01-07",
                "2024-01-14",
                "2024-01-19",
                "2024-02-23",
                "2024-02-02",
                "2024-02-16",
                "2024-02-09",
                "2024-02-23",
                "2024-04-12",
                "2024-03-08",
                "2024-03-22",
                "2024-04-05",
                "2024-04-12",
                "2024-05-10",
                "2024-04-21",
                "2024-04-28",
                "2024-05-10",
            ]
        ),
        GROUP: [None]
        + ["Requirements Phase"] * 3
        + [None]
        + ["Design Phase"] * 4
        + [None]
        + ["Development Phase"] * 4
        + [None]
        + ["Testing Phase"] * 3,
        DEPENDS_ON: [
            "",
            "",
            "Gather Requirements",
            "Document Specs",
            "Requirements Phase",
            "",
            "System Architecture",
            "System Architecture",
            "Database Design; UI/UX Design",
            "Design Phase",
            "",
            "Backend Development",
            "Backend Development; Frontend Development",
            "API Integration",
            "Development Phase",
            "",
            "Unit Testing",
            "Integration Testing",
        ],
    }
)

# Plot: reads only df and the constants above
tasks = df[TASK].tolist()
n_tasks = len(tasks)
task_y = {t: n_tasks - 1 - i for i, t in enumerate(tasks)}  # first row at the top
task_end = dict(zip(df[TASK], df[END], strict=True))
df_start = dict(zip(df[TASK], df[START], strict=True))
task_deps = {
    t: [p.strip() for p in d.split(";") if p.strip()] if isinstance(d, str) else []
    for t, d in zip(df[TASK], df[DEPENDS_ON], strict=True)
}

# A task other rows name as their group is a phase header; phases take palette positions in order
phases = [g for g in dict.fromkeys(df[GROUP].dropna()) if g in task_y]
phase_colors = {p: IMPRINT_PALETTE[i] for i, p in enumerate(phases)}

# Predecessors per task, plus implicit edges: phase header -> its first children; last child -> dependent phase header
task_preds = {t: {d for d in task_deps[t] if d in task_y} for t in tasks}
for phase in phases:
    children = df.loc[df[GROUP].eq(phase).fillna(False).astype(bool), TASK].tolist()
    for child in children:
        if not task_deps[child]:
            task_preds[child].add(phase)
    if children:
        last_child = max(children, key=lambda c: task_end[c])
        for t in phases:
            if phase in task_deps[t]:
                task_preds[t].add(last_child)

# Critical path method on task durations: a task is critical when its float (latest minus earliest finish) is zero
duration = {t: 0 if t in phases else (e - s).days + 1 for t, s, e in zip(df[TASK], df[START], df[END], strict=True)}
task_succs = {t: [s for s in tasks if t in task_preds[s]] for t in tasks}


@cache
def finish_early(t):
    return duration[t] + max((finish_early(p) for p in task_preds[t]), default=0)


@cache
def finish_late(t):
    return min((finish_late(s) - duration[s] for s in task_succs[t]), default=max(map(finish_early, tasks)))


earliest_finish = {t: finish_early(t) for t in tasks}
latest_finish = {t: finish_late(t) for t in tasks}
critical_set = {t for t in tasks if latest_finish[t] == earliest_finish[t]}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_axisbelow(True)

bar_height = 0.62
group_bar_height = 0.45

# Alternating row bands improve scanability across the wide timeline
for i in range(n_tasks):
    if i % 2 == 0:
        ax.axhspan(i - 0.5, i + 0.5, alpha=0.04, color=INK, zorder=0)

for task, start, end, group in zip(df[TASK], df[START], df[END], df[GROUP], strict=True):
    is_phase = task in phase_colors
    on_critical = task in critical_set
    edge_clr = CRITICAL_COLOR if on_critical else INK_SOFT
    if is_phase:
        color, height, alpha = phase_colors[task], group_bar_height, 0.95
        edge_w = 1.2 if on_critical else 0.8
    else:
        color, height, alpha = phase_colors.get(group, IMPRINT_PALETTE[0]), bar_height, 0.85 if on_critical else 0.70
        edge_w = 1.8 if on_critical else 0.5
    ax.barh(
        task_y[task],
        (end - start).days,
        left=start,
        height=height,
        color=color,
        alpha=alpha,
        edgecolor=edge_clr,
        linewidth=edge_w,
        zorder=3,
    )

# Dependency arrows: endpoints offset into the inter-bar gaps; alternating curvature separates converging arrows
x_lo, x_hi = df[START].min() - pd.Timedelta(days=3), df[END].max() + pd.Timedelta(days=3)
route_pad = (x_hi - x_lo) * 0.011  # clearance of a routed arrow from bar ends: about 1 % of the time axis
for task, start in zip(df[TASK], df[START], strict=True):
    y_pos = task_y[task]
    for dep_i, dep in enumerate(task_deps[task]):
        if dep not in task_y:
            continue
        dep_y = task_y[dep]
        dy = abs(y_pos - dep_y)
        rad = 0.15 if dy <= 2 else (0.10 if dy <= 5 else 0.07)
        # Critical link: both ends have zero float and the predecessor is the one that drives the successor's start
        driving = earliest_finish[dep] >= max(earliest_finish[q] for q in task_deps[task] if q in task_y)
        is_crit = dep in critical_set and task in critical_set and driving
        y_dir = 1 if dep_y > y_pos else -1
        v_off = 0.20
        rad_sign = 1 if dep_i % 2 == 0 else -1
        x0, x1 = task_end[dep], start
        # A bar of a skipped row in the time span of the link, or ending within the clearance before the
        # predecessor's end (the arc leaves that date running down beside it): run the arrow through the row gap
        blocked = any(
            min(y_pos, dep_y) < task_y[t] < max(y_pos, dep_y) and df_start[t] < x1 and task_end[t] > x0 - route_pad
            for t in tasks
        )
        arrow_kw = {
            "arrowstyle": "-|>",
            "color": CRITICAL_COLOR if is_crit else INK_SOFT,
            "linewidth": 1.8 if is_crit else 1.2,
            "alpha": 0.85 if is_crit else 0.7,
            "mutation_scale": 7,
            "zorder": 5 if is_crit else 4,
        }
        if blocked:
            gap_y = dep_y - y_dir * 0.5
            turn = max(x1 - route_pad, x0 + route_pad)  # never back over the predecessor's end
            route = [(x0, dep_y - y_dir * v_off), (x0 + route_pad, gap_y), (turn, gap_y)]
            if turn >= x1:  # a short lag: drop in the column past both ends, then step back to the start
                route.append((turn, y_pos + y_dir * 0.5))
            route.append((x1, y_pos + y_dir * v_off))
            verts = [(mdates.date2num(x), y) for x, y in route]
            codes = [Path.MOVETO] + [Path.LINETO] * (len(verts) - 1)
            ax.add_patch(FancyArrowPatch(path=Path(verts, codes), **arrow_kw))
        else:
            ax.add_patch(
                FancyArrowPatch(
                    (x0, dep_y - y_dir * v_off),
                    (x1, y_pos + y_dir * v_off),
                    connectionstyle=f"arc3,rad={rad_sign * rad}",
                    **arrow_kw,
                )
            )

# Y-axis labels: phase headers bold in INK, child tasks indented in INK_SOFT
ax.set_yticks([task_y[t] for t in tasks])
ax.set_yticklabels([t if t in phase_colors else f"    {t}" for t in tasks], fontsize=8, color=INK_SOFT)
for t, tick_lbl in zip(tasks, ax.get_yticklabels(), strict=True):
    if t in phase_colors:
        tick_lbl.set_fontweight("bold")
        tick_lbl.set_color(INK)

# X-axis date formatting
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, labelrotation=45)
ax.tick_params(axis="y", length=0)
plt.setp(ax.get_xticklabels(), ha="right")

# Labels and title
title = "gantt-dependencies · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK, pad=8)
ax.set_xlabel(f"Timeline ({df[START].min().year})", fontsize=10, color=INK)
ax.set_ylabel(TASK, fontsize=10, color=INK)

# Grid on the x-axis only; the row bands carry horizontal scanability
ax.grid(True, axis="x", alpha=0.15, linewidth=0.6, color=INK)

for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

# Milestone marker at project completion, on the row of the last-finishing task
last_task = df.loc[df[END].idxmax(), TASK]
ax.plot(
    df[END].max(),
    task_y[last_task],
    marker="D",
    markersize=7,
    color=CRITICAL_COLOR,
    markeredgecolor=INK,
    markeredgewidth=0.8,
    zorder=6,
)

# Legend
legend_handles = [
    Patch(facecolor=clr, alpha=0.85, edgecolor=INK_SOFT, linewidth=0.5, label=phase)
    for phase, clr in phase_colors.items()
]
legend_handles += [
    Line2D(
        [0],
        [0],
        color=CRITICAL_COLOR,
        linewidth=1.8,
        alpha=0.85,
        marker=">",
        markersize=5,
        markeredgecolor=CRITICAL_COLOR,
        label="Critical Path",
    ),
    Line2D(
        [0],
        [0],
        color=INK_SOFT,
        linewidth=1.2,
        alpha=0.7,
        marker=">",
        markersize=5,
        markeredgecolor=INK_SOFT,
        label="Dependency",
    ),
    Line2D(
        [0],
        [0],
        color=CRITICAL_COLOR,
        marker="D",
        markersize=6,
        markeredgecolor=INK,
        linestyle="None",
        label="Milestone",
    ),
]
leg = ax.legend(
    handles=legend_handles, loc="lower left", fontsize=8, framealpha=0.95, edgecolor=INK_SOFT, fancybox=False
)
leg.get_frame().set_facecolor(ELEVATED_BG)
plt.setp(leg.get_texts(), color=INK_SOFT)

ax.set_ylim(-0.5, n_tasks - 0.5)
ax.set_xlim(x_lo, x_hi)
fig.subplots_adjust(left=0.25, right=0.98, top=0.93, bottom=0.15)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
