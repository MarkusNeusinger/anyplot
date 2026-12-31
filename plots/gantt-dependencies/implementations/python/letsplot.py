"""anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome — Imprint palette tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: dependency types of the plot type, each with its label, Imprint color and line style
DEPENDENCY_STYLES = {
    "FS": ("Finish-to-Start", IMPRINT_PALETTE[4], "solid"),
    "SS": ("Start-to-Start", IMPRINT_PALETTE[5], "dashed"),
    "FF": ("Finish-to-Finish", IMPRINT_PALETTE[6], "dotted"),
}

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on
DEP_TYPES = "Dependency types"  # role: dependency_types

# Data: replace this block with your own table (links as ";"-separated lists), for example df = pd.read_csv("project.csv")
df = pd.DataFrame(
    [
        ("Gather Requirements", "2024-01-01", "2024-01-08", "Requirements", "", ""),
        ("Stakeholder Interviews", "2024-01-03", "2024-01-10", "Requirements", "Gather Requirements", "SS"),
        ("Document Specs", "2024-01-10", "2024-01-17", "Requirements", "Stakeholder Interviews", "FS"),
        ("Architecture Design", "2024-01-17", "2024-01-27", "Design", "Document Specs", "FS"),
        ("UI/UX Mockups", "2024-01-20", "2024-01-30", "Design", "Document Specs", "FS"),
        ("Database Schema", "2024-01-22", "2024-01-31", "Design", "Architecture Design", "SS"),
        ("Backend API", "2024-01-31", "2024-02-21", "Development", "Database Schema;Architecture Design", "FS;FS"),
        ("Frontend Components", "2024-01-30", "2024-02-18", "Development", "UI/UX Mockups", "FS"),
        ("Integration", "2024-02-18", "2024-02-28", "Development", "Backend API;Frontend Components", "FF;FS"),
        ("Unit Testing", "2024-02-10", "2024-02-24", "Testing", "Backend API", "SS"),
        ("Integration Testing", "2024-02-28", "2024-03-08", "Testing", "Integration", "FS"),
        ("User Acceptance", "2024-03-08", "2024-03-15", "Testing", "Integration Testing", "FS"),
    ],
    columns=[TASK, START, END, GROUP, DEPENDS_ON, DEP_TYPES],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
groups = list(df[GROUP].unique())
group_colors = dict(zip(groups, IMPRINT_PALETTE))

# One header row per group (aggregate span) above its tasks, listed top to bottom
rows = []
for group in groups:
    members = df[df[GROUP] == group].sort_values(START, kind="stable")
    rows.append({TASK: group, START: members[START].min(), END: members[END].max(), GROUP: group, "src": -1})
    rows.extend({TASK: m[TASK], START: m[START], END: m[END], GROUP: group, "src": i} for i, m in members.iterrows())
rows = pd.DataFrame(rows)
rows["header"] = rows["src"] < 0
n_rows = len(rows)
rows["y"] = n_rows - 1 - rows.index
rows["duration"] = (rows[END] - rows[START]).dt.days
x_min = rows[START].min()
x_max = rows[END].max()
rows["s"] = (rows[START] - x_min).dt.total_seconds() / 86400  # bar start, days from the first start
rows["e"] = (rows[END] - x_min).dt.total_seconds() / 86400  # bar end, days from the first start
headers = rows[rows["header"]]
tasks = rows[~rows["header"]]
span = float(rows["e"].max())

# Layout estimates on the 800x450 canvas (px), which size every gap and lane below
PANEL_W_PX, PANEL_H_PX = 700, 290
BAR_PX, LANE_PX, CLEAR_PX = 8, 4.8, 2.5
legend_y = -1.0
y_low = legend_y - 0.75
y_high = n_rows - 0.5
px_per_row = PANEL_H_PX / (y_high + 0.05 - y_low)
name_px = 4.6 * df[TASK].str.len().max() + 8  # width of the longest task name
pad_right = 5.0
pad_left = name_px * (span + pad_right) / (PANEL_W_PX - name_px) + 4.0
px_per_day = PANEL_W_PX / (span + pad_left + pad_right)
lane_x = LANE_PX / px_per_day  # least distance between parallel vertical lines, in days
stub = 7.0 / px_per_day  # run from a bar end to its first turn, long enough for the arrowhead
x_line_lo, x_line_hi = -stub, span + pad_right - 1.0
bar_half = BAR_PX / 2 / px_per_row
room = 0.5 - bar_half - CLEAR_PX / px_per_row  # free half-height of a row gap on each side of its center

# Dependency links as (row of predecessor, row of successor, type), attached to the bar ends their type names
first_row = tasks.drop_duplicates(TASK).set_index(TASK)
y_of_src = tasks.set_index("src")
links = []
for i, item in df[df[DEPENDS_ON].notna() & (df[DEPENDS_ON] != "")].iterrows():
    preds = str(item[DEPENDS_ON]).split(";")
    kinds = (str(item[DEP_TYPES]).split(";") if pd.notna(item[DEP_TYPES]) else []) + [
        next(iter(DEPENDENCY_STYLES))
    ] * len(preds)
    for pred, kind in zip(preds, kinds):
        if pred not in first_row.index or i not in y_of_src.index:
            continue  # a link to a task that is not drawn is not drawn
        p, t = first_row.loc[pred], y_of_src.loc[i]
        from_left, to_right = kind.startswith("S"), kind.endswith("F")
        links.append(
            {
                "id": len(links),
                "kind": kind,
                "text": f"{pred} → {item[TASK]}",
                "from": ("L" if from_left else "R", p["y"], p["s"] if from_left else p["e"], p["y"]),
                "to": ("R" if to_right else "L", t["y"], t["e"] if to_right else t["s"], t["y"]),
            }
        )

# Orthogonal routing: leave the bar end, turn into the row gap next to it, run along the gaps, enter the
# successor from the gap next to it. Long vertical legs use columns free of bars; every parallel line keeps its lane.
verticals = []  # placed vertical lines: x, y0, y1, ids of the links using them, share key


def place(x_pref, sign, y0, y1, link_id, key, lo=x_line_lo, hi=x_line_hi):
    """x of a vertical line near x_pref that keeps a lane's distance to the other vertical lines."""
    for v in verticals:
        if v["key"] == key:  # links that leave or reach the same bar end share its line
            v["ids"].add(link_id)
            v["y0"], v["y1"] = min(v["y0"], y0), max(v["y1"], y1)
            return v["x"]
    x = x_pref
    for _ in range(200):
        busy = any(
            v["key"] != key
            and link_id not in v["ids"]
            and abs(v["x"] - x) < lane_x
            and v["y0"] - 0.3 < y1
            and y0 < v["y1"] + 0.3
            for v in verticals
        )
        if not busy:
            break
        x += sign * lane_x
        if not lo <= x <= hi:
            x = x_pref
            break
    verticals.append({"x": x, "y0": y0, "y1": y1, "ids": {link_id}, "key": key})
    return x


