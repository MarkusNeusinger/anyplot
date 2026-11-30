"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint palette — theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette — all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CP_RED = "#AE3030"  # critical-path emphasis (Imprint position 5)

# Columns: set these to your table's column names
TASK = "task"  # role: task
START = "start"  # role: start
END = "end"  # role: end
GROUP = "group"  # role: group
DEPENDS_ON = "depends_on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
# Software development project: (task, start, end, group, finish-to-start predecessors)
rows = [
    ("Requirements Gathering", "2024-03-01", "2024-03-08", "Requirements", []),
    ("Requirements Analysis", "2024-03-08", "2024-03-12", "Requirements", ["Requirements Gathering"]),
    ("Requirements Sign-off", "2024-03-12", "2024-03-14", "Requirements", ["Requirements Analysis"]),
    ("System Architecture", "2024-03-14", "2024-03-20", "Design", ["Requirements Sign-off"]),
    ("Database Design", "2024-03-20", "2024-03-26", "Design", ["System Architecture"]),
    ("UI/UX Design", "2024-03-20", "2024-03-28", "Design", ["System Architecture"]),
    ("Design Review", "2024-03-28", "2024-03-30", "Design", ["Database Design", "UI/UX Design"]),
    ("Backend API Development", "2024-03-30", "2024-04-15", "Development", ["Design Review"]),
    ("Frontend Development", "2024-03-30", "2024-04-16", "Development", ["Design Review"]),
    ("Database Implementation", "2024-03-30", "2024-04-08", "Development", ["Design Review"]),
    (
        "Integration",
        "2024-04-16",
        "2024-04-22",
        "Development",
        ["Backend API Development", "Frontend Development", "Database Implementation"],
    ),
    ("Unit Testing", "2024-04-08", "2024-04-20", "Testing", ["Database Implementation"]),
    ("Integration Testing", "2024-04-22", "2024-04-30", "Testing", ["Integration"]),
    ("User Acceptance Testing", "2024-04-30", "2024-05-07", "Testing", ["Integration Testing"]),
    ("Bug Fixes", "2024-05-01", "2024-05-10", "Testing", ["Unit Testing"]),
    ("Deployment Preparation", "2024-05-07", "2024-05-10", "Deployment", ["User Acceptance Testing"]),
    ("Production Deployment", "2024-05-10", "2024-05-12", "Deployment", ["Deployment Preparation", "Bug Fixes"]),
    ("Post-Deployment Review", "2024-05-12", "2024-05-14", "Deployment", ["Production Deployment"]),
]
df = pd.DataFrame(rows, columns=[TASK, START, END, GROUP, DEPENDS_ON])
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])
df[DEPENDS_ON] = df[DEPENDS_ON].map(tuple)

# Plot
groups = list(df[GROUP].unique())
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
groups_agg = df.groupby(GROUP, sort=False).agg({START: "min", END: "max"})

# Critical path: backward traversal from the task that finishes last
task_deps = dict(zip(df[TASK], df[DEPENDS_ON], strict=True))
task_ends = dict(zip(df[TASK], df[END], strict=True))
all_predecessors = {dep for deps in task_deps.values() for dep in deps}
terminal_tasks = [t for t in task_deps if t not in all_predecessors]

critical_path = set()
critical_edges = set()
current = max(terminal_tasks, key=lambda t: task_ends[t])
while current:
    critical_path.add(current)
    deps = task_deps[current]
    if not deps:
        break
    binding = max(deps, key=lambda d: task_ends[d])
    critical_edges.add((binding, current))
    current = binding

# Row order: group header, then its indented tasks by start date
task_y_labels = {}
y_categories = []
for group in groups:
    y_categories.append(f"▼ {group}")
    for name in df[df[GROUP] == group].sort_values(START)[TASK]:
        task_y_labels[name] = f"   {name}"
        y_categories.append(task_y_labels[name])

fig = go.Figure()

