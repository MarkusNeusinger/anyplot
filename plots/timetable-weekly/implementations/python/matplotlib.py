""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-22
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#F0EFE8"  # the two inks, chosen per block fill for contrast


def luminance(rgb):
    """Relative luminance (WCAG) of an RGB triple in 0..1."""
    rgb = np.asarray(rgb)
    lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
TITLE = "Event"  # role: title
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("week_program.csv")
events = [
    ("Monday", "09:00", "13:00", "Guided hike", "Outdoor"),
    ("Monday", "07:30", "08:30", "Morning yoga", "Wellness"),
    ("Monday", "09:30", "12:00", "Kids club", "Kids"),
    ("Monday", "16:00", "17:00", "Aqua fitness", "Wellness"),
    ("Monday", "19:00", "20:30", "Wine tasting", "Evening"),
    ("Tuesday", "07:00", "08:00", "Sunrise walk", "Outdoor"),
    ("Tuesday", "08:00", "09:00", "Pilates", "Wellness"),
    ("Tuesday", "10:00", "14:00", "Via ferrata", "Outdoor"),
    ("Tuesday", "14:30", "16:30", "Treasure hunt", "Kids"),
    ("Tuesday", "20:00", "22:00", "Alpine music night", "Evening"),
    ("Wednesday", "07:30", "08:30", "Morning yoga", "Wellness"),
    ("Wednesday", "09:30", "12:30", "E-bike tour", "Outdoor"),
    ("Wednesday", "10:00", "11:30", "Craft workshop", "Kids"),
    ("Wednesday", "17:00", "18:00", "Sauna ritual", "Wellness"),
    ("Wednesday", "21:00", "22:00", "Stargazing", "Evening"),
    ("Thursday", "08:30", "15:00", "Summit hike", "Outdoor"),
    ("Thursday", "10:00", "11:30", "Pony rides", "Kids"),
    ("Thursday", "11:30", "12:30", "Aqua fitness", "Wellness"),
    ("Thursday", "19:00", "21:00", "Cheese fondue", "Evening"),
    ("Friday", "07:30", "08:30", "Morning yoga", "Wellness"),
    ("Friday", "08:30", "16:00", "Glacier trek", "Outdoor"),
    ("Friday", "09:30", "12:00", "Kids club", "Kids"),
    ("Friday", "17:30", "18:15", "Stretch & breathe", "Wellness"),
    ("Friday", "19:30", "21:00", "Wine tasting", "Evening"),
    ("Saturday", "07:00", "08:00", "Sunrise walk", "Outdoor"),
    ("Saturday", "10:00", "12:00", "Treasure hunt", "Kids"),
    ("Saturday", "10:30", "11:30", "Pilates", "Wellness"),
    ("Saturday", "13:30", "16:30", "Lake paddling", "Outdoor"),
    ("Saturday", "20:00", "22:00", "Alpine music night", "Evening"),
    ("Sunday", "08:00", "09:00", "Morning yoga", "Wellness"),
    ("Sunday", "14:00", "15:30", "Craft workshop", "Kids"),
    ("Sunday", "16:00", "17:00", "Sauna ritual", "Wellness"),
]
df = pd.DataFrame(events, columns=[DAY, START, END, TITLE, CATEGORY])
df[[START, END]] = df[[START, END]].apply(pd.to_datetime, format="%H:%M")

# Plot: reads only df and the constants above; times may be datetimes or "HH:MM" text
times = df[[START, END]].apply(lambda col: pd.to_datetime(col.astype("string"), format="mixed", errors="coerce"))
blocks = df.assign(
    start_h=times[START].dt.hour + times[START].dt.minute / 60, end_h=times[END].dt.hour + times[END].dt.minute / 60
).dropna(subset=["start_h", "end_h", DAY])

listed = blocks[DAY].astype(str).unique().tolist()
days = [d for d in WEEKDAYS if d in listed] + [d for d in listed if d not in WEEKDAYS]
categories = blocks[CATEGORY].dropna().astype(str).unique().tolist()
colors = {c: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, c in enumerate(categories)}

# Side-by-side lanes: events that overlap (not merely touch) share their column
blocks = blocks.sort_values(["start_h", "end_h"], kind="stable")
blocks["lane"], blocks["lanes"] = 0, 1
for _, day_rows in blocks.groupby(DAY, sort=False):
    cluster, lane_ends, cluster_end = [], [], -np.inf
    for idx, row in day_rows.iterrows():
        if row["start_h"] >= cluster_end:
            blocks.loc[cluster, "lanes"] = len(lane_ends)
            cluster, lane_ends = [], []
        free = [i for i, end in enumerate(lane_ends) if end <= row["start_h"]]
        lane = free[0] if free else len(lane_ends)
        lane_ends[lane : lane + 1] = [row["end_h"]]
        blocks.loc[idx, "lane"] = lane
        cluster.append(idx)
        cluster_end = max(cluster_end, row["end_h"]) if len(cluster) > 1 else row["end_h"]
    blocks.loc[cluster, "lanes"] = len(lane_ends)