bars_s, bars_e, bars_y = rows["s"].to_numpy(), rows["e"].to_numpy(), rows["y"].to_numpy()
grid_x = np.arange(x_line_lo, x_line_hi, lane_x / 4)
for link in links:
    side_a, y_a, x_a, name_a = link["from"]
    side_b, y_b, x_b, name_b = link["to"]
    down = 1 if y_b < y_a else -1  # successor below the predecessor: the gap is half a row below its row
    gap_a, gap_b = y_a - down * 0.5, y_b + down * 0.5
    sign_a, sign_b = (1 if side_a == "R" else -1), (1 if side_b == "R" else -1)
    link["xa"] = place(
        x_a + sign_a * stub, sign_a, min(y_a, gap_a), max(y_a, gap_a), link["id"], ("a", name_a, side_a, link["kind"])
    )
    link["xb"] = place(
        x_b + sign_b * stub, sign_b, min(y_b, gap_b), max(y_b, gap_b), link["id"], ("b", name_b, side_b, link["kind"])
    )
    link["gaps"] = [gap_a] if gap_a == gap_b else [gap_a, gap_b]
    if gap_a == gap_b:
        continue
    # the long leg: a column that crosses no bar of the rows between, as close as possible to both stubs
    between = (bars_y > min(y_a, y_b)) & (bars_y < max(y_a, y_b))
    free = ~((bars_s[between, None] - 0.8 <= grid_x) & (grid_x <= bars_e[between, None] + 0.8)).any(axis=0)
    cost = np.abs(grid_x - link["xa"]) + np.abs(grid_x - link["xb"])
    order = [k for k in np.argsort(cost, kind="stable") if free[k]] or [int(np.argmin(cost))]
    y0, y1 = min(gap_a, gap_b), max(gap_a, gap_b)
    link["xc"] = None
    for k in order:
        x = float(grid_x[k])
        if not any(
            abs(v["x"] - x) < lane_x and link["id"] not in v["ids"] and v["y0"] - 0.3 < y1 and y0 < v["y1"] + 0.3
            for v in verticals
        ):
            link["xc"] = x
            break
    link["xc"] = float(grid_x[order[0]]) if link["xc"] is None else link["xc"]
    verticals.append({"x": link["xc"], "y0": y0, "y1": y1, "ids": {link["id"]}, "key": ("c", link["id"])})

