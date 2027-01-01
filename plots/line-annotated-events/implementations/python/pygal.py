"""anyplot.ai
line-annotated-events: Annotated Line Plot with Event Markers
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, the series line takes the first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date (2024)"  # role: date
LATENCY = "p95 latency (ms)"  # role: value
EVENT_DATE = "Deploy date"  # role: event_date
EVENT_LABEL = "Deploy"  # role: event_label

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv").
# One row per day; EVENT_LABEL is filled on the days a deploy happened and empty otherwise.
rng = np.random.default_rng(7)
dates = pd.date_range("2024-01-01", periods=300, freq="D")
deploy_days = {
    38: "v2.4 release",
    71: "CDN migration",
    92: "Cache rewrite",
    190: "DB index rollout",
    247: "v3.0 release",
}
level = np.full(len(dates), 340.0)
level[71:] -= 70  # the CDN migration shortens every request
level[92:190] += 30  # the cache rewrite regresses for a while, then
level[190:] -= 55  # the new database index fixes it
level[247:] += 45  # v3.0 adds heavier pages
weekly = 18 * np.sin(2 * np.pi * np.arange(len(dates)) / 7)
noise = np.convolve(rng.normal(0, 14, len(dates) + 4), np.ones(5) / 5, mode="valid")
labels = pd.Series([deploy_days.get(i) for i in range(len(dates))], dtype="object")
df = pd.DataFrame(
    {
        DATE: dates,
        LATENCY: (level + weekly + noise).round(1),
        EVENT_DATE: pd.Series(dates).where(labels.notna()),
        EVENT_LABEL: labels,
    }
)

# Plot: events are the rows with a label
events = df.dropna(subset=[EVENT_DATE]).sort_values(EVENT_DATE)
peak = df[LATENCY].max()
y_low = df[LATENCY].min() * 0.9

# Label layout, measured in canvas pixels and turned into latency units below
PLOT_W_PX, PLOT_H_PX = 2900, 1330  # the plotting area inside the 3200 x 1800 canvas
LABEL_PX = 40  # value font size
ROW_STEP_PX = 1.7 * LABEL_PX  # distance between label rows
GAP_PX = 1.5 * LABEL_PX  # clear space between the data peak and the lowest row
LABEL_START_PX = 20  # text starts this far right of its event line
days_per_px = (df[DATE].max() - df[DATE].min()).days / PLOT_W_PX
label_reach = [
    pd.Timedelta(days=(len(name) * 0.6 * LABEL_PX + LABEL_START_PX + LABEL_PX) * days_per_px)
    for name in events[EVENT_LABEL]
]

# Rows: a name stands above the top end of every later event line that starts under its text.
# Going from the last event to the first, each name sits one row above the highest such line.
when_list = events[EVENT_DATE].tolist()
rows = [0] * len(when_list)
for i in reversed(range(len(when_list))):
    for j in range(i + 1, len(when_list)):
        if when_list[j] < when_list[i] + label_reach[i]:
            rows[i] = max(rows[i], rows[j] + 1)

# The rows take the upper part of the plot; the data fills the rest
rows_px = GAP_PX + max(rows, default=0) * ROW_STEP_PX + 1.5 * LABEL_PX
ms_per_px = (peak - y_low) / (PLOT_H_PX - rows_px)
y_high = peak + rows_px * ms_per_px
row_base = peak + (GAP_PX + 0.5 * LABEL_PX) * ms_per_px
row_step = ROW_STEP_PX * ms_per_px
# Ticks and grid stop at the data, so no gridline runs behind a name
y_ticks = list(range(int(np.ceil(y_low / 50) * 50), int(peak) + 1, 50))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=60,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=40,
    value_font_size=LABEL_PX,
    value_colors=(INK,) * (len(events) + 1),
    stroke_width=3,
    stroke_opacity="1",
    opacity="1",
)

chart = pygal.DateTimeLine(
    width=3200,
    height=1800,
    style=custom_style,
    title="Web Latency Around Deploys · line-annotated-events · python · pygal · anyplot.ai",
    x_title=DATE,
    y_title=LATENCY,
    show_dots=False,
    print_values=True,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=28,
    show_x_guides=False,
    show_y_guides=True,
    margin=60,
    margin_bottom=40,
    range=(y_low, y_high),
    y_labels=y_ticks,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.text-overlay text.value { transform: translate(-20px, -38px); }",
        "inline:.series.serie-0 .line { stroke-width: 8px !important; }",
    ],
    x_label_rotation=0,
    x_value_formatter=lambda d: d.strftime("%b"),
    value_formatter=lambda v: f"{v:.0f}",
    truncate_legend=-1,
    dots_size=9,
    interpolate=None,
)

# Month ticks on the first of each month
chart.x_labels = [d.to_pydatetime() for d in pd.date_range(df[DATE].min(), df[DATE].max(), freq="MS")]

chart.add(
    "p95 latency",
    [(d.to_pydatetime(), v) for d, v in zip(df[DATE], df[LATENCY], strict=True)],
    stroke_style={"width": 8},
    print_values=False,
)

# Events: dashed vertical line from the axis floor up to its name, which stands right of the line's top end
for (_, row), level_row in zip(events.iterrows(), rows, strict=True):
    when = row[EVENT_DATE].to_pydatetime()
    label = row[EVENT_LABEL]
    top = row_base + level_row * row_step
    chart.add(
        label,
        [{"value": (when, y_low), "formatter": lambda v: ""}, {"value": (when, top), "label": label}],
        stroke_style={"width": 3, "dasharray": "22, 14"},
        show_dots=True,
        dots_size=10,
        print_values=True,
        formatter=lambda v, name=label: name,
    )

# Output
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
