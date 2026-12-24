""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_STEPS = 40  # a recording step that leaves at most this many places on the line stacks per value
TARGET_BINS = 25  # otherwise the line is cut into about this many bins of equal width
DOT_NOUN = "repair report"
CANVAS_W, CANVAS_H = 800, 450
MARGIN = {"l": 170, "r": 40, "t": 80, "b": 60}

# Columns: set these to your table's column names
REPAIR_DAYS = "Time to repair a streetlight outage (days)"  # role: value
DISTRICT = "District"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("repairs.csv")
np.random.seed(42)
districts = {"Harbor Quarter": (34, 3.2, 1.6), "Old Town": (27, 4.5, 1.5), "Hillcrest Estates": (22, 2.6, 2.6)}
rows = []
for name, (n, shape, scale) in districts.items():
    days = np.clip(np.round(np.random.gamma(shape, scale, n)), 1, None)
    rows += [(name, d) for d in days]
rows.append(("Old Town", 26.0))  # a replacement pole had to be ordered from the supplier
df = pd.DataFrame(rows, columns=[DISTRICT, REPAIR_DAYS])

# Plot: reads only df and the constants above
data = df.dropna(subset=[REPAIR_DAYS, DISTRICT]).copy()
values = data[REPAIR_DAYS].astype(float).to_numpy()
lo, hi = float(values.min()), float(values.max())

# Bin width: the recording step when values repeat on a coarse grid, else a round 1-2-5 width
steps = np.diff(np.unique(values))
step = float(steps.min()) if len(steps) else 1.0
if (hi - lo) / step <= MAX_STEPS:
    width = step
    origin = lo - step / 2
    binned = False
else:
    raw = (hi - lo) / TARGET_BINS
    mag = 10 ** np.floor(np.log10(raw))
    width = float(min((m * mag for m in (1, 2, 5, 10) if m * mag >= raw), default=10 * mag))
    origin = np.floor(lo / width) * width
    binned = True

# A value on the border of two bins goes to the right one (floor)
bin_index = np.floor((values - origin) / width + 1e-9).astype(int)
data["dot bin"] = bin_index
data["dot center"] = origin + (bin_index + 0.5) * width
data["dot level"] = data.groupby([DISTRICT, "dot bin"], sort=False).cumcount()
groups = list(data[DISTRICT].drop_duplicates())
tallest = data.groupby(DISTRICT, sort=False)["dot level"].max().reindex(groups) + 1

# Pixel geometry: the y axis is measured in screen pixels so that the dots stay round and touch
plot_w = CANVAS_W - MARGIN["l"] - MARGIN["r"]
plot_h = CANVAS_H - MARGIN["t"] - MARGIN["b"]
x_min = origin - width
x_max = origin + (bin_index.max() + 2) * width
px_per_unit = plot_w / (x_max - x_min)
head_room = 1.4  # empty rows above each group's tallest stack
dot = min(width * px_per_unit, plot_h / float((tallest + head_room).sum()))
band = (tallest + head_room) * dot
baselines = (band[::-1].cumsum() - band[::-1]).iloc[::-1]  # first group on top

fig = go.Figure()
for i, name in enumerate(groups):
    rows_g = data[data[DISTRICT] == name]
    base = baselines[name]
    fig.add_shape(
        type="line", x0=x_min, x1=x_max, y0=base, y1=base, line={"color": INK_SOFT, "width": 1.2}, layer="below"
    )
    fig.add_trace(
        go.Scatter(
            x=rows_g["dot center"],
            y=base + (rows_g["dot level"] + 0.5) * dot,
            mode="markers",
            name=str(name),
            marker={
                "size": dot,
                "color": IMPRINT_PALETTE[i],
                "line": {"color": PAGE_BG, "width": max(dot * 0.08, 0.6)},
            },
            customdata=rows_g[[REPAIR_DAYS]].to_numpy(),
            hovertemplate=f"{name}<br>{REPAIR_DAYS}: %{{customdata[0]}}<extra></extra>",
        )
    )

counts = data.groupby(DISTRICT, sort=False).size()
group_labels = [f"{name} (n = {counts[name]})" for name in groups]

# Unit for the bin-width note, taken from the axis title's parentheses
unit_match = re.search(r"\(([^)]*)\)\s*$", REPAIR_DAYS)
unit = unit_match.group(1) if unit_match else ""
note = f"One dot is one {DOT_NOUN}"
if binned:
    note += f" · Bin width: {width:g} {unit}".rstrip()

# Ticks: a round 1-2-5 step for about 15 ticks over the line
span = x_max - x_min
raw_tick = span / 15
tick_mag = 10 ** np.floor(np.log10(raw_tick))
dtick = float(min((m * tick_mag for m in (1, 2, 5, 10) if m * tick_mag >= raw_tick), default=10 * tick_mag))
dtick = max(dtick, width) if not binned else dtick

title = "dot-stacked · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=CANVAS_W,
    height=CANVAS_H,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    title={"text": title, "font": {"size": round(16 * min(1.0, 67 / len(title))), "color": INK}, "x": 0.02},
    xaxis={
        "title": {"text": REPAIR_DAYS, "font": {"size": 12, "color": INK}},
        "range": [x_min, x_max],
        "dtick": dtick,
        "tick0": 0,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "fixedrange": True,
    },
    yaxis={
        "range": [-dot * 0.15, plot_h - dot * 0.15],
        "tickvals": list(baselines.to_numpy()),
        "ticktext": group_labels,
        "tickfont": {"size": 12, "color": INK},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "fixedrange": True,
    },
    annotations=[
        {
            "text": note,
            "xref": "paper",
            "yref": "paper",
            "x": 1.0,
            "y": 1.02,
            "xanchor": "right",
            "yanchor": "bottom",
            "showarrow": False,
            "font": {"size": 11, "color": INK_SOFT},
        }
    ],
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
