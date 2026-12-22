""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-22
"""

import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import seaborn.objects as so
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

THEME_STYLE = sns.axes_style(
    "ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "axes.grid": False,
    },
)
sns.set_theme(style=THEME_STYLE)

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COLUMN_FILL = 0.92  # share of a day column the blocks occupy, leaving a gutter between days
LABEL_SIZE = 8  # pt, preferred text size inside full-width blocks
NARROW_LABEL_SIZE = 7  # pt, preferred text size inside blocks that share their column
MIN_LABEL_SIZE = 6.5  # pt, smallest size a label shrinks to so it fits its block
CHAR_WIDTH = 0.56  # average character width as a share of the font size
LINE_HEIGHT = 1.2  # line spacing as a share of the font size
LABEL_PAD = 1.5  # pt, inset of the label from the block's top-left corner
BLOCK_EDGE = 1.2  # pt, page-colored outline that separates touching blocks
AXES_WIDTH_PT = 535  # approximate plot-area width, used to fit labels across a block
AXES_HEIGHT_PT = 251  # approximate plot-area height, used to fit labels down a block


def luminance(hex_color):
    """WCAG relative luminance of a colour."""
    channels = np.array(to_rgb(hex_color))
    linear = np.where(channels <= 0.03928, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4)
    return float(linear @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
TITLE = "Course"  # role: title
CATEGORY = "Course type"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("courses.csv")
schedule = [
    ("Monday", "07:00", "08:00", "Early swim", "Aquatics"),
    ("Monday", "09:00", "10:00", "Pilates", "Mind & Body"),
    ("Monday", "09:30", "10:30", "Aqua fit", "Aquatics"),
    ("Monday", "17:00", "18:00", "Kids swim", "Kids"),
    ("Monday", "18:00", "19:30", "Spin class", "Fitness"),
    ("Monday", "19:30", "20:30", "Yoga flow", "Mind & Body"),
    ("Tuesday", "07:30", "08:30", "Bootcamp", "Fitness"),
    ("Tuesday", "10:00", "11:30", "Back care", "Mind & Body"),
    ("Tuesday", "15:00", "16:30", "Junior climbing", "Kids"),
    ("Tuesday", "16:00", "17:00", "Swim lessons", "Aquatics"),
    ("Tuesday", "19:00", "20:00", "HIIT", "Fitness"),
    ("Wednesday", "07:00", "08:00", "Early swim", "Aquatics"),
    ("Wednesday", "12:00", "13:00", "Lunch circuit", "Fitness"),
    ("Wednesday", "17:30", "19:00", "Kids judo", "Kids"),
    ("Wednesday", "18:00", "19:00", "Aqua fit", "Aquatics"),
    ("Wednesday", "19:00", "20:30", "Yoga flow", "Mind & Body"),
    ("Thursday", "07:30", "08:30", "Bootcamp", "Fitness"),
    ("Thursday", "09:00", "10:30", "Pilates", "Mind & Body"),
    ("Thursday", "14:00", "15:00", "Toddler splash", "Kids"),
    ("Thursday", "18:00", "19:00", "Spin class", "Fitness"),
    ("Thursday", "18:00", "19:30", "Masters swim", "Aquatics"),
    ("Friday", "07:00", "08:00", "Early swim", "Aquatics"),
    ("Friday", "10:00", "11:00", "Back care", "Mind & Body"),
    ("Friday", "16:00", "17:30", "Junior climbing", "Kids"),
    ("Friday", "19:00", "20:00", "HIIT", "Fitness"),
    ("Saturday", "08:00", "09:30", "Trail run", "Fitness"),
    ("Saturday", "09:30", "10:30", "Family swim", "Kids"),
    ("Saturday", "10:00", "11:30", "Yoga flow", "Mind & Body"),
    ("Saturday", "15:00", "17:00", "Kids party", "Kids"),
    ("Sunday", "09:00", "10:00", "Aqua fit", "Aquatics"),
    ("Sunday", "10:30", "12:00", "Stretch & relax", "Mind & Body"),
    ("Sunday", "11:00", "12:00", "Family swim", "Kids"),
]
df = pd.DataFrame(schedule, columns=[DAY, START, END, TITLE, CATEGORY])
df[START] = pd.to_datetime(df[START], format="%H:%M")
df[END] = pd.to_datetime(df[END], format="%H:%M")

# Plot: reads only df and the constants above
blocks = df.dropna(subset=[DAY, START, END]).copy()
blocks["top"] = blocks[START].dt.hour + blocks[START].dt.minute / 60
blocks["bottom"] = blocks[END].dt.hour + blocks[END].dt.minute / 60
blocks[CATEGORY] = blocks[CATEGORY].fillna("Other")
seen_days = list(pd.unique(blocks[DAY]))
days = [d for d in WEEKDAYS if d in seen_days] + [d for d in seen_days if d not in WEEKDAYS]
blocks["day_pos"] = blocks[DAY].map({d: i for i, d in enumerate(days)})
blocks = blocks.sort_values(["day_pos", "top", "bottom"])

# Events that overlap in a day share its column in lanes; touching events keep the full width
blocks["lane"] = 0
blocks["lanes"] = 1
for _, day_events in blocks.groupby("day_pos"):
    cluster, lane_ends, cluster_end = [], [], -np.inf
    for idx, event in day_events.iterrows():
        if cluster and event["top"] >= cluster_end:
            blocks.loc[cluster, "lanes"] = len(lane_ends)
            cluster, lane_ends = [], []
        free = [i for i, end in enumerate(lane_ends) if end <= event["top"]]
        lane = free[0] if free else len(lane_ends)
        lane_ends[lane : lane + 1] = [event["bottom"]]
        blocks.loc[idx, "lane"] = lane
        cluster.append(idx)
        cluster_end = max(cluster_end, event["bottom"])
    blocks.loc[cluster, "lanes"] = len(lane_ends)

blocks["w"] = COLUMN_FILL / blocks["lanes"]
blocks["x"] = blocks["day_pos"] - COLUMN_FILL / 2 + (blocks["lane"] + 0.5) * blocks["w"]
blocks["left"] = blocks["x"] - blocks["w"] / 2

# Block labels: the title wrapped to the block width, plus the time range where the block is tall enough
first_hour = np.floor(blocks["top"].min())
last_hour = np.ceil(blocks["bottom"].max())
blocks["room_w"] = blocks["w"] * AXES_WIDTH_PT / len(days) - 2 * LABEL_PAD
blocks["room_h"] = (
    (blocks["bottom"] - blocks["top"]) * AXES_HEIGHT_PT / (last_hour - first_hour) - LABEL_PAD - BLOCK_EDGE / 2
)
blocks["preferred"] = np.where(blocks["lanes"] > 1, NARROW_LABEL_SIZE, LABEL_SIZE)
labels, sizes = [], []
for title, start, end, room_w, room_h, preferred in zip(
    blocks[TITLE], blocks[START], blocks[END], blocks["room_w"], blocks["room_h"], blocks["preferred"], strict=True
):
    # Largest size, from the preferred one down, at which the wrapped title fits inside the block
    for size in np.arange(preferred, MIN_LABEL_SIZE - 0.01, -0.5):
        chars = int(room_w / (CHAR_WIDTH * size))
        lines = textwrap.wrap(str(title), max(chars, 1), break_long_words=False)
        if max(map(len, lines)) <= chars and len(lines) * size * LINE_HEIGHT <= room_h:
            break
    time_range = f"{start:%H:%M}–{end:%H:%M}"
    if len(time_range) <= chars and (len(lines) + 1) * size * LINE_HEIGHT <= room_h:
        lines.append(time_range)
    labels.append("\n".join(lines))
    sizes.append(size)
blocks["label"] = labels
blocks["size"] = sizes

categories = list(pd.unique(blocks[CATEGORY]))
category_colors = dict(zip(categories, sns.color_palette(IMPRINT_PALETTE, len(categories)), strict=False))
on_dark = blocks[CATEGORY].map(lambda c: luminance(category_colors[c]) < 0.2)

timetable = so.Plot(blocks, x="x", y="bottom").add(
    so.Bar(alpha=1, edgecolor=PAGE_BG, edgewidth=BLOCK_EDGE),
    color=CATEGORY,
    baseline="top",
    # so.Bar widths are fractions of the smallest gap between x positions
    width=blocks["w"] / (np.diff(np.unique(blocks["x"])).min() if blocks["x"].nunique() > 1 else 1),
    legend=False,
)
# Each label takes the theme ink that contrasts more with its block's fill
for ink, mask in (("#1A1A17", ~on_dark), ("#F0EFE8", on_dark)):
    timetable = timetable.add(
        so.Text(color=ink, halign="left", valign="top", offset=LABEL_PAD),
        data=blocks[mask],
        x="left",
        y="top",
        text="label",
        fontsize="size",
    )

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
(
    timetable.scale(
        color=so.Nominal(category_colors, order=categories),
        baseline=None,
        width=None,
        fontsize=None,
        y=so.Continuous().tick(every=1).label(like=lambda h, _: f"{int(h):02d}:00"),
    )
    .limit(x=(-0.5, len(days) - 0.5), y=(last_hour, first_hour))
    .label(x="", y="")
    .theme(THEME_STYLE)
    .on(ax)
    .plot()
)

# Style: day headers along the top, hour lines across all columns
ax.set_xticks(range(len(days)), days)
ax.xaxis.tick_top()
ax.tick_params(axis="x", length=0, labelsize=9, colors=INK, pad=4)
ax.tick_params(axis="y", length=0, labelsize=8, colors=INK_SOFT)
for label in ax.get_xticklabels():
    label.set_fontweight("medium")
ax.set_axisbelow(True)
ax.yaxis.grid(True, color=INK, alpha=0.12, linewidth=0.6)
for boundary in np.arange(0.5, len(days) - 1):
    ax.axvline(boundary, color=INK, alpha=0.12, linewidth=0.6)
for side in ("top", "right", "bottom", "left"):
    ax.spines[side].set_visible(False)

ax.set_title("timetable-weekly · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=22)
ax.legend(
    handles=[Patch(facecolor=category_colors[c], edgecolor=PAGE_BG, label=c) for c in categories],
    title=CATEGORY,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.0),
    ncol=len(categories),
    fontsize=8,
    title_fontsize=8,
    frameon=False,
    borderaxespad=0.3,
    labelspacing=0.3,
    handlelength=1.4,
    labelcolor=INK_SOFT,
)

# Save
plt.tight_layout(pad=0.6)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
