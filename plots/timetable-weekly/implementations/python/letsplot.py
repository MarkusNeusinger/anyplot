""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-22
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_text,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_size_identity,
    scale_x_continuous,
    scale_y_reverse,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COLUMN_SPAN = 0.92  # share of a day column the blocks fill
LANE_GAP = 0.015  # gap between blocks standing side by side
TALL_BLOCK = 1.25  # hours a block needs to carry its time range as well
WRAP_CHARS = 16  # a full-width title longer than this breaks onto one line per word


def relative_luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB color."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
TITLE = "Event"  # role: title
CATEGORY = "Activity"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("stable_week.csv")
events = [
    ("Monday", "07:00", "08:00", "Morning feeding", "Horse care"),
    ("Monday", "09:00", "10:30", "Beginner lesson", "Riding lessons"),
    ("Monday", "10:00", "12:00", "Forest trail ride", "Trail rides"),
    ("Monday", "14:00", "15:30", "Pony club", "Pony club"),
    ("Monday", "19:00", "20:30", "Tack & tea talk", "Evening"),
    ("Tuesday", "07:00", "08:00", "Morning feeding", "Horse care"),
    ("Tuesday", "08:30", "10:00", "Dressage clinic", "Riding lessons"),
    ("Tuesday", "10:00", "11:00", "Grooming workshop", "Horse care"),
    ("Tuesday", "15:00", "16:30", "Pony games", "Pony club"),
    ("Tuesday", "15:30", "17:00", "Jumping lesson", "Riding lessons"),
    ("Wednesday", "09:00", "12:30", "Lake trail ride", "Trail rides"),
    ("Wednesday", "09:30", "11:00", "Lunge lesson", "Riding lessons"),
    ("Wednesday", "10:00", "11:30", "Pony club", "Pony club"),
    ("Wednesday", "18:30", "21:00", "Barn barbecue", "Evening"),
    ("Thursday", "07:00", "08:00", "Morning feeding", "Horse care"),
    ("Thursday", "10:00", "11:30", "Jumping lesson", "Riding lessons"),
    ("Thursday", "14:00", "15:00", "Hoof care demo", "Horse care"),
    ("Thursday", "16:00", "17:30", "Pony club", "Pony club"),
    ("Friday", "08:00", "09:30", "Dressage clinic", "Riding lessons"),
    ("Friday", "13:00", "16:00", "Valley trail ride", "Trail rides"),
    ("Friday", "14:00", "15:30", "Kids vaulting", "Pony club"),
    ("Friday", "19:30", "21:00", "Western night", "Evening"),
    ("Saturday", "07:00", "08:00", "Morning feeding", "Horse care"),
    ("Saturday", "09:00", "13:00", "Mountain trail ride", "Trail rides"),
    ("Saturday", "10:00", "11:00", "Lead-rein rides", "Pony club"),
    ("Saturday", "11:00", "12:00", "Pony grooming", "Pony club"),
    ("Saturday", "15:00", "16:30", "Show jumping", "Riding lessons"),
    ("Saturday", "20:00", "21:30", "Campfire stories", "Evening"),
    ("Sunday", "08:30", "10:00", "Family hack", "Trail rides"),
    ("Sunday", "10:30", "12:00", "Open stable tour", "Horse care"),
    ("Sunday", "14:00", "15:00", "Pony parade", "Pony club"),
]
df = pd.DataFrame(events, columns=[DAY, START, END, TITLE, CATEGORY])
df[START] = pd.to_datetime("2026-06-01 " + df[START])
df[END] = pd.to_datetime("2026-06-01 " + df[END])

# Plot: reads only df and the constants above
ev = df.copy()
start_t = pd.to_datetime(ev[START], format="mixed", errors="coerce")
end_t = pd.to_datetime(ev[END], format="mixed", errors="coerce")
ev["start_h"] = start_t.dt.hour + start_t.dt.minute / 60
ev["end_h"] = end_t.dt.hour + end_t.dt.minute / 60

# Days in calendar order; names outside the week keep the data's order after them
days = sorted(ev[DAY].dropna().unique(), key=lambda d: WEEKDAYS.index(d) if d in WEEKDAYS else len(WEEKDAYS))
ev["col"] = ev[DAY].map({d: i for i, d in enumerate(days)})
ev = ev.sort_values(["col", "start_h"], kind="stable")

