""" anyplot.ai
gantt-dependencies: Gantt Chart with Dependencies
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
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
end_day = (df[END].max() - reference).days + 5
day_range = end_day - start_day

# Display rows bottom-to-top (pygal x_labels[0] = bottom row)
display_rows = []
for cat in reversed(categories):
    for row in reversed(list(df[df[GROUP] == cat][[TASK, GROUP, START, END, DEPENDS_ON]].itertuples(index=False))):
        display_rows.append((False, tuple(row)))
    display_rows.append((True, cat))

num_rows = len(display_rows)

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
                cat_series[c].append({"value": dur, "style": style})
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
    spacing=4,
    range=(0, day_range),
    rounded_bars=4,
)

chart.x_labels = row_labels
chart.add("", offset_data)
for cat in categories:
    chart.add(cat, cat_series[cat])

svg_string = chart.render().decode("utf-8")

# Extract plot area from rendered SVG — fallbacks calibrated to 3200×1800 canvas
plot_left, plot_top, plot_w, plot_h = 410, 110, 2630, 1420

m1 = re.search(r'class="plot[^"]*"[^>]*transform="translate\(([\d.]+)[, ]+([\d.]+)\)"', svg_string)
if not m1:
    m1 = re.search(r'transform="translate\(([\d.]+)[, ]+([\d.]+)\)"[^>]*class="plot', svg_string)
if m1:
    plot_left, plot_top = float(m1.group(1)), float(m1.group(2))

m2 = re.compile(r'<rect[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"[^>]*class="background"').search(
    svg_string, m1.end() if m1 else 0
)
if m2:
    plot_w, plot_h = float(m2.group(1)), float(m2.group(2))

row_h = plot_h / num_rows

# pygal pads the value axis inside the plot area, so read the real scale off its month guide lines
guide_x = [float(g) for g in re.findall(r'<path d="M([\d.]+) 0\.0+ v[\d.]+" class="(?:major|guide) line"', svg_string)]
if len(guide_x) >= 2 and len(month_positions) >= 2:
    px_per_day = (guide_x[1] - guide_x[0]) / (month_positions[1] - month_positions[0])
    origin_x = plot_left + guide_x[0] - month_positions[0] * px_per_day
else:
    px_per_day, origin_x = plot_w / day_range, plot_left

# Map task IDs to bar pixel positions for dependency arrow rendering
bar_pos = {}
for i, (is_phase, row_data) in enumerate(display_rows):
    if is_phase:
        continue
    name, _, s, e, _ = row_data
    off = (s - reference).days - start_day
    dur = (e - s).days
    bar_pos[name] = {
        "xs": origin_x + off * px_per_day,
        "xe": origin_x + (off + dur) * px_per_day,
        "yc": plot_top + plot_h - (i + 0.5) * row_h,
    }

custom = []

# SVG defs: arrowhead markers for standard and critical-path dependencies
custom.append(
    "<defs>"
    f'<marker id="arr_dep" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">'
    f'<polygon points="0 0,10 3.5,0 7" fill="{INK_SOFT}"/>'
    "</marker>"
    f'<marker id="arr_crit" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">'
    f'<polygon points="0 0,10 3.5,0 7" fill="{CRITICAL_COLOR}"/>'
    "</marker>"
    "</defs>"
)

# Alternating row backgrounds — theme-adaptive, ink-tinted
for i in range(num_rows):
    y_top = plot_top + plot_h - (i + 1) * row_h
    if display_rows[i][0]:
        custom.append(
            f'<rect x="{plot_left:.1f}" y="{y_top:.1f}" '
            f'width="{plot_w:.1f}" height="{row_h:.1f}" '
            f'fill="{INK}" opacity="0.07"/>'
        )
    elif i % 2 == 0:
        custom.append(
            f'<rect x="{plot_left:.1f}" y="{y_top:.1f}" '
            f'width="{plot_w:.1f}" height="{row_h:.1f}" '
            f'fill="{INK}" opacity="0.03"/>'
        )

# Diamond milestone markers at phase aggregate start/end
for i, (is_phase, row_data) in enumerate(display_rows):
    if not is_phase:
        continue
    cat = row_data
    ps, pe = phase_spans[cat]
    x_s = origin_x + ((ps - reference).days - start_day) * px_per_day
    x_e = origin_x + ((pe - reference).days - start_day) * px_per_day
    yc = plot_top + plot_h - (i + 0.5) * row_h
    color = cat_colors[cat]
    ds = 15
    for dx in [x_s, x_e]:
        custom.append(
            f'<polygon points="{dx:.1f},{yc - ds:.1f} {dx + ds:.1f},{yc:.1f} '
            f'{dx:.1f},{yc + ds:.1f} {dx - ds:.1f},{yc:.1f}" '
            f'fill="{color}" opacity="0.9"/>'
        )

# Dependency arrows — elbow connectors, critical path in Imprint matte red
for tid, deps in deps_of.items():
    if not deps:
        continue
    tgt = bar_pos[tid]
    for did in deps:
        src = bar_pos[did]
        x1, y1 = src["xe"], src["yc"]
        x2, y2 = tgt["xs"], tgt["yc"]
        mx = x1 + (x2 - x1) * 0.5
        # Keep the vertical leg out of bars on the rows it crosses: use the free column just before the target
        y_lo, y_hi = sorted((y1, y2))
        crossed = [b for b in bar_pos.values() if y_lo < b["yc"] < y_hi]
        if any(b["xs"] <= mx <= b["xe"] for b in crossed):
            clear_x = max([b["xe"] for b in crossed if b["xe"] <= x2] + [x1])
            mx = clear_x + (x2 - clear_x) * 0.25
        is_crit = tid in critical and did in critical
        if abs(y1 - y2) < 4:
            d = f"M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}"
        else:
            d = f"M{x1:.1f},{y1:.1f} L{mx:.1f},{y1:.1f} L{mx:.1f},{y2:.1f} L{x2:.1f},{y2:.1f}"
        if is_crit:
            color, sw, marker, op = CRITICAL_COLOR, "3.5", "url(#arr_crit)", "0.88"
        else:
            color, sw, marker, op = INK_SOFT, "3", "url(#arr_dep)", "0.75"
        custom.append(
            f'<path d="{d}" stroke="{color}" stroke-width="{sw}" fill="none" opacity="{op}" marker-end="{marker}"/>'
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
svg_out = svg_string.replace("</svg>", "\n".join(custom) + "\n</svg>")
svg_out = svg_out.replace(">No data<", "><")

cairosvg.svg2png(bytestring=svg_out.encode(), write_to=f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
