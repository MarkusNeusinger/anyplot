""" anyplot.ai
histogram-epidemic: Epidemic Curve (Epi Curve)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens (Imprint palette reference)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
ONSET_DATE = "Date of Symptom Onset"  # role: onset_date
CASE_COUNT = "New Cases (Daily)"  # role: case_count
CASE_TYPE = "Case classification"  # role: case_type
EVENT_LABEL = "Intervention"  # role: events

# Data: replace this block with your own table, for example df = pd.read_csv("cases.csv")
# Simulated respiratory outbreak with two waves (propagated transmission); one row per day and case type.
# The intervention column names the event on its date and is empty elsewhere.
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-15", periods=n_days, freq="D")
days = np.arange(n_days)
wave1 = 35 * np.exp(-0.5 * ((days - 20) / 7) ** 2)
wave2 = 50 * np.exp(-0.5 * ((days - 55) / 9) ** 2)
total_signal = wave1 + wave2 + 2 + 3 * np.random.rand(n_days)

confirmed_frac = np.clip(0.6 + 0.15 * np.sin(days / 15), 0.45, 0.75)
probable_frac = np.clip(0.25 + 0.05 * np.cos(days / 10), 0.15, 0.35)
suspect_frac = 1.0 - confirmed_frac - probable_frac

events = {10: "Cluster Identified", 28: "Contact Tracing", 42: "Quarantine Order", 62: "Vaccination Drive"}
event_by_day = [events.get(i) for i in range(n_days)]

df = pd.DataFrame(
    {
        ONSET_DATE: np.repeat(dates, 3),
        CASE_TYPE: ["Confirmed", "Probable", "Suspect"] * n_days,
        CASE_COUNT: np.round(np.column_stack([total_signal * f for f in (confirmed_frac, probable_frac, suspect_frac)]))
        .astype(int)
        .ravel(),
        EVENT_LABEL: np.repeat(event_by_day, 3),
    }
)

# Plot
table = df.pivot_table(index=ONSET_DATE, columns=CASE_TYPE, values=CASE_COUNT, sort=False)
day_totals = table.sum(axis=1)
n_bins = len(table)
event_rows = df.drop_duplicates(ONSET_DATE).reset_index(drop=True)[EVENT_LABEL]
intervention_idx = [i for i, label in enumerate(event_rows) if isinstance(label, str)]

# X-axis labels: one date per day, a major tick every week from the first day
date_labels = [d.strftime("%b %d") for d in table.index]
major_labels = date_labels[::7]

# Series with rich tooltip dicts for the interactive HTML
series = {name: [] for name in table.columns}
for i, day in enumerate(table.index):
    tip = f"{day.strftime('%b %d, %Y')} — {int(day_totals.iloc[i])} total cases"
    if i in intervention_idx:
        tip = f"{event_rows[i]}\n{tip}"
    for name in table.columns:
        count = table[name].iloc[i]
        series[name].append({"value": None if pd.isna(count) else int(count), "label": tip})

# Title font size scaled for length (formula: round(66 * 67 / len(title)))
title = "Epidemic Curve (Respiratory Outbreak) · histogram-epidemic · python · pygal · anyplot.ai"
title_font_size = round(66 * 67 / len(title))  # prevents overflow at 3200 px

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=2.5,
    opacity=0.92,
    opacity_hover=1.0,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=ONSET_DATE,
    y_title=CASE_COUNT,
    show_y_guides=True,
    show_x_guides=True,
    legend_at_bottom=True,
    legend_box_size=28,
    legend_at_bottom_columns=3,
    margin=60,
    margin_right=80,
    margin_bottom=110,
    spacing=0,
    truncate_legend=-1,
    truncate_label=-1,
    x_label_rotation=0,
    show_minor_x_labels=False,
    print_values=False,
    range=(0, int(day_totals.max() * 1.4)),  # headroom for the event names above the bars
    value_formatter=lambda x: f"{int(x):,}" if x else "",
)

chart.x_labels = date_labels
chart.x_labels_major = major_labels

for name in table.columns:
    chart.add(str(name), series[name])

# Event lines: dashed, in the text color, in front of the bars, each name above its line
svg = chart.render().decode("utf-8")
plot_tag = re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">', svg)
bar_rects = re.findall(
    r'<rect x="([\d.]+)" y="([\d.]+)" rx="0" ry="0" width="([\d.]+)" height="([\d.]+)"[^>]*class="rect reactive', svg
)
bar_x = [float(x) + float(w) / 2 for x, _, w, _ in bar_rects[:n_bins]]
plot_h = float(bar_rects[0][1]) + float(bar_rects[0][3])  # the x axis: bottom of the first series
overlay = ""
for i in intervention_idx:
    x = bar_x[i]
    overlay += (
        f'<line x1="{x:.1f}" y1="70" x2="{x:.1f}" y2="{plot_h:.1f}" stroke="{INK}" stroke-width="5" '
        f'stroke-dasharray="22 14" />'
        f'<text x="{x:.1f}" y="50" text-anchor="middle" fill="{INK}" font-size="40" '
        f'font-family="Consolas, Liberation Mono, Menlo, Courier, monospace">{event_rows[i]}</text>'
    )
marker = '<g transform="translate(%s, %s)" class="plot overlay">' % (plot_tag.group(1), plot_tag.group(2))
svg = svg.replace(
    marker, f'<g transform="translate({plot_tag.group(1)}, {plot_tag.group(2)})">{overlay}</g>' + marker, 1
)

# Move the legend down so the x-axis title stands clear of it
svg = re.sub(
    r'(<g transform="translate\()([\d.]+), ([\d.]+)(\)" class="legends")',
    lambda m: f"{m.group(1)}{m.group(2)}, {float(m.group(3)) + 45:.1f}{m.group(4)}",
    svg,
)

cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
