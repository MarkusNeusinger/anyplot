""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
ANYPLOT_MUTED = INK_MUTED  # semantic anchor for "other / rest"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#F0EFE8"  # the two inks a label on a colored block can take
OTHER = "Other"  # legend entry for categories past the palette's eighth
COLUMN_SHARE = 0.92  # share of a day's column that its blocks fill
TIME_LINE_MIN_HOURS = 0.9  # blocks at least this long also carry their time range
NARROW_TIME_MIN_HOURS = 2.0  # the same for blocks that share their column


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB color."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    rgb = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(rgb @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
EVENT = "Event"  # role: title
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("program.csv")
program = [
    ("Monday", "07:00", "08:00", "Sunrise yoga", "Wellness"),
    ("Monday", "09:00", "12:30", "Guided hike", "Outdoor"),
    ("Monday", "10:00", "11:30", "Craft club", "Kids"),
    ("Monday", "16:00", "17:00", "Sauna ritual", "Wellness"),
    ("Monday", "20:00", "21:30", "Alpine quiz", "Evening"),
    ("Tuesday", "07:30", "08:15", "Stretching", "Wellness"),
    ("Tuesday", "09:30", "13:00", "E-bike tour", "Outdoor"),
    ("Tuesday", "14:00", "15:30", "Treasure hunt", "Kids"),
    ("Tuesday", "15:30", "16:30", "Aroma massage", "Wellness"),
    ("Tuesday", "20:30", "22:00", "Zither concert", "Evening"),
    ("Wednesday", "07:00", "08:00", "Sunrise yoga", "Wellness"),
    ("Wednesday", "08:00", "15:00", "Summit climb", "Outdoor"),
    ("Wednesday", "10:30", "12:00", "Kids' cooking", "Kids"),
    ("Wednesday", "13:00", "14:30", "Pool games", "Kids"),
    ("Wednesday", "19:00", "20:30", "Wine tasting", "Evening"),
    ("Thursday", "09:00", "11:00", "Herb walk", "Outdoor"),
    ("Thursday", "09:30", "10:30", "Pilates", "Wellness"),
    ("Thursday", "14:00", "16:00", "Forest rangers", "Kids"),
    ("Thursday", "19:00", "21:00", "Cheese fondue", "Evening"),
    ("Friday", "07:00", "08:00", "Sunrise yoga", "Wellness"),
    ("Friday", "08:30", "12:30", "Via ferrata", "Outdoor"),
    ("Friday", "16:00", "17:00", "Sauna ritual", "Wellness"),
    ("Friday", "18:00", "19:00", "Kids' disco", "Kids"),
    ("Friday", "20:00", "22:00", "Folk music", "Evening"),
    ("Friday", "21:00", "22:00", "Night sky", "Outdoor"),
    ("Saturday", "08:00", "09:30", "Lake swim", "Outdoor"),
    ("Saturday", "10:00", "13:00", "Family hike", "Outdoor"),
    ("Saturday", "10:00", "11:30", "Climbing wall", "Kids"),
    ("Saturday", "15:00", "16:00", "Hot stones", "Wellness"),
    ("Saturday", "18:30", "21:00", "Barbecue evening", "Evening"),
    ("Sunday", "08:00", "09:00", "Meditation", "Wellness"),
    ("Sunday", "10:00", "11:30", "Brunch walk", "Outdoor"),
    ("Sunday", "15:00", "16:00", "Puppet theatre", "Kids"),
    ("Sunday", "19:00", "21:00", "Farewell dinner", "Evening"),
]
df = pd.DataFrame(program, columns=[DAY, START, END, EVENT, CATEGORY])
df[START] = pd.to_datetime(df[START], format="%H:%M")
df[END] = pd.to_datetime(df[END], format="%H:%M")

# Plot: reads only df and the constants above
start_time = pd.to_datetime(df[START], format="mixed", errors="coerce")
end_time = pd.to_datetime(df[END], format="mixed", errors="coerce")
start_h = start_time.dt.hour + start_time.dt.minute / 60
end_h = start_h + (end_time - start_time).dt.total_seconds() / 3600

# Days in calendar order; a day name outside the week keeps its place in the data
days = sorted(pd.unique(df[DAY].dropna()), key=lambda d: WEEKDAYS.index(d) if d in WEEKDAYS else len(WEEKDAYS))
day_pos = df[DAY].map({d: i for i, d in enumerate(days)})