for group in groups:
    color = group_colors[group]
    g = groups_agg.loc[group]
    dur_ms = (g[END] - g[START]).total_seconds() * 1000

    # Group summary bar (wider, shown in the legend)
    fig.add_trace(
        go.Bar(
            y=[f"▼ {group}"],
            x=[dur_ms],
            base=[g[START].isoformat()],
            orientation="h",
            name=group,
            legendgroup=group,
            marker={"color": color, "line": {"width": 0}},
            width=0.7,
            hovertemplate=(
                f"<b>{group} Phase</b><br>"
                f"Start: {g[START].strftime('%b %d, %Y')}<br>"
                f"End: {g[END].strftime('%b %d, %Y')}<extra></extra>"
            ),
        )
    )

    # Individual task bars (narrower, hidden from the legend)
    for _, task in df[df[GROUP] == group].sort_values(START).iterrows():
        is_cp = task[TASK] in critical_path
        dur_ms_task = (task[END] - task[START]).total_seconds() * 1000
        dur_days = (task[END] - task[START]).days

        fig.add_trace(
            go.Bar(
                y=[task_y_labels[task[TASK]]],
                x=[dur_ms_task],
                base=[task[START].isoformat()],
                orientation="h",
                showlegend=False,
                legendgroup=group,
                marker={
                    "color": color,
                    "opacity": 0.95 if is_cp else 0.6,
                    "line": {"width": 1.5 if is_cp else 0, "color": "rgba(0,0,0,0.25)" if is_cp else "rgba(0,0,0,0)"},
                },
                width=0.45,
                hovertemplate=(
                    f"<b>{task[TASK]}</b>" + (" ⚡ Critical Path" if is_cp else "") + f"<br>Phase: {group}<br>"
                    f"Start: {task[START].strftime('%b %d, %Y')}<br>"
                    f"End: {task[END].strftime('%b %d, %Y')}<br>"
                    f"Duration: {dur_days} days<extra></extra>"
                ),
            )
        )

# Dependency arrows, predecessor end -> successor start (critical edges in red)
for _, task in df.iterrows():
    for dep in task[DEPENDS_ON]:
        pred_end = task_ends[dep]
        is_cp_edge = (dep, task[TASK]) in critical_edges

        fig.add_annotation(
            x=task[START].isoformat(),
            y=task_y_labels[task[TASK]],
            ax=pred_end.isoformat(),
            ay=task_y_labels[dep],
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.3,
            arrowwidth=2.5 if is_cp_edge else 1.3,
            arrowcolor=CP_RED if is_cp_edge else INK_SOFT,
            opacity=0.9 if is_cp_edge else 0.35,
        )

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    title=dict(
        text="gantt-dependencies · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text=f"Timeline ({df[START].dt.year.min()})", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        type="date",
        tickformat="%b %d",
        gridcolor=GRID,
        showgrid=True,
        dtick=7 * 24 * 60 * 60 * 1000,
        tickangle=0,
        linecolor=INK_SOFT,
        zerolinecolor=INK_SOFT,
        mirror=False,
    ),
    yaxis=dict(
        tickfont=dict(size=10, color=INK_SOFT),
        categoryorder="array",
        categoryarray=y_categories[::-1],
        showgrid=False,
        linecolor=INK_SOFT,
        mirror=False,
    ),
    barmode="overlay",
    legend=dict(
        title=dict(text="Project Phases", font=dict(size=10, color=INK)),
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        borderwidth=0,
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="center",
        x=0.5,
        itemwidth=30,
    ),
    margin=dict(l=160, r=40, t=80, b=90),
)

# Dependency legend (bottom-right annotations)
fig.add_annotation(
    x=0.99,
    y=-0.13,
    xref="paper",
    yref="paper",
    text="━━▶ Critical Path",
    showarrow=False,
    font=dict(size=9, color=CP_RED),
    xanchor="right",
)
fig.add_annotation(
    x=0.99,
    y=-0.19,
    xref="paper",
    yref="paper",
    text="──▶ Dependency (finish-to-start)",
    showarrow=False,
    font=dict(size=9, color=INK_SOFT),
    xanchor="right",
)

# Save — landscape 3200×1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
