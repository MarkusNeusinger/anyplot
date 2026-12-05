"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per phase in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Project phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv")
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
    columns=[TASK, START, END, GROUP, DEPENDS_ON],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
groups = list(df[GROUP].drop_duplicates())
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
start_of = dict(zip(df[TASK], df[START], strict=True))
end_of = dict(zip(df[TASK], df[END], strict=True))
# Dependencies hold task names joined by ";" (finish-to-start); names without a dated row are skipped
deps_of = {
    t: [d.strip() for d in str(s).split(";") if d.strip() in end_of and pd.notna(end_of[d.strip()])]
    for t, s in zip(df[TASK], df[DEPENDS_ON], strict=True)
}

# Critical path: walk back from the last-finishing task along the latest-ending predecessor
all_predecessors = {d for deps in deps_of.values() for d in deps}
current = max((t for t in deps_of if t not in all_predecessors), key=end_of.get)
critical_path = {current}
critical_edges = set()
while deps_of[current]:
    binding = max(deps_of[current], key=end_of.get)
    critical_edges.add((binding, current))
    critical_path.add(binding)
    current = binding

# One row per group header (aggregate span), then its tasks ordered by start
rows = []
for g in groups:
    members = df[df[GROUP] == g].sort_values(START)
    rows.append({"label": f"▼ {g}", "group": g, "task": None, "start": members[START].min(), "end": members[END].max()})
    for _, r in members.iterrows():
        rows.append({"label": f"   {r[TASK]}", "group": g, "task": r[TASK], "start": r[START], "end": r[END]})
row_of = {r["task"]: i for i, r in enumerate(rows) if r["task"]}

fig = go.Figure()
for i, r in enumerate(rows):
    is_header = r["task"] is None
    is_cp = r["task"] in critical_path
    days = (r["end"] - r["start"]).days
    name = f"{r['group']} phase" if is_header else r["task"]
    fig.add_trace(
        go.Bar(
            y=[i],
            x=[(r["end"] - r["start"]).total_seconds() * 1000],
            base=[r["start"]],
            orientation="h",
            name=r["group"],
            legendgroup=r["group"],
            showlegend=is_header,
            width=0.7 if is_header else 0.45,
            marker={
                "color": group_colors[r["group"]],
                "opacity": 1 if is_header or is_cp else 0.6,
                "line": {"width": 1.5 if is_cp else 0, "color": INK if is_cp else group_colors[r["group"]]},
            },
            hovertemplate=(
                f"<b>{name}</b>" + (" ⚡ Critical path" if is_cp else "") + f"<br>Start: {r['start']:%b %d, %Y}"
                f"<br>End: {r['end']:%b %d, %Y}<br>Duration: {days} days<extra></extra>"
            ),
        )
    )

# Dependency connectors: out of the predecessor's end, along the row gap, into the successor's start
span = max(r["end"] for r in rows) - min(r["start"] for r in rows)
stub = span * 0.015
half_bar = 0.225
lines = {True: ([], []), False: ([], [])}
for task, deps in deps_of.items():
    for dep in deps:
        yp, ys = row_of[dep], row_of[task]
        xe, xs = end_of[dep], start_of[task]
        if xs - xe >= 2 * stub:
            xa, xb = xe + stub, xs - stub
            between = [(r["start"], r["end"]) for r in rows[yp + 1 : ys]]
            hits_a = sum(a <= xa <= b for a, b in between)
            hits_b = sum(a <= xb <= b for a, b in between)
            gap_y = ys - 0.5 if hits_a <= hits_b else yp + 0.5
            pts = [(xe, yp), (xa, yp), (xa, gap_y), (xb, gap_y), (xb, ys), (xs, ys)]
        else:
            pts = [(xe, yp), (xs, yp), (xs, ys - half_bar)]
        is_cp_edge = (dep, task) in critical_edges
        for x, y in pts:
            lines[is_cp_edge][0].append(x)
            lines[is_cp_edge][1].append(y)
        lines[is_cp_edge][0].append(None)
        lines[is_cp_edge][1].append(None)
        fig.add_annotation(
            x=pts[-1][0],
            y=pts[-1][1],
            ax=pts[-2][0],
            ay=pts[-2][1],
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=2,
            arrowsize=0.6 if is_cp_edge else 0.9,
            arrowwidth=2.6 if is_cp_edge else 1.4,
            arrowcolor=INK if is_cp_edge else INK_SOFT,
            opacity=0.95 if is_cp_edge else 0.6,
        )

for is_cp_edge, label in ((False, "Dependency (finish-to-start)"), (True, "Critical-path dependency")):
    xs_line, ys_line = lines[is_cp_edge]
    fig.add_trace(
        go.Scatter(
            x=xs_line,
            y=ys_line,
            mode="lines",
            name=label,
            legend="legend2",
            hoverinfo="skip",
            line={"color": INK if is_cp_edge else INK_SOFT, "width": 3.0 if is_cp_edge else 1.4},
            opacity=0.95 if is_cp_edge else 0.6,
        )
    )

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
    },
    xaxis={
        "title": {"text": f"Timeline ({df[START].min().year})", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "date",
        "tickformat": "%b %d",
        "dtick": 7 * 24 * 60 * 60 * 1000,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "tickmode": "array",
        "tickvals": list(range(len(rows))),
        "ticktext": [r["label"] for r in rows],
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [len(rows) - 0.5, -0.5],
        "showgrid": False,
        "linecolor": INK_SOFT,
    },
    barmode="overlay",
    legend={
        "title": {"text": GROUP, "font": {"size": 10, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.02,
        "xanchor": "center",
        "x": 0.5,
    },
    legend2={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "top",
        "y": -0.2,
        "xanchor": "right",
        "x": 1,
    },
    margin={"l": 160, "r": 40, "t": 80, "b": 110},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
