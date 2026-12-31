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
# Layout units: x in days, y in rows (one row = 1.0); sizes marked _U are plot units of the 800 x 450 canvas
PANEL_U = 750  # drawable width of the panel
PANEL_H_U = 300  # drawable height of the panel
SEP_U = 4.4  # least distance between parallel lines: 8 px on a 1600 px wide page
STUB_U = 10  # run a line keeps straight at a bar end, long enough for the arrow head
CHAR_TASK_U = 4.4  # width of one task-name character
CHAR_HEAD_U = 6.2  # width of one bold phase-name character
LABEL_GAP_U = 10  # gap between a header bar and its phase name
BAR_HALF = 0.22  # half the bar height, in rows
BLOCK_COST = 60  # route penalty for a vertical leg that runs through a bar
N_STEPS = 60  # candidate columns on each side of a bar end

groups = list(df[GROUP].unique())
group_colors = dict(zip(groups, IMPRINT_PALETTE))

# One header row per group (aggregate span) above its tasks, listed top to bottom
rows = []
for group in groups:
    members = df[df[GROUP] == group].sort_values(START, kind="stable")
    rows.append({TASK: group, START: members[START].min(), END: members[END].max(), GROUP: group, "header": True})
    rows.extend({**m, "header": False} for m in members.assign(row_id=members.index).to_dict("records"))
rows = pd.DataFrame(rows)
n_rows = len(rows)
rows["y"] = (n_rows - 1 - rows.index).astype(float)
rows["duration"] = (rows[END] - rows[START]).dt.days
headers = rows[rows["header"]]
tasks = rows[~rows["header"]]

# Scale: the plot units per day follow from the space the labels and the line corridors take
day = pd.Timedelta(days=1)
x_min = rows[START].min()
x_max = rows[END].max()
span = (x_max - x_min) / day
row_u = PANEL_H_U / (n_rows + 2.2)
lane = min(SEP_U / row_u, 0.3)
corridor_u = STUB_U + 3 * SEP_U
left_u = CHAR_TASK_U * df[TASK].str.len().max() + corridor_u + 8
right_u = LABEL_GAP_U + CHAR_HEAD_U * df[GROUP].str.len().max() + corridor_u
upd = (PANEL_U - left_u - right_u) / span
sep, stub, step = SEP_U / upd, STUB_U / upd, SEP_U / upd
left_lim, right_lim = -corridor_u / upd, span + (right_u - 4) / upd
label_x = -(corridor_u + 4) / upd

# Day coordinates of every bar; a header also blocks the width of its phase name
rows["lo"] = (rows[START] - x_min) / day
rows["hi"] = (rows[END] - x_min) / day
is_header = rows["header"].to_numpy()
rows.loc[rows["header"], "hi"] += (LABEL_GAP_U + CHAR_HEAD_U * rows.loc[rows["header"], TASK].str.len()) / upd
row_y, row_lo, row_hi = rows["y"].to_numpy(), rows["lo"].to_numpy(), rows["hi"].to_numpy()

# Dependency links: each is anchored at the bar ends its type names (S = start, E = end)
task_rows = rows[~rows["header"]]
first_task = task_rows.drop_duplicates(TASK).set_index(TASK)
task_by_id = task_rows.set_index("row_id")
default_kind = next(iter(DEPENDENCY_STYLES))
links = []
for row_id, item in df.iterrows():
    if pd.isna(item[DEPENDS_ON]) or item[DEPENDS_ON] == "":
        continue
    preds = str(item[DEPENDS_ON]).split(";")
    kinds = (str(item[DEP_TYPES]).split(";") if pd.notna(item[DEP_TYPES]) else []) + [default_kind] * len(preds)
    for pred, kind in zip(preds, kinds):
        if pred not in first_task.index:
            continue  # a link to a task that is not in the table is not drawn
        kind = kind if kind in DEPENDENCY_STYLES else default_kind
        if row_id not in task_by_id.index:
            continue
        a, b = first_task.loc[pred], task_by_id.loc[row_id]
        # Side of a bar: -1 is its start (line runs left), +1 its end (line runs right)
        side_from, side_to = (-1 if kind.startswith("S") else 1), (1 if kind.endswith("F") else -1)
        links.append(
            {
                "kind": kind,
                "link": f"{pred} → {item[TASK]}",
                "yp": a["y"],
                "ys": b["y"],
                "xp": a["hi"] if side_from > 0 else a["lo"],
                "xs": b["hi"] if side_to > 0 else b["lo"],
                "sp": side_from,
                "ss": side_to,
            }
        )

