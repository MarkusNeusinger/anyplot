""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os
from itertools import groupby
from operator import itemgetter

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: a present cell takes the brand green, a missing cell the amber caution anchor
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"
PRESENT_COLOR = IMPRINT_PALETTE[0]
MISSING_COLOR = ANYPLOT_AMBER

# Columns: set these to your table's column names
RECORD = "Record"  # role: record
VARIABLES = [
    "RA",
    "Dec",
    "V mag",
    "B−V",
    "Parallax",
    "Proper motion",
    "Radial velocity",
    "Teff",
    "[Fe/H]",
    "Period",
    "Obs. date",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("star_catalogue.csv")
# An invented catalogue of 200 variable-star candidates from a photometric survey
np.random.seed(42)
n_stars = 200
values = {
    "RA": np.random.uniform(0, 360, n_stars),
    "Dec": np.random.uniform(-60, 60, n_stars),
    "V mag": np.random.uniform(8, 16, n_stars),
    "B−V": np.random.normal(0.7, 0.3, n_stars),
    "Parallax": np.random.lognormal(0.5, 0.6, n_stars),
    "Proper motion": np.random.lognormal(2.0, 0.8, n_stars),
    "Radial velocity": np.random.normal(0, 40, n_stars),
    "Teff": np.random.normal(5600, 900, n_stars),
    "[Fe/H]": np.random.normal(-0.2, 0.3, n_stars),
    "Period": np.random.lognormal(1.0, 1.2, n_stars),
    "Obs. date": pd.date_range("2026-01-05", periods=n_stars, freq="13h"),
}
df = pd.DataFrame(values)
gap_rates = {
    "Dec": 0.01,
    "V mag": 0.03,
    "B−V": 0.06,
    "Parallax": 0.12,
    "Proper motion": 0.08,
    "Radial velocity": 0.05,
    "Teff": 0.06,
    "[Fe/H]": 0.10,
    "Period": 0.22,
    "Obs. date": 0.04,
}
for column, rate in gap_rates.items():
    df.loc[np.random.rand(n_stars) < rate, column] = np.nan
# The spectrograph was offline for 26 consecutive targets: no spectroscopic values
df.loc[120:145, ["Radial velocity", "Teff", "[Fe/H]"]] = np.nan
df.insert(0, RECORD, np.arange(1, n_stars + 1))

# Plot: reads only df and the constants above
present = df[VARIABLES].notna()
share = present.mean()
n_records = len(df)

title = "heatmap-missingness · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(PRESENT_COLOR, MISSING_COLOR),
    opacity="1",
    opacity_hover="0.75",
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=2.5,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title="Variable · share of present values",
    y_title=f"{RECORD} (table order)",
    x_label_rotation=-30,
    legend_box_size=40,
    truncate_legend=-1,
    show_x_guides=False,
    show_y_guides=False,
    spacing=24,
    margin=40,
    range=(0, n_records),
    truncate_label=-1,
    print_values=False,
)
chart.x_labels = [f"{name} · {share[name]:.1%}" for name in VARIABLES]
tick_step = max(1, round(n_records / 8 / 25) * 25)
chart.y_labels = [
    {"value": n_records - i - 0.5, "label": str(df[RECORD].iloc[i])} for i in range(0, n_records, tick_step)
]

# Each column is cut into runs of consecutive present or missing records, one stacked
# segment per run; stacking goes bottom to top, so the runs start from the last record
records = df[RECORD].to_numpy()[::-1]
runs = {name: [] for name in VARIABLES}
for name in VARIABLES:
    for is_present, group in groupby(zip(present[name].to_numpy()[::-1], records, strict=True), key=itemgetter(0)):
        cells = [record for _, record in group]
        runs[name].append((is_present, cells[-1], cells[0], len(cells)))

# Two named series carry the legend; the run segments are untitled series
chart.add("Present", [None] * len(VARIABLES))
chart.add("Missing (empty cell)", [None] * len(VARIABLES))
for k in range(max(len(column_runs) for column_runs in runs.values())):
    segments = []
    for name in VARIABLES:
        if k >= len(runs[name]):
            segments.append(None)
            continue
        is_present, first, last, length = runs[name][k]
        state = "present" if is_present else "missing"
        span = f"{RECORD} {first}" if length == 1 else f"{RECORD}s {first}–{last}"
        segments.append(
            {
                "value": length,
                "color": PRESENT_COLOR if is_present else MISSING_COLOR,
                "label": f"{name} · {span}: {state}",
            }
        )
    chart.add(None, segments)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