# Side-by-side lanes: events that overlap in a day share its column, events that only touch do not
lane = pd.Series(0, index=df.index)
lane_count = pd.Series(1, index=df.index)
valid = start_h.notna() & end_h.notna() & day_pos.notna()
for _, day_rows in df[valid].groupby(DAY, sort=False):
    order = day_rows.index[np.argsort(start_h[day_rows.index].to_numpy(), kind="stable")]
    cluster, cluster_end, lane_ends = [], -np.inf, []
    for idx in order:
        if cluster and start_h[idx] >= cluster_end:
            lane_count[cluster] = len(lane_ends)
            cluster, cluster_end, lane_ends = [], -np.inf, []
        free = next((k for k, e in enumerate(lane_ends) if e <= start_h[idx]), len(lane_ends))
        if free == len(lane_ends):
            lane_ends.append(end_h[idx])
        else:
            lane_ends[free] = end_h[idx]
        lane[idx] = free
        cluster.append(idx)
        cluster_end = max(cluster_end, end_h[idx])
    lane_count[cluster] = len(lane_ends)

block_width = COLUMN_SHARE / lane_count
block_x = day_pos - COLUMN_SHARE / 2 + (lane + 0.5) * block_width
start_text = start_time.dt.strftime("%H:%M")
end_text = end_time.dt.strftime("%H:%M")
time_range = start_text + "–" + end_text
duration = end_h - start_h
wide_label = df[EVENT].astype(str).where(duration < TIME_LINE_MIN_HOURS, df[EVENT].astype(str) + "<br>" + time_range)
# Narrow side-by-side blocks stack the title word by word and need more height for the time range
narrow_title = df[EVENT].astype(str).str.replace(" ", "<br>", regex=False)
narrow_label = narrow_title.where(
    duration < NARROW_TIME_MIN_HOURS, narrow_title + "<br>" + start_text + "–<br>" + end_text
)
label = wide_label.where(lane_count == 1, narrow_label)

# One Imprint color per category; categories past the palette's eighth share the muted "Other" anchor
categories = list(pd.unique(df[CATEGORY].dropna()))
legend_group = df[CATEGORY].astype(object).where(df[CATEGORY].isin(categories[: len(IMPRINT_PALETTE)]), OTHER)
groups = list(pd.unique(legend_group.dropna()))
first_hour = np.floor(np.nanmin(start_h))
last_hour = np.ceil(np.nanmax(end_h))
hours = np.arange(first_hour, last_hour + 1)

fig = go.Figure()
for i, cat in enumerate(groups):
    rows = legend_group == cat
    color = ANYPLOT_MUTED if cat == OTHER else IMPRINT_PALETTE[i]
    ink = DARK_TEXT if luminance(color) > 0.18 else LIGHT_TEXT
    fig.add_trace(
        go.Bar(
            x=block_x[rows],
            y=(end_h - start_h)[rows],
            base=start_h[rows],
            width=block_width[rows],
            name=str(cat),
            marker=dict(color=color, line=dict(color=PAGE_BG, width=1.5), cornerradius=3),
            text=label[rows],
            textposition="inside",
            insidetextanchor="start",
            textangle=0,
            textfont=dict(size=9, color=ink),
            customdata=np.stack([df[EVENT][rows], df[DAY][rows], time_range[rows]], axis=-1),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}, %{customdata[2]}<extra>%{fullData.name}</extra>",
        )
    )

# Style
title = "Alpine Hotel Activity Week · timetable-weekly · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin=dict(l=62, r=16, t=64, b=52),
    title=dict(text=title, font=dict(size=round(16 * min(1, 67 / len(title))), color=INK), x=0.5, y=0.975),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(family="Inter, Helvetica, Arial, sans-serif", color=INK),
    barmode="overlay",
    bargap=0,
    uniformtext=dict(minsize=8, mode="show"),
    xaxis=dict(
        side="top",
        tickvals=list(range(len(days))),
        ticktext=[f"<b>{d}</b>" for d in days],
        tickfont=dict(size=11, color=INK),
        range=[-0.5, len(days) - 0.5],
        showgrid=False,
        zeroline=False,
        ticks="",
        minor=dict(tickvals=[i - 0.5 for i in range(1, len(days))], showgrid=True, gridcolor=GRID, gridwidth=1),
        fixedrange=True,
    ),
    yaxis=dict(
        title=dict(text="Time of day", font=dict(size=12, color=INK), standoff=8),
        range=[last_hour, first_hour],
        tickvals=hours,
        ticktext=[f"{int(h) % 24:02d}:00" for h in hours],
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        ticks="",
    ),
    legend=dict(
        title=dict(text=CATEGORY, font=dict(size=11, color=INK)),
        orientation="h",
        x=0.5,
        xanchor="center",
        y=-0.025,
        yanchor="top",
        bgcolor=PAGE_BG,
        font=dict(size=10, color=INK_SOFT),
        traceorder="normal",
    ),
    hoverlabel=dict(bgcolor=ELEVATED_BG, bordercolor=INK_SOFT, font=dict(color=INK)),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
