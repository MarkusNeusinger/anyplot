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

# Imprint categorical palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
PHASE = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv")
# Software project; predecessors are separated by ";" (finish-to-start).
df = pd.DataFrame(
    [
        ("Requirements Gathering", "2024-03-01", "2024-03-08", "Requirements", ""),
        ("Requirements Analysis", "2024-03-08", "2024-03-12", "Requirements", "Requirements Gathering"),
        ("Requirements Sign-off", "2024-03-12", "2024-03-14", "Requirements", "Requirements Analysis"),
        ("System Architecture", "2024-03-14", "2024-03-20", "Design", "Requirements Sign-off"),
        ("Database Design", "2024-03-20", "2024-03-26", "Design", "System Architecture"),
        ("UI/UX Design", "2024-03-20", "2024-03-28", "Design", "System Architecture"),
        ("Design Review", "2024-03-28", "2024-03-30", "Design", "Database Design;UI/UX Design"),
        ("Backend API Development", "2024-03-30", "2024-04-15", "Development", "Design Review"),
        ("Frontend Development", "2024-03-30", "2024-04-16", "Development", "Design Review"),
        ("Database Implementation", "2024-03-30", "2024-04-08", "Development", "Design Review"),
        (
            "Integration",
            "2024-04-16",
            "2024-04-22",
            "Development",
            "Backend API Development;Frontend Development;Database Implementation",
        ),
        ("Unit Testing", "2024-04-08", "2024-04-20", "Testing", "Database Implementation"),
        ("Integration Testing", "2024-04-22", "2024-04-30", "Testing", "Integration"),
        ("User Acceptance Testing", "2024-04-30", "2024-05-07", "Testing", "Integration Testing"),
        ("Bug Fixes", "2024-05-01", "2024-05-10", "Testing", "Unit Testing"),
        ("Deployment Preparation", "2024-05-07", "2024-05-10", "Deployment", "User Acceptance Testing"),
        ("Production Deployment", "2024-05-10", "2024-05-12", "Deployment", "Deployment Preparation;Bug Fixes"),
        ("Post-Deployment Review", "2024-05-12", "2024-05-14", "Deployment", "Production Deployment"),
    ],
    columns=[TASK, START, END, PHASE, DEPENDS_ON],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot
phases = list(df[PHASE].unique())
phase_colors = dict(zip(phases, IMPRINT_PALETTE, strict=False))
phase_span = df.groupby(PHASE, sort=False).agg(first=(START, "min"), last=(END, "max"))
end_of = df.drop_duplicates(TASK, keep="last").set_index(TASK)[END]
preds = {
    row[TASK]: [p.strip() for p in str(row[DEPENDS_ON]).split(";") if p.strip() in end_of.index]
    for _, row in df.iterrows()
    if pd.notna(row[DEPENDS_ON])
}
preds.update({t: [] for t in df[TASK] if t not in preds})

# Critical path: walk back from the latest-finishing terminal task along the latest-ending predecessor
has_successor = {p for ps in preds.values() for p in ps}
current = max((t for t in preds if t not in has_successor), key=lambda t: end_of[t])
critical_tasks = set()
critical_edges = set()
while current and current not in critical_tasks:
    critical_tasks.add(current)
    if not preds[current]:
        break
    binding = max(preds[current], key=lambda p: end_of[p])
    critical_edges.add((binding, current))
    current = binding

# One numeric row per header and task, phase by phase from the top
row_of = {}
tick_text = []
for phase in phases:
    row_of[f"▼ {phase}"] = len(tick_text)
    tick_text.append(f"▼ {phase}")
    for task in df[df[PHASE] == phase].sort_values(START)[TASK]:
        row_of[task] = len(tick_text)
        tick_text.append(task)

fig = go.Figure()

# Bars: a wide opaque header per phase (legend entry), narrower task bars tied to it by legendgroup
for phase in phases:
    color = phase_colors[phase]
    first, last = phase_span.loc[phase, "first"], phase_span.loc[phase, "last"]
    fig.add_trace(
        go.Bar(
            y=[row_of[f"▼ {phase}"]],
            x=[(last - first).total_seconds() * 1000],
            base=[first.isoformat()],
            orientation="h",
            name=phase,
            legendgroup=phase,
            marker={"color": color, "line": {"width": 0}},
            width=0.7,
            hovertemplate=(f"<b>{phase} phase</b><br>Start: {first:%b %d, %Y}<br>End: {last:%b %d, %Y}<extra></extra>"),
        )
    )
    for _, task in df[df[PHASE] == phase].sort_values(START).iterrows():
        is_cp = task[TASK] in critical_tasks
        fig.add_trace(
            go.Bar(
                y=[row_of[task[TASK]]],
                x=[(task[END] - task[START]).total_seconds() * 1000],
                base=[task[START].isoformat()],
                orientation="h",
                showlegend=False,
                legendgroup=phase,
                marker={
                    "color": color,
                    "opacity": 0.95 if is_cp else 0.6,
                    "line": {"width": 1.5 if is_cp else 0, "color": INK_SOFT},
                },
                width=0.45,
                hovertemplate=(
                    f"<b>{task[TASK]}</b>{' · critical path' if is_cp else ''}<br>Phase: {phase}<br>"
                    f"Start: {task[START]:%b %d, %Y}<br>End: {task[END]:%b %d, %Y}<br>"
                    f"Duration: {(task[END] - task[START]).days} days<extra></extra>"
                ),
            )
        )

# Dependency links: elbow connectors, out of the predecessor's end, down a vertical run just
# after it, and into the successor's start; a small arrowhead marks the last point only
JOG = pd.Timedelta(hours=14)
legend_shown = {"critical": False, "normal": False}
for _, task in df.iterrows():
    for pred in preds[task[TASK]]:
        is_cp = (pred, task[TASK]) in critical_edges
        x_end, x_start = end_of[pred], task[START]
        x_turn = min(x_end + JOG, x_start) if x_start > x_end else x_end
        xs = [x_end, x_turn, x_turn, x_start]
        ys = [row_of[pred], row_of[pred], row_of[task[TASK]], row_of[task[TASK]]]
        kind = "critical" if is_cp else "normal"
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines+markers",
                line={"color": INK if is_cp else INK_SOFT, "width": 2.4 if is_cp else 1.1},
                marker={
                    "symbol": "arrow",
                    "angleref": "previous",
                    "size": [0, 0, 0, 11 if is_cp else 8],
                    "color": INK if is_cp else INK_SOFT,
                },
                opacity=1.0 if is_cp else 0.5,
                name="Critical path" if is_cp else "Dependency (FS)",
                legendgroup=f"link-{kind}",
                showlegend=not legend_shown[kind],
                hoverinfo="skip",
            )
        )
        legend_shown[kind] = True

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "gantt-dependencies · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": "Timeline (2024)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "date",
        "tickformat": "%b %d",
        "gridcolor": GRID,
        "showgrid": True,
        "dtick": 7 * 24 * 60 * 60 * 1000,
        "tickangle": 0,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickmode": "array",
        "tickvals": list(range(len(tick_text))),
        "ticktext": tick_text,
        "range": [len(tick_text) - 0.5, -0.5],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    barmode="overlay",
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.01,
        "xanchor": "center",
        "x": 0.5,
    },
    margin={"l": 160, "r": 40, "t": 125, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
