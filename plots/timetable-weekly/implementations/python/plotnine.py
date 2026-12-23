"""anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-22
"""

import os
import textwrap

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_rect,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_size_identity,
    scale_x_continuous,
    scale_y_reverse,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"  # text on a block takes whichever contrasts more with its fill
BLOCK_TEXT_PT = 7.5  # font size of the text inside full-width blocks
HALF_TEXT_PT = 7.0  # slightly smaller type inside side-by-side blocks, so their titles fit whole
GAP = 0.02  # share of a column left free between side-by-side blocks


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB colour."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    rgb = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(rgb @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
TITLE = "Event"  # role: title
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("programme.csv")
programme = [
    ("Monday", "07:00", "08:00", "Sunrise spin", "Fitness"),
    ("Monday", "08:00", "09:00", "Morning stretch", "Mind & Body"),
    ("Monday", "12:15", "13:00", "Lunch lap swim", "Aquatics"),
    ("Monday", "17:30", "19:00", "Boot camp", "Fitness"),
    ("Monday", "18:00", "19:30", "Aqua aerobics", "Aquatics"),
    ("Tuesday", "07:30", "08:30", "Pilates core", "Mind & Body"),
    ("Tuesday", "10:00", "11:30", "Toddler splash", "Kids"),
    ("Tuesday", "15:30", "17:00", "Climbing club", "Kids"),
    ("Tuesday", "16:00", "17:00", "Swim school", "Aquatics"),
    ("Tuesday", "19:00", "20:00", "HIIT circuit", "Fitness"),
    ("Wednesday", "06:30", "07:30", "Early lap swim", "Aquatics"),
    ("Wednesday", "09:00", "10:30", "Yoga flow", "Mind & Body"),
    ("Wednesday", "14:00", "15:30", "Kids gym", "Kids"),
    ("Wednesday", "18:00", "19:00", "Spin class", "Fitness"),
    ("Wednesday", "19:00", "20:30", "Deep-water run", "Aquatics"),
    ("Thursday", "07:00", "08:00", "Sunrise spin", "Fitness"),
    ("Thursday", "12:00", "13:00", "Lunch swim", "Aquatics"),
    ("Thursday", "17:00", "18:30", "Climbing club", "Kids"),
    ("Thursday", "18:00", "19:00", "Strength", "Fitness"),
    ("Thursday", "18:30", "20:00", "Pilates mat", "Mind & Body"),
    ("Thursday", "20:00", "21:00", "Meditation", "Mind & Body"),
    ("Friday", "08:00", "09:30", "Aqua aerobics", "Aquatics"),
    ("Friday", "16:00", "17:30", "Junior tennis", "Kids"),
    ("Friday", "18:00", "19:00", "Boot camp", "Fitness"),
    ("Friday", "19:30", "21:00", "Stretch & relax", "Mind & Body"),
    ("Saturday", "08:00", "09:30", "Park run club", "Fitness"),
    ("Saturday", "09:00", "10:00", "Swim school", "Aquatics"),
    ("Saturday", "10:00", "12:00", "Family splash", "Kids"),
    ("Saturday", "10:30", "11:30", "Yoga flow", "Mind & Body"),
    ("Saturday", "14:00", "16:00", "Climbing taster", "Kids"),
    ("Sunday", "09:00", "10:30", "Slow yoga", "Mind & Body"),
    ("Sunday", "10:00", "11:00", "Family splash", "Kids"),
    ("Sunday", "11:00", "12:30", "Mini athletics", "Kids"),
    ("Sunday", "17:00", "18:00", "Sound bath", "Mind & Body"),
]
df = pd.DataFrame(programme, columns=[DAY, START, END, TITLE, CATEGORY])
df[START] = pd.to_timedelta(df[START] + ":00")
df[END] = pd.to_timedelta(df[END] + ":00")


# Plot: reads only df and the constants above
def to_hours(times):
    """Hours after midnight from timedeltas, datetimes or "HH:MM" text."""
    if pd.api.types.is_timedelta64_dtype(times):
        return times.dt.total_seconds() / 3600
    stamps = pd.to_datetime(times.astype(str), format="mixed", errors="coerce")
    return stamps.dt.hour + stamps.dt.minute / 60


blocks = df.assign(_top=to_hours(df[START]), _bottom=to_hours(df[END]), _title=df[TITLE].astype("string").fillna(""))
blocks = blocks.dropna(subset=["_top", "_bottom", DAY])
minutes = (blocks[["_top", "_bottom"]] * 60).round().astype(int).to_numpy()
blocks["_range"] = [f"{a // 60:02d}:{a % 60:02d}–{b // 60:02d}:{b % 60:02d}" for a, b in minutes]

# Day columns in calendar order; names outside the week keep the data's order after it
days = blocks[DAY].astype(str).unique().tolist()
days = sorted(days, key=lambda d: (WEEKDAYS.index(d) if d in WEEKDAYS else len(WEEKDAYS), days.index(d)))
blocks[DAY] = pd.Categorical(blocks[DAY].astype(str), categories=days)

