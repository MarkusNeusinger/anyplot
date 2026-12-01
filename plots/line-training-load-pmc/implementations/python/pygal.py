"""anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Created: 2026-06-13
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution, outside the categorical pool
FRESH, FATIGUED = IMPRINT_PALETTE[2], IMPRINT_PALETTE[4]  # semantic: blue = fresh form, red = fatigued form

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "Fitness (CTL)"  # role: ctl
ATL = "Fatigue (ATL)"  # role: atl
TSB = "Form (TSB)"  # role: tsb

# Constants
CTL_DAYS = 42  # fitness time constant of the PMC
ATL_DAYS = 7  # fatigue time constant of the PMC

# Data: replace this block with your own table, for example df = pd.read_csv("training.csv")
np.random.seed(42)
n_days = 180
dates = pd.date_range("2024-01-01", periods=n_days, freq="D")

# Daily TSS: 3-week build + 1-week recovery pattern
tss = np.zeros(n_days)
for i in range(n_days):
    dow = dates[i].dayofweek  # 0=Mon, 6=Sun
    cycle = (i // 7) % 4  # 0-2 = build, 3 = recovery
    base = 55 + cycle * 12 if cycle < 3 else 35
    if dow == 0:  # Monday: rest / very easy
        tss[i] = max(0.0, np.random.normal(12, 6))
    elif dow == 5:  # Saturday: long session
        tss[i] = max(0.0, np.random.normal(base * 1.6, 14))
    elif dow == 6:  # Sunday: medium effort
        tss[i] = max(0.0, np.random.normal(base * 0.9, 10))
    else:  # Tue-Fri: quality / tempo
        tss[i] = max(0.0, np.random.normal(base * 0.75, 12))

# Two-week taper into the target race on day 155, which is a rest day
for i in range(140, 156):
    tss[i] *= max(0.12, 1.0 - (i - 140) / 18.0)
tss[155] = 0.0

# EWMA: CTL (fitness) and ATL (fatigue); TSB is previous-day CTL minus previous-day ATL
a_ctl = 1.0 - np.exp(-1.0 / CTL_DAYS)
a_atl = 1.0 - np.exp(-1.0 / ATL_DAYS)
ctl = np.zeros(n_days)
atl = np.zeros(n_days)
tsb = np.zeros(n_days)
ctl[0] = atl[0] = tss[0]
for i in range(1, n_days):
    ctl[i] = ctl[i - 1] + a_ctl * (tss[i] - ctl[i - 1])
    atl[i] = atl[i - 1] + a_atl * (tss[i] - atl[i - 1])
    tsb[i] = ctl[i - 1] - atl[i - 1]

df = pd.DataFrame({DATE: dates, TSS: tss, CTL: ctl, ATL: atl, TSB: tsb})

# Plot: reads only df and the constants above
n = len(df)

# Two-toned TSB: positive (fresh) and negative (fatigued) parts, each filled down to zero
tsb_pos = df[TSB].clip(lower=0).tolist()
tsb_neg = df[TSB].clip(upper=0).tolist()

# Peak form after the taper (the race), marked on the fitness line
peak_idx = int(df[TSB].idxmax())
peak_marker = [None] * n
peak_marker[peak_idx] = float(df[CTL].iloc[peak_idx])

# One label per day, only the month starts are shown (major labels)
x_labels = [d.strftime("%d %b") for d in df[DATE]]
x_major = [d.strftime("%d %b") for d in df[DATE] if d.day == 1]

# Axis range from the data: room under the lowest form, above the highest load line
y_low = float(np.floor(df[TSB].min() * 1.2 / 5) * 5)
y_high = float(np.ceil(df[[CTL, ATL]].to_numpy().max() * 1.2 / 5) * 5)

# Style
title = "line-training-load-pmc · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], FRESH, FATIGUED, IMPRINT_PALETTE[3], ANYPLOT_AMBER),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=3.0,
)

chart = pygal.Line(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"{DATE} ({df[DATE].dt.year.iloc[0]})",
    y_title="Training Load (TSS pts)",
    show_x_guides=False,
    show_y_guides=True,
    show_dots=False,
    fill=False,
    legend_at_bottom=True,
    truncate_label=-1,  # keep month labels whole
    range=(y_low, y_high),  # clips the highest daily TSS spikes so CTL/ATL dominate
)
chart.x_labels = x_labels
chart.x_labels_major = x_major
chart.show_minor_x_labels = False

# Series in color order
chart.add("TSB = 0", [0] * n, stroke_style={"width": 1.2, "dasharray": "6 4"})
chart.add(CTL, df[CTL].tolist(), stroke_style={"width": 5.5})
chart.add(ATL, df[ATL].tolist(), stroke_style={"width": 3.5})
chart.add("Form TSB (fresh)", tsb_pos, fill=True, stroke_style={"width": 1.5})
chart.add("Form TSB (fatigued)", tsb_neg, fill=True, stroke_style={"width": 1.5})
chart.add(TSS, df[TSS].tolist(), stroke=False, show_dots=True, dots_size=5)
chart.add("Peak Form ★", peak_marker, allow_interruptions=True, stroke=False, show_dots=True, dots_size=14)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
