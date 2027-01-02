""" anyplot.ai
stock-event-flags: Stock Chart with Event Flags
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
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

# Imprint palette: price takes position 1, event types follow in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
CLOSE = "Stock Price ($)"  # role: close
EVENT_DATE = "Event date"  # role: event_date
EVENT_TYPE = "Event type"  # role: event_type
EVENT_LABEL = "Event label"  # role: event_label

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
# One row per trading day; the event columns are filled on event days only.
np.random.seed(999)
trading_days = pd.bdate_range(start="2023-07-03", periods=200)
closes = 240.0 * np.cumprod(1 + np.random.normal(0.0004, 0.016, len(trading_days)))
event_rows = {
    "2023-07-27": ("earnings", "Q2 Beat"),
    "2023-08-17": ("dividend", "$0.22"),
    "2023-09-14": ("news", "Partnership"),
    "2023-10-26": ("earnings", "Q3 Miss"),
    "2023-11-16": ("dividend", "$0.24"),
    "2023-12-05": ("news", "FDA Approval"),
    "2024-01-25": ("earnings", "Q4 Beat"),
    "2024-02-15": ("dividend", "$0.26"),
    "2024-03-11": ("split", "2:1 Split"),
}
event_dates = pd.to_datetime(list(event_rows))
is_event = trading_days.isin(event_dates)
df = pd.DataFrame(
    {
        DATE: trading_days,
        CLOSE: closes,
        EVENT_DATE: pd.Series(trading_days.where(is_event), dtype="datetime64[ns]"),
        EVENT_TYPE: [event_rows.get(d.strftime("%Y-%m-%d"), (None, None))[0] for d in trading_days],
        EVENT_LABEL: [event_rows.get(d.strftime("%Y-%m-%d"), (None, None))[1] for d in trading_days],
    }
)

# Plot: reads only df and the constants above
events = df.dropna(subset=[EVENT_DATE])
event_types = list(dict.fromkeys(events[EVENT_TYPE]))
type_color = {t: IMPRINT_PALETTE[(1 + i) % len(IMPRINT_PALETTE)] for i, t in enumerate(event_types)}

# Flags alternate between two heights above the price, so neighbouring labels and connectors stay apart
low, high = df[CLOSE].min(), df[CLOSE].max()
span = high - low
flag_y = [high + span * (0.16 if i % 2 == 0 else 0.42) for i in range(len(events))]
label_lift = span * 0.14
flag_height = dict(zip(events[EVENT_DATE], flag_y, strict=True))

# Series colors cycle in order: price, then one series (flags + connectors) per event type
colors = [IMPRINT_PALETTE[0]] + [type_color[t] for t in event_types]
n_series = len(colors)

# Price ticks stop at the top of the price range; the space above holds only flags
tick_step = 20
y_ticks = list(range(int(np.ceil(low / tick_step) * tick_step), int(high // tick_step * tick_step) + 1, tick_step))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(colors),
    value_colors=(INK,) * n_series,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=46,
    value_label_font_size=46,
    stroke_width=3,
    opacity="1",
    opacity_hover="1",
)

# Ticks at the first trading day of each month
month_starts = df.groupby(df[DATE].dt.to_period("M"), sort=False)[DATE].min()

chart = pygal.DateTimeLine(
    width=3200,
    height=1800,
    style=custom_style,
    title="Tech Stock 2023 · stock-event-flags · python · pygal · anyplot.ai",
    x_title=DATE,
    y_title=CLOSE,
    x_labels=[d.to_pydatetime() for d in month_starts],
    x_value_formatter=lambda d: d.strftime("%b '%y"),
    x_label_rotation=0,
    y_labels=y_ticks,
    range=(low - span * 0.06, high + span * 0.58),
    show_x_guides=False,
    show_y_guides=True,
    stroke=True,
    fill=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    legend_box_size=36,
    dots_size=3,
    truncate_label=-1,
    truncate_legend=-1,
    margin=60,
    spacing=30,
    print_labels=True,
    allow_interruptions=True,
    css=[
        "file://style.css",
        "file://graph.css",
        # Flag labels: centered above their own dot
        "inline:.text-overlay text.label { text-anchor: middle; transform: translate(-46, 0); }",
    ],
)

# Main stock price line (first series, brand green)
chart.add(
    "Price", list(zip(df[DATE].dt.to_pydatetime(), df[CLOSE], strict=True)), show_dots=False, stroke_style={"width": 4}
)

# One series per event type: dashed connector from the close up to the flag, the flag dot carries label and hover
for kind in event_types:
    points = []
    for _, row in events[events[EVENT_TYPE] == kind].iterrows():
        when = row[DATE].to_pydatetime()
        hover = f"{row[EVENT_LABEL]}, {when.day} {when:%b %Y}, ${row[CLOSE]:.2f}"
        points.append({"value": (when, row[CLOSE]), "node": {"r": 9, "opacity": 0}, "formatter": lambda _, h=hover: h})
        flag = flag_height[row[EVENT_DATE]]
        points.append({"value": (when, flag), "formatter": lambda _, h=hover: h})
        points.append(None)
        # The label hangs on its own invisible point above the flag, so it prints centered above the dot
        points.append(
            {
                "value": (when, flag + label_lift),
                "label": row[EVENT_LABEL],
                "node": {"r": 1, "opacity": 0},
                "formatter": lambda _, h=hover: h,
            }
        )
        points.append(None)
    chart.add(
        kind.capitalize(),
        points,
        stroke=True,
        stroke_style={"width": 3, "dasharray": "6,4"},
        show_dots=True,
        dots_size=18,
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