# Ports: a bar end that both sends and receives lines gives each role its own height in the bar
votes = {}
for lk in links:
    votes.setdefault(("out", lk["yp"], lk["sp"]), []).append(np.sign(lk["ys"] - lk["yp"]))
    votes.setdefault(("in", lk["ys"], lk["ss"]), []).append(np.sign(lk["yp"] - lk["ys"]))
ports = {}
for (role, y_end, side), vote in votes.items():
    other = votes.get(("in" if role == "out" else "out", y_end, side))
    if other is None:
        ports[(role, y_end, side)] = 0.0
    else:
        higher = np.mean(vote) > np.mean(other) or (np.mean(vote) == np.mean(other) and role == "in")
        ports[(role, y_end, side)] = lane / 2 if higher else -lane / 2

# Routing: each link leaves its bar end, turns into a gap between two rows, runs along a lane of that gap
# and turns again beside the successor. The long vertical leg takes a column that no bar covers.
n_lanes = max(1, int(2 * (0.5 - BAR_HALF - 0.08) / lane) + 1)
lane_offsets = sorted(((i - (n_lanes - 1) / 2) * lane for i in range(n_lanes)), key=abs)
used_vertical = []  # (x, y low, y high) of every vertical leg drawn so far
used_lane = {}  # (gap y, lane offset) -> [(x low, x high)]
steps = np.arange(N_STEPS)
paths = []
for link_id, lk in sorted(enumerate(links), key=lambda e: -abs(e[1]["yp"] - e[1]["ys"])):
    yp, ys = lk["yp"], lk["ys"]
    y_out = yp + ports[("out", yp, lk["sp"])]
    y_in = ys + ports[("in", ys, lk["ss"])]
    dir_out, dir_in = lk["sp"], lk["ss"]
    cols_out = lk["xp"] + dir_out * (stub + steps * step)
    cols_in = lk["xs"] + dir_in * (stub + steps * step)
    cols_out = cols_out[(cols_out >= left_lim) & (cols_out <= right_lim)]
    cols_in = cols_in[(cols_in >= left_lim) & (cols_in <= right_lim)]

    # Bars the long vertical leg would run through, per candidate column
    between = (row_y > min(yp, ys)) & (row_y < max(yp, ys))
    blk_lo, blk_hi = row_lo[between][:, None] - step, row_hi[between][:, None] + step
    hit_out = ((blk_lo <= cols_out[None, :]) & (blk_hi >= cols_out[None, :])).sum(0)
    hit_in = ((blk_lo <= cols_in[None, :]) & (blk_hi >= cols_in[None, :])).sum(0)

    # Option A: long leg beside the predecessor, lane in the gap before the successor.
    # Option B: lane in the gap after the predecessor, long leg beside the successor.
    near = cols_in[:4]
    cost_a = (
        BLOCK_COST * hit_out[:, None]
        + abs(cols_out - lk["xp"])[:, None]
        + abs(near - lk["xs"])[None, :]
        + abs(near[None, :] - cols_out[:, None])
    )
    near = cols_out[:4]
    cost_b = (
        BLOCK_COST * hit_in[None, :]
        + abs(cols_in - lk["xs"])[None, :]
        + abs(near - lk["xp"])[:, None]
        + abs(cols_in[None, :] - near[:, None])
    )
    # option is True for A (lane beside the successor), False for B
    options = [(c, True, cols_out[i], cols_in[j]) for (i, j), c in np.ndenumerate(cost_a)]
    options += [(c, False, cols_out[i], cols_in[j]) for (i, j), c in np.ndenumerate(cost_b)]
    options.sort(key=lambda o: o[0])

    chosen = None
    for _, option, x_a, x_b in options:
        if option:
            gap = ys + 0.5 if yp >= ys else ys - 0.5
        else:
            gap = yp - 0.5 if yp >= ys else yp + 0.5
        for offset in lane_offsets:
            y_lane = gap + offset
            x_lo, x_hi = min(x_a, x_b), max(x_a, x_b)
            legs = [(x_a, min(y_out, y_lane), max(y_out, y_lane)), (x_b, min(y_lane, y_in), max(y_lane, y_in))]
            lane_free = all(x_hi + sep <= u1 or u2 + sep <= x_lo for u1, u2 in used_lane.get((gap, offset), []))
            legs_free = all(
                not (abs(x - ux) < sep * 0.999 and lo < uhi - 0.05 and ulo < hi - 0.05)
                for x, lo, hi in legs
                for ux, ulo, uhi in used_vertical
            )
            if lane_free and legs_free:
                chosen = (x_a, x_b, gap, offset, legs)
                break
        if chosen:
            break
    if chosen is None:  # no clear route left: take the cheapest one and accept the overlap
        _, option, x_a, x_b = options[0]
        gap = (ys + 0.5 if yp >= ys else ys - 0.5) if option else (yp - 0.5 if yp >= ys else yp + 0.5)
        y_lane = gap
        chosen = (
            x_a,
            x_b,
            gap,
            0.0,
            [(x_a, min(y_out, y_lane), max(y_out, y_lane)), (x_b, min(y_lane, y_in), max(y_lane, y_in))],
        )
    x_a, x_b, gap, offset, legs = chosen
    used_vertical.extend(legs)
    used_lane.setdefault((gap, offset), []).append((min(x_a, x_b), max(x_a, x_b)))
    y_lane = gap + offset
    corners = [(lk["xp"], y_out), (x_a, y_out), (x_a, y_lane), (x_b, y_lane), (x_b, y_in), (lk["xs"], y_in)]
    corners = [c for i, c in enumerate(corners) if i == 0 or c != corners[i - 1]]
    paths.extend({"id": link_id, "kind": lk["kind"], "link": lk["link"], "x": cx, "y": cy} for cx, cy in corners)
