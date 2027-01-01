"""anyplot.ai
line-annotated-events: Annotated Line Plot with Event Markers
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
BRAND = "#009E73"  # position 1: the main series
EVENT_COLOR = "#954477"  # position 7: event markers and labels

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
LEVEL_BASE = 0.70  # lowest label level, as an axes fraction above the data band
LEVEL_STEP = 0.095  # vertical gap between stacked label levels, as an axes fraction
DATA_TOP = 0.62  # where the highest sales value sits on the axes, as a fraction
CLEARANCE_DAYS = 8  # a box counts as reaching a later event line this many days before its right edge
BOX_GAP_PT = 3  # offset of a label box from its own event line, in points

# Columns
DATE = "Date"  # role: date
SALES = "Daily Sales (Units)"  # role: value
EVENT_DATE = "Event Date"  # role: event_date
EVENT_LABEL = "Event"  # role: event_label

# Data
np.random.seed(42)
dates = pd.date_range("2024-01-01", periods=365, freq="D")
trend = np.linspace(100, 180, 365)
seasonality = 15 * np.sin(np.linspace(0, 4 * np.pi, 365))
noise = np.random.normal(0, 8, 365)
df = pd.DataFrame({DATE: dates, SALES: trend + seasonality + noise})
event_names = {
    "2024-02-14": "Valentine's Campaign",
    "2024-05-01": "Spring Sale",
    "2024-07-15": "Summer Launch",
    "2024-09-20": "Fall Promotion",
    "2024-11-29": "Black Friday",
}
df[EVENT_LABEL] = df[DATE].dt.strftime("%Y-%m-%d").map(event_names)
df[EVENT_DATE] = df[DATE].where(df[EVENT_LABEL].notna())

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

sns.lineplot(data=df, x=DATE, y=SALES, ax=ax, linewidth=1.8, color=BRAND)

events = df.dropna(subset=[EVENT_LABEL])

# Axes limits: data fills the lower part, label levels sit above it
y_low = df[SALES].min() - 10
ax.set_ylim(y_low, y_low + (df[SALES].max() - y_low) / DATA_TOP)
ax.set_xlim(df[DATE].min(), df[DATE].max() + pd.Timedelta(days=25))
ax.set_xlabel(DATE, fontsize=10)
ax.set_ylabel(SALES, fontsize=10)
ax.set_title("line-annotated-events · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.tick_params(axis="both", labelsize=8)
sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.8, color=INK)

# Legend in one row below the time axis
legend_elements = [
    Line2D([0], [0], color=BRAND, lw=1.8, label="Daily sales"),
    Line2D([0], [0], color=EVENT_COLOR, lw=1.2, linestyle="--", label="Event marker"),
]
ax.legend(
    handles=legend_elements,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.17),
    ncol=2,
    fontsize=8,
    frameon=True,
    fancybox=True,
)

# Event lines and label boxes; each line is later cut to the height of its own label
event_lines, labels = [], []
for event_date, label, sales in zip(events[EVENT_DATE], events[EVENT_LABEL], events[SALES], strict=True):
    event_lines.append(ax.axvline(x=event_date, color=EVENT_COLOR, linestyle="--", linewidth=1.2, alpha=0.85))
    labels.append(
        ax.annotate(
            label,
            xy=(event_date, LEVEL_BASE),
            xycoords=("data", "axes fraction"),
            xytext=(BOX_GAP_PT, 0),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            color="#FFFFFF",
            ha="left",
            va="center",
            bbox={"boxstyle": "round,pad=0.3", "facecolor": EVENT_COLOR, "edgecolor": "none"},
        )
    )
    ax.scatter(event_date, sales, color=EVENT_COLOR, s=45, zorder=5, edgecolor=INK, linewidth=1)

plt.tight_layout()
fig.canvas.draw()

# Label levels: a box must stand above the top end of every later event line it spans
to_data = ax.transData.inverted()
renderer = fig.canvas.get_renderer()
event_x = mdates.date2num(events[EVENT_DATE])
right_edge = [to_data.transform((lab.get_window_extent(renderer).x1, 0))[0] for lab in labels]
levels = [LEVEL_BASE] * len(labels)
for i in reversed(range(len(labels))):
    for j in range(i + 1, len(labels)):
        if event_x[j] <= right_edge[i] + CLEARANCE_DAYS:
            levels[i] = max(levels[i], levels[j] + LEVEL_STEP)
for line, lab, level in zip(event_lines, labels, levels, strict=True):
    lab.xy = (lab.xy[0], level)
    line.set_ydata([0, level])

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