# Horizontal runs along the row gaps, one lane each where they overlap
runs = []
for link in links:
    if len(link["gaps"]) == 1:
        runs.append((link["gaps"][0], link["xa"], link["xb"], link["id"], 0))
    else:
        runs.append((link["gaps"][0], link["xa"], link["xc"], link["id"], 0))
        runs.append((link["gaps"][1], link["xc"], link["xb"], link["id"], 1))
lane_y = {}
for gap in sorted({r[0] for r in runs}):
    lanes = []  # right end of the last run in each lane
    mine = sorted((r for r in runs if r[0] == gap), key=lambda r: min(r[1], r[2]))
    for _, xa_, xb_, link_id, part in mine:
        lo, hi = min(xa_, xb_), max(xa_, xb_)
        lane = next((k for k, end in enumerate(lanes) if lo > end + lane_x), len(lanes))
        lanes[lane : lane + 1] = [hi]
        lane_y[(gap, link_id, part)] = lane
    n_lanes = len(lanes)
    step = min(LANE_PX / px_per_row, 2 * room / max(n_lanes - 1, 1))
    for key in [k for k in lane_y if k[0] == gap]:
        lane_y[key] = gap + ((n_lanes - 1) / 2 - lane_y[key]) * step

# Path points per link: bar end → stub → gap → (long leg → gap) → stub → successor edge
points = []
for link in links:
    side_a, y_a, x_a, _ = link["from"]
    side_b, y_b, x_b, _ = link["to"]
    if len(link["gaps"]) == 1:
        h1 = h2 = lane_y[(link["gaps"][0], link["id"], 0)]
        xc = link["xb"]
    else:
        h1, h2 = lane_y[(link["gaps"][0], link["id"], 0)], lane_y[(link["gaps"][1], link["id"], 1)]
        xc = link["xc"]
    path = [
        (x_a, y_a),
        (link["xa"], y_a),
        (link["xa"], h1),
        (xc, h1),
        (xc, h2),
        (link["xb"], h2),
        (link["xb"], y_b),
        (x_b, y_b),
    ]
    path = [pt for k, pt in enumerate(path) if k == 0 or pt != path[k - 1]]
    for k, (x, y) in enumerate(path):
        points.append(
            {
                "id": link["id"],
                "k": k,
                "x": x_min + pd.to_timedelta(x, unit="D"),
                "y": y,
                "kind": link["kind"],
                "link": link["text"],
            }
        )
points = pd.DataFrame(points, columns=["id", "k", "x", "y", "kind", "link"])

label_x = x_min - pd.to_timedelta(stub + 2 * lane_x, unit="D")
x_lo = x_min - pd.to_timedelta(pad_left, unit="D")
x_hi = x_min + pd.to_timedelta(span + pad_right, unit="D")
edge = pd.Timedelta(hours=2)  # a band whose edge lies on a limit is dropped, so the limits reach past it

plot = ggplot()

# Alternating phase bands without outlines, from left of the task names to the right end of the plot
for i, group in enumerate(groups):
    ys = rows.loc[rows[GROUP] == group, "y"]
    band = pd.DataFrame([{"xmin": x_lo + edge, "xmax": x_hi - edge, "ymin": ys.min() - 0.5, "ymax": ys.max() + 0.5}])
    band_fill = ("#EDECEA" if THEME == "light" else ELEVATED_BG) if i % 2 == 0 else PAGE_BG
    plot += geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=band,
        fill=band_fill,
        alpha=0.8,
        size=0,
        color=band_fill,
        tooltips="none",
    )

# Group header bars (aggregate span) and task bars, thinner than the row pitch so rows keep a gap
bar_size = BAR_PX / 2.13  # lets-plot line size to px
plot += geom_segment(
    aes(x=START, xend=END, y="y", yend="y"),
    data=headers,
    size=bar_size,
    color=INK,
    alpha=0.92,
    tooltips=layer_tooltips().title(f"@{TASK}").line(f"@{START} — @{END}").line("Duration: @duration days"),
)
plot += geom_segment(
    aes(x=START, xend=END, y="y", yend="y", color=GROUP),
    data=tasks,
    size=bar_size,
    alpha=0.9,
    tooltips=layer_tooltips()
    .title(f"@{TASK}")
    .line(f"@{START} — @{END}")
    .line(f"{GROUP}: @{GROUP}")
    .line("Duration: @duration days"),
    show_legend=False,
)
plot += scale_color_manual(values=list(group_colors.values()), breaks=groups)