# Overlap groups: a block opens a new group unless it starts before an earlier block of its day ends
prev_end = ev.groupby("col")["end_h"].transform(lambda s: s.cummax().shift())
ev["group"] = (~(ev["start_h"] < prev_end)).cumsum()

# Lanes inside each group: the first lane free at the block's start; touching blocks share a lane
ev["lane"] = 0
ev["lanes"] = 1
for _, grp in ev.groupby("group"):
    lane_ends = []
    for idx, s, e in zip(grp.index, grp["start_h"], grp["end_h"], strict=True):
        k = next((k for k, end in enumerate(lane_ends) if end <= s), len(lane_ends))
        if k == len(lane_ends):
            lane_ends.append(e)
        else:
            lane_ends[k] = e
        ev.loc[idx, "lane"] = k
    ev.loc[grp.index, "lanes"] = len(lane_ends)

width = COLUMN_SPAN / ev["lanes"]
ev["xmin"] = ev["col"] - COLUMN_SPAN / 2 + ev["lane"] * width + LANE_GAP / 2
ev["xmax"] = ev["xmin"] + width - LANE_GAP
ev["xmid"] = (ev["xmin"] + ev["xmax"]) / 2
ev["ymid"] = (ev["start_h"] + ev["end_h"]) / 2

# Block labels: wrapped title, plus the time range where the block is tall enough
categories = list(ev[CATEGORY].dropna().unique())
fills = dict(zip(categories, IMPRINT_PALETTE, strict=False))
narrow = (ev["lanes"] > 1).to_numpy()
wrapped = [
    str(t).replace(" ", "\n") if n or len(str(t)) > WRAP_CHARS else str(t)
    for t, n in zip(ev[TITLE], narrow, strict=True)
]
times = start_t[ev.index].dt.strftime("%H:%M") + np.where(narrow, "–\n", "–") + end_t[ev.index].dt.strftime("%H:%M")
ev["text_size"] = np.where(ev["lanes"] >= 3, 3.7, 4.4)
tall = (ev["end_h"] - ev["start_h"]) >= TALL_BLOCK * ev["lanes"].clip(upper=2)
ev["label"] = [f"{w}\n{t}" if is_tall else w for w, t, is_tall in zip(wrapped, times, tall, strict=True)]
ev["ink"] = [DARK_INK if relative_luminance(fills.get(c, INK)) > 0.2 else LIGHT_INK for c in ev[CATEGORY]]

first_hour = int(np.floor(np.nanmin(ev["start_h"])))
last_hour = int(np.ceil(np.nanmax(ev["end_h"])))
hours = list(range(first_hour, last_hour + 1))
dividers = pd.DataFrame({"x": [c - 0.5 for c in range(len(days) + 1)]})  # column edges, at least two

title = "Equestrian Centre Week · timetable-weekly · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

plot = (
    ggplot(ev)
    + geom_vline(aes(xintercept="x"), data=dividers, color=GRID, size=0.4)
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="start_h", ymax="end_h", fill=CATEGORY),
        color=PAGE_BG,
        size=0.6,
        tooltips="none",
    )
    + geom_text(aes(x="xmid", y="ymid", label="label", color="ink", size="text_size"), lineheight=1.05)
    + scale_fill_manual(values=IMPRINT_PALETTE, breaks=categories)
    + scale_color_identity()
    + scale_size_identity()
    + scale_x_continuous(
        breaks=list(range(len(days))), labels=list(days), limits=[-0.5, len(days) - 0.5], expand=[0, 0], position="top"
    )
    + scale_y_reverse(
        breaks=hours, labels=[f"{h:02d}:00" for h in hours], limits=[last_hour, first_hour], expand=[0, 0.15]
    )
    + labs(title=title, x="", y="Time of day", fill=CATEGORY)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.4),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_title_x=element_blank(),
        axis_title_y=element_text(color=INK, size=12),
        axis_text_x=element_text(color=INK, size=11, face="bold"),
        axis_text_y=element_text(color=INK_SOFT, size=10),
        plot_title=element_text(color=INK, size=title_size, face="bold"),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_title=element_text(color=INK, size=11),
        legend_text=element_text(color=INK_SOFT, size=10),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
