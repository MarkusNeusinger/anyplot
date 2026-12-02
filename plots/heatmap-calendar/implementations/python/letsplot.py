"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-23
"""
# ruff: noqa: F405

import os
import shutil
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
ACTIVITY = "Activity"  # role: value
WEEK = "Week"  # role: extra
WEEKDAY = "Weekday"  # role: extra
DATE_TEXT = "Day"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
np.random.seed(42)
dates = pd.date_range(start="2024-01-01", end="2024-12-31", freq="D")

# Daily activity counts (like GitHub contributions) with a mild year-end ramp-up
values = []
for date in dates:
    seasonal_factor = 0.35 + 1.3 * (date.month - 1) / 11
    base = np.random.poisson(5 * seasonal_factor)
    if date.dayofweek >= 5:
        base = int(base * 0.4)
    if np.random.random() < 0.1:
        base = int(base * 3)
    if np.random.random() < 0.15:
        base = 0
    values.append(base)

df = pd.DataFrame({DATE: dates, ACTIVITY: values})

# Plot: reads only df and the constants above
df[WEEKDAY] = df[DATE].dt.day_of_week  # 0 = Monday
df[WEEK] = (df[DATE] - df[DATE].min()).dt.days // 7
df[DATE_TEXT] = df[DATE].dt.strftime("%b %d, %Y")

# Month labels sit at the week where each month's first day falls
month_start = df.groupby(df[DATE].dt.to_period("M"))[WEEK].min()
month_names = [period.strftime("%b") for period in month_start.index]

# Computed claims for the subtitle
month_means = df.groupby(df[DATE].dt.to_period("M"))[ACTIVITY].mean()
peak_month = month_means.idxmax().strftime("%b")
weekday_mean = df.loc[df[WEEKDAY] < 5, ACTIVITY].mean()
weekend_mean = df.loc[df[WEEKDAY] >= 5, ACTIVITY].mean()
weekend_drop_pct = round((1 - weekend_mean / weekday_mean) * 100)
year_label = " / ".join(str(y) for y in sorted(df[DATE].dt.year.unique()))

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    plot_title=element_text(color=INK, size=16, hjust=0.5),
    plot_subtitle=element_text(color=INK_SOFT, size=12, hjust=0.5),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=12),
)

plot = (
    ggplot(df, aes(x=WEEK, y=WEEKDAY, fill=ACTIVITY))
    + geom_tile(
        tooltips=layer_tooltips().line(f"@{DATE_TEXT}").line(f"{ACTIVITY}: @{ACTIVITY}"),
        color=PAGE_BG,
        size=0.8,
        width=0.9,
        height=0.9,
    )
    + scale_fill_gradientn(colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)])
    + scale_y_reverse(breaks=list(range(len(WEEKDAY_NAMES))), labels=WEEKDAY_NAMES)
    + scale_x_continuous(breaks=month_start.tolist(), labels=month_names, position="top")
    + labs(
        title="heatmap-calendar · python · letsplot · anyplot.ai",
        subtitle=f"Peak activity in {peak_month} · Weekends show ~{weekend_drop_pct}% less activity",
        x=f"Month ({year_label})",
        y="Day of week",
    )
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save as PNG and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")

# Clean up lets-plot-images directory if created
if os.path.exists("lets-plot-images"):
    shutil.rmtree("lets-plot-images")
