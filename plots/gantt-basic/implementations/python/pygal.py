"""anyplot.ai
gantt-basic: Basic Gantt Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-25
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per phase in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BAR_SHARE = 0.6  # share of a row taken by the bar; the rest is the gap between rows
PAD_DAYS = 6  # empty days on each side of the timeline

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
PHASE = "Phase"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("tasks.csv", parse_dates=[START, END])
df = pd.DataFrame(
    [
        ("Site Survey & Permits", "Site Works", "2026-03-02", "2026-03-27"),
        ("Excavation", "Site Works", "2026-03-23", "2026-04-17"),
        ("Footings & Slab", "Foundation", "2026-04-13", "2026-05-15"),
        ("Basement Walls", "Foundation", "2026-05-04", "2026-05-29"),
        ("Steel Frame Erection", "Structure", "2026-05-25", "2026-07-17"),
        ("Floor Decks & Concrete", "Structure", "2026-06-22", "2026-08-07"),
        ("Roofing", "Envelope", "2026-07-27", "2026-08-21"),
        ("Curtain Wall & Windows", "Envelope", "2026-08-03", "2026-09-25"),
        ("Mechanical & Electrical", "Interiors", "2026-08-24", "2026-10-30"),
        ("Drywall & Finishes", "Interiors", "2026-09-28", "2026-11-20"),
        ("Fit-out & Handover", "Interiors", "2026-11-09", "2026-12-11"),
    ],
    columns=[TASK, PHASE, START, END],
)
df[START] = pd.to_datetime(df[START])
df[END] = pd.to_datetime(df[END])

# Plot: reads only df and the constants above
phases = df[PHASE].drop_duplicates().tolist()
colors = {phase: IMPRINT_PALETTE[i] for i, phase in enumerate(phases)}
tasks = df.sort_values(START, kind="stable").reset_index(drop=True)

t0 = df[START].min() - pd.Timedelta(days=PAD_DAYS)
t1 = df[END].max() + pd.Timedelta(days=PAD_DAYS)
span_days = (t1 - t0).days

title = "Office Building Construction · gantt-basic · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=("transparent", *IMPRINT_PALETTE),  # first series is the invisible offset
    title_font_size=round(66 * 67 / len(title)),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    opacity="1",
)

chart = pygal.HorizontalStackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"Date ({df[START].min().year})",
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=36,
    print_values=False,
    show_y_guides=True,
    show_x_guides=False,
    rounded_bars=6,
    margin=40,
    spacing=40,
    range=(0, span_days),
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(-14px, 0); }",
        "inline:.axis.y text { transform: translate(0, 26px); }",
        "inline:.legends .legend:nth-child(1) { display: none; }",
        "inline:.axis.y .guides .line { stroke-dasharray: 8,6; }",
    ],
)
chart.x_labels = tasks[TASK].tolist()[::-1]  # pygal draws the first label at the bottom
# One tick per month start, placed at its day offset from the left edge of the axis
months = [m for m in pd.date_range(t0.to_period("M").to_timestamp(), t1, freq="MS") if m >= t0]
chart.y_labels = [{"value": (m - t0).days, "label": m.strftime("%b")} for m in months]

# A stacked bar per row: a transparent offset up to the start date, then the duration in the phase colour
chart.add("", [{"value": (start - t0).days, "color": "transparent"} for start in tasks[START][::-1]])
for phase in phases:
    chart.add(
        phase,
        [
            {
                "value": (end - start).days,
                "color": colors[phase],
                "label": f"{task}: {start:%b %d} - {end:%b %d} ({(end - start).days} days)",
            }
            if row_phase == phase
            else None
            for task, row_phase, start, end in zip(
                tasks[TASK][::-1], tasks[PHASE][::-1], tasks[START][::-1], tasks[END][::-1], strict=True
            )
        ],
    )

chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