paths = pd.DataFrame(paths, columns=["id", "kind", "link", "x", "y"])
paths["x"] = x_min + pd.to_timedelta(paths["x"], unit="D")

plot = ggplot()

# Alternating phase bands without outlines
band_xmin = x_min + pd.Timedelta(days=label_x - (CHAR_TASK_U * df[TASK].str.len().max() + 4) / upd)
band_xmax = x_min + pd.Timedelta(days=right_lim + 4 / upd)
for i, group in enumerate(groups):
    ys = rows.loc[rows[GROUP] == group, "y"]
    band = pd.DataFrame([{"xmin": band_xmin, "xmax": band_xmax, "ymin": ys.min() - 0.5, "ymax": ys.max() + 0.5}])
    band_fill = ("#EDECEA" if THEME == "light" else ELEVATED_BG) if i % 2 == 0 else PAGE_BG
    plot += geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=band,
        fill=band_fill,
        alpha=0.8,
        size=0,
        color=band_fill,
    )

# Group header bars (aggregate span) and task bars, thinner than the row pitch so rows keep a gap
rows_bars = rows.assign(ymin=rows["y"] - BAR_HALF, ymax=rows["y"] + BAR_HALF)
plot += geom_rect(
    aes(xmin=START, xmax=END, ymin="ymin", ymax="ymax"),
    data=rows_bars[rows_bars["header"]],
    fill=INK,
    alpha=0.92,
    size=0,
    tooltips=layer_tooltips().title(f"@{TASK}").line(f"@{START} — @{END}").line("Duration: @duration days"),
)
plot += geom_rect(
    aes(xmin=START, xmax=END, ymin="ymin", ymax="ymax", fill=GROUP),
    data=rows_bars[~rows_bars["header"]],
    alpha=0.9,
    size=0,
    tooltips=layer_tooltips()
    .title(f"@{TASK}")
    .line(f"@{START} — @{END}")
    .line(f"{GROUP}: @{GROUP}")
    .line("Duration: @duration days"),
    show_legend=False,
)
plot += scale_fill_manual(values=list(group_colors.values()), breaks=groups)