# Dependency links: thin right-angled lines, one color and one line style per type
for kind, (label, color, line_style) in DEPENDENCY_STYLES.items():
    of_kind = points[points["kind"] == kind]
    if of_kind.empty:
        continue
    plot += geom_path(
        aes(x="x", y="y", group="id"),
        data=of_kind,
        size=0.7,
        color=color,
        linetype=line_style,
        alpha=0.95,
        tooltips=layer_tooltips().line("@link").line(f"Type: {label}"),
    )
    # the closed arrowhead sits on the last piece of each link, which enters the successor's bar edge
    last = (
        of_kind.groupby("id")
        .tail(2)
        .groupby("id")
        .agg(x=("x", "first"), xend=("x", "last"), y=("y", "first"), yend=("y", "last"), link=("link", "first"))
    )
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="yend"),
        data=last.reset_index(),
        size=0.7,
        color=color,
        linetype="solid",
        alpha=0.95,
        arrow=arrow(angle=25, length=6, type="closed"),
        tooltips=layer_tooltips().line("@link").line(f"Type: {label}"),
    )

# Names: one right-aligned column left of the first bar, phase names in bold
plot += geom_text(
    aes(x="label_x", y="y", label=TASK),
    data=headers.assign(label_x=label_x),
    hjust=1,
    size=5,
    fontface="bold",
    color=INK,
)
plot += geom_text(
    aes(x="label_x", y="y", label=TASK), data=tasks.assign(label_x=label_x), hjust=1, size=4, color=INK_SOFT
)

# Dependency legend on one line below the last row: color and line style per type
used_kinds = [kind for kind in DEPENDENCY_STYLES if kind in set(points["kind"])]
sample_days = 6 / px_per_day * 4  # sample arrow length
cursor = 0.0
plot += geom_text(
    aes(x="x", y="y", label="label"),
    data=pd.DataFrame([{"x": x_min + pd.to_timedelta(cursor, unit="D"), "y": legend_y, "label": "Dependencies:"}]),
    hjust=0,
    size=4,
    fontface="bold",
    color=INK,
)
cursor += (5.4 * len("Dependencies:") + 16) / px_per_day
for kind in used_kinds:
    label, color, line_style = DEPENDENCY_STYLES[kind]
    sample = pd.DataFrame(
        [
            {
                "x": x_min + pd.to_timedelta(cursor, unit="D"),
                "xend": x_min + pd.to_timedelta(cursor + sample_days, unit="D"),
                "y": legend_y,
            }
        ]
    )
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"),
        data=sample,
        size=0.8,
        color=color,
        linetype=line_style,
        arrow=arrow(angle=25, length=5, type="closed"),
    )
    cursor += sample_days + 6 / px_per_day
    plot += geom_text(
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame([{"x": x_min + pd.to_timedelta(cursor, unit="D"), "y": legend_y, "label": label}]),
        hjust=0,
        size=4,
        color=INK_SOFT,
    )
    cursor += (4.6 * len(label) + 16) / px_per_day

# Scales and labels
x_breaks = pd.date_range(start=x_min, end=x_hi, freq="W-MON").tolist()
plot += scale_x_datetime(format="%b %d", limits=[x_lo, x_hi], breaks=x_breaks)
plot += scale_y_continuous(breaks=[], labels=[], expand=[0, 0], limits=[y_low, y_high + 0.05])
plot += labs(
    x=f"Project timeline ({x_min.year})",
    y="",
    title="gantt-dependencies · python · letsplot · anyplot.ai",
    subtitle="Software development lifecycle — task dependencies across phases",
)

# Theme — canvas 800×450, saved at scale=4 → 3200×1800 px
plot += theme_minimal()
plot += theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    axis_title_x=element_text(size=12, color=INK_SOFT, margin=[10, 0, 0, 0]),
    axis_title_y=element_blank(),
    axis_text_x=element_text(size=10, angle=45, color=INK_SOFT),
    axis_text_y=element_blank(),
    plot_title=element_text(size=16, face="bold", color=INK),
    plot_subtitle=element_text(size=13, color=INK_SOFT),
    panel_grid_major_y=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_x=element_line(color=GRID, size=0.3),
    panel_border=element_blank(),
    plot_margin=[20, 15, 15, 15],
)
plot += ggsize(800, 450)

# Save — PNG at scale=4 (3200×1800) + interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