first_hour = int(np.floor(blocks["start_h"].min()))
last_hour = int(np.ceil(blocks["end_h"].max()))
col_width = 0.96
day_pos = {d: i for i, d in enumerate(days)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.075, right=0.985, top=0.855, bottom=0.105)

blocks["width"] = col_width / blocks["lanes"]
blocks["x"] = blocks[DAY].astype(str).map(day_pos) - col_width / 2 + (blocks["lane"] + 0.5) * blocks["width"]
bars = ax.bar(
    blocks["x"],
    blocks["end_h"] - blocks["start_h"],
    width=blocks["width"] - 0.02,
    bottom=blocks["start_h"],
    color=blocks[CATEGORY].astype(str).map(colors).fillna(INK_MUTED),
    edgecolor=PAGE_BG,
    linewidth=1.2,
    zorder=3,
)
ax.set_xlim(-0.5, len(days) - 0.5)
ax.set_ylim(last_hour, first_hour)

# Block labels: the largest size at which title and time range fit, else the title alone
renderer = fig.canvas.get_renderer()
pad_pt = 1.2
pad_px = pad_pt * fig.dpi / 72
for bar, (_, row) in zip(bars, blocks.iterrows(), strict=True):
    ink = DARK_TEXT if luminance(bar.get_facecolor()[:3]) > 0.18 else LIGHT_TEXT
    box = bar.get_window_extent(renderer)
    title_text = str(row[TITLE])
    span = f"{times.loc[row.name, START]:%H:%M}–{times.loc[row.name, END]:%H:%M}"
    label = ax.annotate(
        "",
        (bar.get_x(), row["start_h"]),
        xytext=(pad_pt, -pad_pt),
        textcoords="offset points",
        ha="left",
        va="top",
        color=ink,
        linespacing=1.0,
        zorder=4,
    )
    # Title and time range in bold, then the title alone; normal weight only as the last resort
    candidates = [(size, "bold", True) for size in (7.5, 7.0, 6.5)]
    candidates += [(size, "bold", False) for size in (7.5, 7.0, 6.5)] + [(6.5, "normal", False)]
    for size, weight, with_span in candidates:
        label.set_fontsize(size)
        label.set_fontweight(weight)
        fits = False
        for chars in range(len(title_text), 3, -1):
            name = textwrap.fill(title_text, width=chars, break_long_words=False)
            for span_text in (span, span.replace("–", "–\n")):
                label.set_text(f"{name}\n{span_text}" if with_span else name)
                ext = label.get_window_extent(renderer)
                fits = ext.width <= box.width - 2 * pad_px and ext.height <= box.height - pad_px
                if fits or not with_span:
                    break
            if fits:
                break
        if fits:
            break
    label.set_clip_path(bar)

# Style
hours = np.arange(first_hour, last_hour + 1)
ax.set_yticks(hours, [f"{h:02d}:00" for h in hours])
ax.yaxis.grid(True, color=INK, alpha=0.12, linewidth=0.7, zorder=0)
for boundary in np.arange(len(days) - 1) + 0.5:
    ax.axvline(boundary, color=INK, alpha=0.10, linewidth=0.7, zorder=1)

ax.xaxis.tick_top()
ax.set_xticks(range(len(days)), days)
ax.tick_params(axis="x", length=0, labelsize=9, labelcolor=INK, pad=4)
ax.tick_params(axis="y", length=0, labelsize=8, labelcolor=INK_SOFT)
ax.set_ylabel("Time of day", fontsize=10, color=INK)
for spine in ax.spines.values():
    spine.set_visible(False)

title = "Mountain Hotel Week Program · timetable-weekly · python · matplotlib · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_size, fontweight="normal", color=INK, y=0.965)

handles = [Patch(facecolor=colors[c], edgecolor="none", label=c) for c in categories]
leg = fig.legend(
    handles=handles,
    title=CATEGORY,
    loc="lower center",
    ncol=len(handles),
    fontsize=8,
    title_fontsize=8,
    frameon=True,
    bbox_to_anchor=(0.53, 0.0),
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.6)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