# Dependency lines: one color and one line style per type, right-angled, ending in a closed arrow head
for kind, (label, color, line_style) in DEPENDENCY_STYLES.items():
    of_kind = paths[paths["kind"] == kind]
    if of_kind.empty:
        continue
    last = of_kind.groupby("id").tail(2).assign(order=lambda t: t.groupby("id").cumcount())
    heads = last.pivot(index="id", columns="order", values=["x", "y"])
    heads.columns = ["x", "xend", "y", "yend"]
    heads = heads.reset_index().merge(of_kind.drop_duplicates("id")[["id", "link"]], on="id")
    plot += geom_path(
        aes(x="x", y="y", group="id"),
        data=of_kind,
        size=0.8,
        color=color,
        linetype=line_style,
        alpha=0.95,
        tooltips=layer_tooltips().line("@link").line(f"Type: {label}"),
    )
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="yend"),
        data=heads,
        size=0.8,
        color=color,
        linetype="solid",
        alpha=0.95,
        arrow=arrow(angle=22, length=5, type="closed"),
        tooltips=layer_tooltips().line("@link").line(f"Type: {label}"),
    )

# Labels: phase names right of the header bars, task names in one right-aligned column left of the bars
plot += geom_text(
    aes(x="label_x", y="y", label=TASK),
    data=headers.assign(label_x=headers[END] + pd.Timedelta(days=LABEL_GAP_U / upd)),
    hjust=0,
    size=5,
    fontface="bold",
    color=INK,
)
plot += geom_text(
    aes(x="label_x", y="y", label=TASK),
    data=tasks.assign(label_x=x_min + pd.Timedelta(days=label_x)),
    hjust=1,
    size=4,
    color=INK_SOFT,
)

# Dependency legend in one line below the last row: color and line style per type
used_kinds = [kind for kind in DEPENDENCY_STYLES if kind in set(paths["kind"])]
legend_y = -1.1
sample_u, gap_u, entry_gap_u, char_u = 26, 5, 22, 4.4
title_u = 13 * 4.8
entry_u = [sample_u + gap_u + char_u * len(DEPENDENCY_STYLES[k][0]) for k in used_kinds]
legend_u = title_u + gap_u + sum(entry_u) + entry_gap_u * len(used_kinds)
cursor = span + (right_u - 4) / upd - legend_u / upd
plot += geom_text(
    aes(x="x", y="y", label="label"),
    data=pd.DataFrame([{"x": x_min + pd.Timedelta(days=cursor), "y": legend_y, "label": "Dependencies:"}]),
    hjust=0,
    size=4,
    fontface="bold",
    color=INK,
)
cursor += (title_u + gap_u) / upd
for kind, width_u in zip(used_kinds, entry_u):
    label, color, line_style = DEPENDENCY_STYLES[kind]
    plot += geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"),
        data=pd.DataFrame(
            [
                {
                    "x": x_min + pd.Timedelta(days=cursor),
                    "xend": x_min + pd.Timedelta(days=cursor + sample_u / upd),
                    "y": legend_y,
                }
            ]
        ),
        size=0.8,
        color=color,
        linetype=line_style,
        arrow=arrow(angle=22, length=5, type="closed"),
    )
    plot += geom_text(
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame(
            [{"x": x_min + pd.Timedelta(days=cursor + (sample_u + gap_u) / upd), "y": legend_y, "label": label}]
        ),
        hjust=0,
        size=4,
        color=INK_SOFT,
    )
    cursor += (width_u + entry_gap_u) / upd

# Scales and labels
x_breaks = pd.date_range(start=x_min, end=x_max + pd.Timedelta(days=10), freq="W-MON").tolist()
plot += scale_x_datetime(format="%b %d", limits=[band_xmin, band_xmax], breaks=x_breaks, expand=[0, 0])
plot += scale_y_continuous(breaks=[], labels=[], expand=[0, 0], limits=[legend_y - 0.6, n_rows - 0.5])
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
    axis_title_x=element_text(size=12, color=INK_SOFT),
    axis_title_y=element_blank(),
    axis_text_x=element_text(size=10, angle=45, color=INK_SOFT),
    axis_text_y=element_blank(),
    plot_title=element_text(size=16, face="bold", color=INK),
    plot_subtitle=element_text(size=13, color=INK_SOFT),
    panel_grid_major_y=element_blank(),
    panel_grid_minor=element_blank(),
    panel_grid_major_x=element_line(color=GRID, size=0.3),
    panel_border=element_blank(),
    plot_margin=[20, 20, 15, 15],
)
plot += ggsize(800, 450)

# Save — PNG at scale=4 (3200×1800) + interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
