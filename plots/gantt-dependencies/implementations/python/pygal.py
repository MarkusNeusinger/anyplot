""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: pygal 3.1.3 | Python 3.14.11
Quality: 92/100 | Updated: 2026-12-31
"""

import os
import re
from datetime import timedelta

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRITICAL_COLOR = IMPRINT_PALETTE[4]  # Imprint pos 5 — matte red, critical path semantic anchor
PHASE_PALETTE = [c for c in IMPRINT_PALETTE if c != CRITICAL_COLOR]  # phases never take the critical-path red

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
GROUP = "Phase"  # role: group
DEPENDS_ON = "Depends on"  # role: depends_on

# Data: replace this block with your own table, for example df = pd.read_csv("project.csv")
# Software development project: one row per task, finish-to-start dependencies by task name
df = pd.DataFrame(
    [
        ("Requirements Gathering", "2025-01-06", "2025-01-17", "Requirements", []),
        ("Stakeholder Interviews", "2025-01-20", "2025-01-31", "Requirements", ["Requirements Gathering"]),
        ("Requirements Document", "2025-02-03", "2025-02-14", "Requirements", ["Stakeholder Interviews"]),
        ("Architecture Design", "2025-02-17", "2025-02-28", "Design", ["Requirements Document"]),
        ("UI/UX Design", "2025-02-17", "2025-03-07", "Design", ["Requirements Document"]),
        ("Database Schema", "2025-03-03", "2025-03-14", "Design", ["Architecture Design"]),
        ("API Specification", "2025-03-03", "2025-03-14", "Design", ["Architecture Design"]),
        ("Backend Development", "2025-03-17", "2025-04-11", "Development", ["Database Schema", "API Specification"]),
        ("Frontend Development", "2025-03-17", "2025-04-11", "Development", ["UI/UX Design", "API Specification"]),
        ("Integration", "2025-04-14", "2025-04-25", "Development", ["Backend Development", "Frontend Development"]),
        ("Unit Testing", "2025-04-14", "2025-05-02", "Testing", ["Backend Development"]),
        ("Integration Testing", "2025-04-28", "2025-05-09", "Testing", ["Integration"]),
        ("User Acceptance Testing", "2025-05-12", "2025-05-23", "Testing", ["Integration Testing"]),
        ("Deployment Prep", "2025-05-12", "2025-05-19", "Deployment", ["Integration Testing"]),
        (
            "Production Deployment",
            "2025-05-26",
            "2025-05-30",
            "Deployment",
            ["User Acceptance Testing", "Deployment Prep"],
        ),
        ("Post-Launch Support", "2025-06-02", "2025-06-13", "Deployment", ["Production Deployment"]),
    ],
    columns=[TASK, START, END, GROUP, DEPENDS_ON],
)
df[DEPENDS_ON] = df[DEPENDS_ON].map("; ".join)  # one cell per task: names joined by "; "
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
# a bar needs an ordered start and end at least a day apart to be drawn
first_day_of_bar = df[[START, END]].min(axis=1)
df[END] = pd.concat([df[[START, END]].max(axis=1), first_day_of_bar + pd.Timedelta(days=1)], axis=1).max(axis=1)
df[START] = first_day_of_bar
categories = list(dict.fromkeys(df[GROUP]))
cat_colors = {cat: PHASE_PALETTE[i] for i, cat in enumerate(categories)}
task_end = dict(zip(df[TASK], df[END], strict=True))
deps_of = {
    name: [d.strip() for d in str(cell).split(";") if d.strip() and d.strip() in task_end]
    for name, cell in zip(df[TASK], df[DEPENDS_ON], strict=True)
}

# Critical path: from the last-finishing task, follow every predecessor that finishes latest
critical = set()
frontier = [df.loc[df[END].idxmax(), TASK]]
while frontier:
    name = frontier.pop()
    if name in critical:
        continue
    critical.add(name)
    deps = deps_of[name]
    if deps:
        latest = max(task_end[d] for d in deps)
        frontier.extend(d for d in deps if task_end[d] == latest)

reference = df[START].min().replace(month=1, day=1)
phase_spans = {cat: (df.loc[df[GROUP] == cat, START].min(), df.loc[df[GROUP] == cat, END].max()) for cat in categories}

start_day = (df[START].min() - reference).days - 5
end_day = (df[END].max() - reference).days + 3
day_range = end_day - start_day

# Display rows bottom-to-top (pygal x_labels[0] = bottom row)
display_rows = []
for cat in reversed(categories):
    for row in reversed(list(df[df[GROUP] == cat][[TASK, GROUP, START, END, DEPENDS_ON]].itertuples(index=False))):
        display_rows.append((False, tuple(row)))
    display_rows.append((True, cat))

num_rows = len(display_rows)


def span_text(s, e):
    """Tooltip text of a bar: 'Mar 17 – Apr 11, 2025'."""
    first = f"{s:%b} {s.day}" + (f", {s.year}" if s.year != e.year else "")
    return f"{first} – {e:%b} {e.day}, {e.year}"


# HorizontalStackedBar: transparent offset bar + per-category bars (pygal-native Gantt technique)
offset_data = []
cat_series = {c: [] for c in categories}

for is_phase, row_data in display_rows:
    if is_phase:
        cat = row_data
        ps, pe = phase_spans[cat]
        offset = (ps - reference).days - start_day
        dur = (pe - ps).days
        offset_data.append(offset)
        for c in categories:
            if c == cat:
                cat_series[c].append(
                    {
                        "value": dur,
                        "label": f"{cat} (phase)",
                        "formatter": lambda _, tip=span_text(ps, pe): tip,
                        "style": f"fill-opacity:0.22;stroke:{cat_colors[c]};stroke-width:2;stroke-opacity:0.7",
                    }
                )
            else:
                cat_series[c].append(None)
    else:
        name, category, s, e, deps = row_data
        offset = (s - reference).days - start_day
        dur = (e - s).days
        offset_data.append(offset)
        is_crit = name in critical
        for c in categories:
            if c == category:
                if is_crit:
                    style = f"fill-opacity:0.92;stroke:{INK};stroke-width:1"
                else:
                    style = f"fill-opacity:0.62;stroke-dasharray:5,3;stroke-width:1;stroke:{INK_MUTED}"
                cat_series[c].append(
                    {"value": dur, "label": name, "formatter": lambda _, tip=span_text(s, e): tip, "style": style}
                )
            else:
                cat_series[c].append(None)

row_labels = []
for is_phase, row_data in display_rows:
    if is_phase:
        row_labels.append(f"▶ {row_data}")
    else:
        row_labels.append(f"  {row_data[0]}")

# Title length-based font scaling (67-char baseline → 66px default)
title = "gantt-dependencies · python · pygal · anyplot.ai"
title_n = len(title)
title_ratio = 67 / title_n if title_n > 67 else 1.0
title_fs = max(44, round(66 * title_ratio))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=("rgba(0,0,0,0)",) + tuple(cat_colors[c] for c in categories),
    font_family="Consolas, monospace",
    title_font_size=title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=22,
    tooltip_font_size=44,
    stroke_width=2,
)

first_day = reference + timedelta(days=start_day)
months = pd.date_range(df[START].min().replace(day=1), df[END].max(), freq="MS")
month_positions = [(m - reference).days - start_day for m in months if m >= first_day]

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    show_legend=False,
    print_values=False,
    show_y_guides=True,
    show_x_guides=False,
    show_y_labels=True,
    show_x_labels=True,
    y_labels=month_positions,
    value_formatter=lambda v: (reference + timedelta(days=int(round(v)) + start_day)).strftime("%b %Y"),
    margin=50,
    margin_bottom=210,
    spacing=12,
    range=(0, day_range),
    rounded_bars=4,
    # only drawn bars react to the pointer: the transparent offset series stays silent
    css=["file://style.css", "file://graph.css", "inline:.serie-0 .bar rect { pointer-events: none; }"],
)

chart.x_labels = row_labels
chart.add("", offset_data)
for cat in categories:
    chart.add(cat, cat_series[cat])

svg_string = chart.render().decode("utf-8")

# Plot area offset and plot width, read from the rendered SVG
m1 = re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg_string)
plot_left, plot_top = float(m1.group(1)), float(m1.group(2))
m2 = re.search(r'<rect[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"[^>]*class="background"', svg_string[m1.end() :])
plot_w, plot_h = float(m2.group(1)), float(m2.group(2))

# Read every drawn bar's real rectangle off pygal's own SVG (the series after the transparent offset one),
# so arrows, diamonds and row bands sit on the bars' true centres and edges
bar_rect = {}
for chunk in svg_string.split('<g class="series serie-')[2:]:
    for bm in re.finditer(
        r'<rect x="([\d.]+)" y="([\d.]+)"[^>]*? width="([\d.]+)" height="([\d.]+)"[^>]*/>.*?'
        r'<desc class="x_label">([^<]*)</desc>',
        chunk,
        re.S,
    ):
        x, y, w, h, label = bm.groups()
        bar_rect[label.strip()] = (plot_left + float(x), plot_top + float(y), float(w), float(h))

row_keys = [f"▶ {rd}" if is_phase else rd[0] for is_phase, rd in display_rows]
all_bars = {}  # every row's bar: left edge, right edge, vertical centre
for key in row_keys:
    bx, by, bw, bh = bar_rect[key]
    all_bars[key] = {"xs": bx, "xe": bx + bw, "yc": by + bh / 2}
bar_pos = {name: all_bars[name] for name in df[TASK]}
row_pitch = abs(all_bars[row_keys[1]]["yc"] - all_bars[row_keys[0]]["yc"])

custom = []

# SVG defs: arrowhead markers for standard and critical-path dependencies
custom.append(
    "<defs>"
    f'<marker id="arr_dep" markerUnits="userSpaceOnUse" markerWidth="20" markerHeight="16" refX="19" refY="8" '
    f'orient="auto"><polygon points="0 0,20 8,0 16" fill="{INK_SOFT}"/>'
    "</marker>"
    f'<marker id="arr_crit" markerUnits="userSpaceOnUse" markerWidth="20" markerHeight="16" refX="19" refY="8" '
    f'orient="auto"><polygon points="0 0,20 8,0 16" fill="{CRITICAL_COLOR}"/>'
    "</marker>"
    "</defs>"
)

# Alternating row backgrounds — theme-adaptive, ink-tinted
for i, key in enumerate(row_keys):
    y_top = all_bars[key]["yc"] - row_pitch / 2
    if display_rows[i][0]:
        opacity = "0.07"
    elif i % 2 == 0:
        opacity = "0.03"
    else:
        continue
    custom.append(
        f'<rect x="{plot_left:.1f}" y="{y_top:.1f}" width="{plot_w:.1f}" height="{row_pitch:.1f}" '
        f'fill="{INK}" opacity="{opacity}"/>'
    )

# Diamond milestone markers at the two ends of each phase aggregate bar
for is_phase, row_data in display_rows:
    if not is_phase:
        continue
    cat = row_data
    bar = all_bars[f"▶ {cat}"]
    x_s, x_e, yc = bar["xs"], bar["xe"], bar["yc"]
    color = cat_colors[cat]
    ds = 15
    for dx in [x_s, x_e]:
        custom.append(
            f'<polygon points="{dx:.1f},{yc - ds:.1f} {dx + ds:.1f},{yc:.1f} '
            f'{dx:.1f},{yc + ds:.1f} {dx - ds:.1f},{yc:.1f}" '
            f'fill="{color}" opacity="0.9"/>'
        )

# Dependency arrows — elbow connectors, critical path in Imprint matte red
LANE = 15  # px between vertical legs: above the 14 px (7 px on the 1600 px page) that keeps lines apart
CLEAR = 4  # px a vertical leg keeps from any bar edge
HEAD = 22  # px of straight run the arrowhead needs before the successor's left edge
legs = []  # placed vertical legs: (x, y_lo, y_hi, source, target)


def leg_free(x, y_a, y_b, src_id, tgt_id):
    """A vertical leg may share a line with another only when both leave or both reach the same task."""
    lo, hi = sorted((y_a, y_b))
    for lx_, llo, lhi, lsrc, ltgt in legs:
        if min(hi, lhi) - max(lo, llo) <= 1:
            continue
        gap = abs(x - lx_)
        if gap < 1 and (lsrc == src_id or ltgt == tgt_id):
            continue
        if gap < LANE:
            return False
    return True


links = sorted(
    ((did, tid) for tid, deps in deps_of.items() for did in deps),
    key=lambda link: -abs(bar_pos[link[0]]["yc"] - bar_pos[link[1]]["yc"]),
)
route_paths = []
for did, tid in links:
    x1, y1 = bar_pos[did]["xe"], bar_pos[did]["yc"]
    x2, y2 = bar_pos[tid]["xs"], bar_pos[tid]["yc"]
    y_lo, y_hi = sorted((y1, y2))
    crossed = [b for b in all_bars.values() if y_lo + 1 < b["yc"] < y_hi - 1]
    pts = None
    if abs(y1 - y2) < 4:
        pts = [(x1, y1), (x2, y2)]
    else:
        # simple elbow: the vertical leg runs in a free column just before the target
        for k in range(12):
            mx = x2 - HEAD - k * LANE
            in_bar = any(b["xs"] - CLEAR <= mx <= b["xe"] + CLEAR for b in crossed)
            if mx > x1 + CLEAR and not in_bar and leg_free(mx, y1, y2, did, tid):
                legs.append((mx, y1, y2, did, tid))
                pts = [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
                break
    if pts is None:
        # detour: step off the source, run along the gap below (or above) its row to a free column left of
        # every bar the link passes, then down (or up) to the successor's row
        y_gap = y1 + (row_pitch / 2 if y2 > y1 else -row_pitch / 2)
        left_edge = min(b["xs"] for b in crossed) if crossed else x2
        for k in range(12):
            xl = min(left_edge, x2) - HEAD - k * LANE
            xa = x1 + 20
            if leg_free(xl, y_gap, y2, did, tid) and leg_free(xa, y1, y_gap, did, tid):
                legs.append((xl, y_gap, y2, did, tid))
                legs.append((xa, y1, y_gap, did, tid))
                pts = [(x1, y1), (xa, y1), (xa, y_gap), (xl, y_gap), (xl, y2), (x2, y2)]
                break
    if pts is None:  # a crowded table leaves no free lane: plain elbow, lines may then share a column
        mx = x2 - HEAD
        pts = [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
    route_paths.append((did, tid, pts))

for did, tid, pts in route_paths:
    d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    if tid in critical and did in critical:
        color, sw, marker, op = CRITICAL_COLOR, "3.5", "url(#arr_crit)", "0.88"
    else:
        color, sw, marker, op = INK_SOFT, "3", "url(#arr_dep)", "0.75"
    custom.append(
        f'<path d="{d}" stroke="{color}" stroke-width="{sw}" stroke-linejoin="round" fill="none" '
        f'opacity="{op}" marker-end="{marker}"/>'
    )

# X-axis timeline label (below axis tick labels)
tl_x = plot_left + plot_w / 2
tl_y = plot_top + plot_h + 90
custom.append(
    f'<text x="{tl_x:.1f}" y="{tl_y:.1f}" font-size="42" fill="{INK}" '
    f'font-family="Consolas, monospace" text-anchor="middle" font-weight="600">'
    f"Project Timeline ({df[START].min():%b} – {df[END].max():%b %Y})</text>"
)

# Bottom legend — category color swatches + critical path and non-critical indicators
ly = plot_top + plot_h + 145
lx = plot_left - 330
sp = 370

for idx, cat in enumerate(categories):
    x = lx + idx * sp
    color = cat_colors[cat]
    custom.append(f'<rect x="{x:.1f}" y="{ly:.1f}" width="30" height="30" fill="{color}" rx="3"/>')
    custom.append(
        f'<text x="{x + 38:.1f}" y="{ly + 24:.1f}" font-family="Consolas, monospace" '
        f'font-size="42" fill="{INK}">{cat}</text>'
    )

cpx = lx + len(categories) * sp
custom.append(
    f'<line x1="{cpx:.1f}" y1="{ly + 13:.1f}" x2="{cpx + 40:.1f}" y2="{ly + 13:.1f}" '
    f'stroke="{CRITICAL_COLOR}" stroke-width="3.5" marker-end="url(#arr_crit)"/>'
)
custom.append(
    f'<text x="{cpx + 52:.1f}" y="{ly + 24:.1f}" font-family="Consolas, monospace" '
    f'font-size="42" fill="{INK}">Critical Path</text>'
)

ncx = cpx + 420
custom.append(
    f'<rect x="{ncx:.1f}" y="{ly:.1f}" width="30" height="30" fill="{IMPRINT_PALETTE[0]}" fill-opacity="0.62" '
    f'stroke="{INK_MUTED}" stroke-width="2" stroke-dasharray="5,3" rx="3"/>'
)
custom.append(
    f'<line x1="{ncx + 40:.1f}" y1="{ly + 15:.1f}" x2="{ncx + 80:.1f}" y2="{ly + 15:.1f}" '
    f'stroke="{INK_SOFT}" stroke-width="3" opacity="0.75" marker-end="url(#arr_dep)"/>'
)
custom.append(
    f'<text x="{ncx + 92:.1f}" y="{ly + 24:.1f}" font-family="Consolas, monospace" '
    f'font-size="42" fill="{INK}">Non-critical</text>'
)

# Inject custom SVG elements into pygal's rendered output
# (pointer-events off, so only the drawn bars answer a hover)
overlay = '<g pointer-events="none">' + "\n".join(custom) + "</g>"
svg_out = svg_string.replace("</svg>", overlay + "\n</svg>")
svg_out = svg_out.replace(">No data<", "><")

cairosvg.svg2png(bytestring=svg_out.encode(), write_to=f"plot-{THEME}.png")

# The interactive page is the same chart as the picture, arrows, legend and axis title included
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_out.encode())