# Side-by-side lanes: events that overlap share a cluster and split its width; touching ones do not
blocks = blocks.sort_values([DAY, "_top", "_bottom"], kind="stable")
lane, lanes = pd.Series(0, index=blocks.index), pd.Series(1, index=blocks.index)
for _, day_blocks in blocks.groupby(DAY, observed=True, sort=False):
    cluster, lane_ends, cluster_end = [], [], -np.inf
    for idx, row in list(day_blocks.iterrows()) + [(None, None)]:
        if row is None or row["_top"] >= cluster_end:
            lanes[cluster] = len(lane_ends)
            cluster, lane_ends, cluster_end = [], [], -np.inf
            if row is None:
                break
        free = [i for i, e in enumerate(lane_ends) if e <= row["_top"]]
        lane[idx] = free[0] if free else len(lane_ends)
        if free:
            lane_ends[free[0]] = row["_bottom"]
        else:
            lane_ends.append(row["_bottom"])
        cluster.append(idx)
        cluster_end = max(cluster_end, row["_bottom"])

lane_width = 1 / lanes
blocks["_left"] = lane * lane_width + GAP / 2
blocks["_right"] = (lane + 1) * lane_width - GAP / 2

# Category colours, and the ink on each block that contrasts more with its fill
categories = df[CATEGORY].dropna().unique().tolist()
category_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(categories))]
fills = {category: category_colors[i] for i, category in enumerate(categories)}
ink_on = {}
for category in categories:
    fill_lum = luminance(fills[category])
    contrast = {
        ink: (max(luminance(ink), fill_lum) + 0.05) / (min(luminance(ink), fill_lum) + 0.05)
        for ink in (DARK_INK, LIGHT_INK)
    }
    ink_on[category] = max(contrast, key=contrast.get)
blocks["_ink"] = blocks[CATEGORY].map(ink_on).fillna(INK)

# Text inside each block: the title wrapped to the block's width, plus the time range where it fits
first_hour = int(np.floor(blocks["_top"].min()))
last_hour = int(np.ceil(blocks["_bottom"].max()))
pt_per_hour = 4.5 * 72 * 0.75 / (last_hour - first_hour)  # panel height in points over the hours shown
blocks["_size"] = np.where(lanes > 1, HALF_TEXT_PT, BLOCK_TEXT_PT)
columns_pt = 8 * 72 * 0.88 / len(days)  # width of one day column in points
labels = []
for _, row in blocks.iterrows():
    line_pt = row["_size"] * 1.05
    chars_per_column = columns_pt / (row["_size"] * 0.55)
    width_chars = max(4, int(chars_per_column * (row["_right"] - row["_left"] - 0.03)))
    title_lines = textwrap.wrap(row["_title"], width=width_chars, break_long_words=False) or [""]
    room_lines = max(1, int(((row["_bottom"] - row["_top"]) * pt_per_hour - 1) / line_pt))
    shown = title_lines[:room_lines]
    if len(shown) < len(title_lines) or len(shown[-1]) > width_chars:
        shown[-1] = shown[-1][: width_chars - 1].rstrip() + "…"
    elif room_lines > len(shown) and len(row["_range"]) <= width_chars:
        shown.append(row["_range"])
    elif room_lines >= len(shown) + 2:
        start_text, end_text = row["_range"].split("–")
        shown += [f"{start_text} –", end_text]
    labels.append("\n".join(shown))
blocks["_label"] = labels
blocks["_text_x"] = blocks["_left"] + 0.015
blocks["_text_y"] = blocks["_top"] + 0.06

hours = np.arange(first_hour, last_hour + 1)
title = "Sports Centre Week · timetable-weekly · python · plotnine · anyplot.ai"
title_size = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot(blocks)
    + geom_rect(aes(xmin="_left", xmax="_right", ymin="_top", ymax="_bottom", fill=CATEGORY), color=PAGE_BG, size=0.4)
    + geom_text(
        aes(x="_text_x", y="_text_y", label="_label", color="_ink", size="_size"), ha="left", va="top", lineheight=1.05
    )
    + facet_grid(cols=DAY)
    + scale_fill_manual(values=category_colors, limits=categories, name=CATEGORY)
    + scale_color_identity()
    + scale_size_identity()
    + scale_x_continuous(limits=(0, 1), expand=(0, 0))
    + scale_y_reverse(
        breaks=hours, labels=[f"{h:02d}:00" for h in hours], limits=(first_hour, last_hour), expand=(0, 0)
    )
    + guides(fill=guide_legend(nrow=1))
    + labs(title=title, x="", y="Time of day")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_spacing_x=0.006,
        axis_text_x=element_blank(),
        axis_ticks=element_blank(),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_title_y=element_text(size=10, color=INK),
        axis_title_x=element_blank(),
        strip_text=element_text(size=9, color=INK, weight="bold"),
        strip_background=element_rect(fill=PAGE_BG, color="none"),
        plot_title=element_text(size=title_size, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
