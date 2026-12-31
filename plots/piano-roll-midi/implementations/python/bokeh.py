""" anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-31
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, LinearColorMapper, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored bars on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


VELOCITY_PALETTE = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Constants
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_KEY_CLASSES = {1, 3, 6, 8, 10}  # pitch classes of the black piano keys
BEATS_PER_MEASURE = 4
KEY_ROWS = (  # alternating piano-key row shading: (white-key row, black-key row)
    ("#FFFDF6", "#E5E1D8") if THEME == "light" else ("#262521", "#131310")
)

# Columns: set these to your table's column names
START = "Time (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch"  # role: pitch
VELOCITY = "Velocity (soft to loud)"  # role: velocity

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# A C major phrase: scale runs, an I-IV-V-I chord progression and a melodic resolution
notes = []

# Measure 1: ascending C major scale with crescendo
for i, pitch in enumerate([60, 62, 64, 65, 67, 69, 71, 72]):
    notes.append((i * 0.5, 0.45, pitch, 55 + i * 7))

# Measure 2: descending scale with decrescendo
for i, pitch in enumerate([72, 71, 69, 67, 65, 64, 62, 60]):
    notes.append((4.0 + i * 0.5, 0.45, pitch, 100 - i * 6))

# Measure 3 and the start of 4: block chords building to a fortissimo climax
notes += [
    (8.0, 1.0, 60, 85),
    (8.0, 1.0, 64, 80),
    (8.0, 1.0, 67, 75),
    (9.0, 1.0, 65, 95),
    (9.0, 1.0, 69, 90),
    (9.0, 1.0, 72, 85),
    (10.0, 1.0, 67, 120),
    (10.0, 1.0, 71, 118),
    (10.0, 1.0, 74, 115),
    (11.0, 2.0, 60, 100),
    (11.0, 2.0, 64, 95),
    (11.0, 2.0, 67, 90),
    (11.0, 2.0, 72, 85),
]

# Measure 4: melodic phrase resolving gently
notes += [
    (13.0, 0.5, 72, 95),
    (13.5, 0.25, 74, 80),
    (13.75, 0.25, 72, 75),
    (14.0, 0.5, 71, 85),
    (14.5, 0.5, 69, 80),
    (15.0, 1.0, 67, 65),
    (15.0, 1.0, 60, 60),
]

df = pd.DataFrame(notes, columns=[START, DURATION, PITCH, VELOCITY])

# Plot: reads only df and the constants above
X_MID = "x_mid"
NOTE = "note"
df[X_MID] = df[START] + df[DURATION] / 2
df = df.dropna(subset=[START, DURATION, PITCH, VELOCITY]).reset_index(drop=True)
df[NOTE] = [f"{NOTE_NAMES[int(p) % 12]}{int(p) // 12 - 1}" for p in df[PITCH]]

pitch_lo = int(df[PITCH].min()) - 1
pitch_hi = int(df[PITCH].max()) + 1
rows = np.arange(pitch_lo, pitch_hi + 1)
time_hi = math.ceil((df[START] + df[DURATION]).max())

# Background key rows: black-key rows darker (light) / deeper (dark) than white-key rows
ROW_FILL = "row_fill"
key_rows = pd.DataFrame(
    {
        PITCH: rows,
        ROW_FILL: [KEY_ROWS[1] if p % 12 in BLACK_KEY_CLASSES else KEY_ROWS[0] for p in rows],
        START: time_hi / 2,
        DURATION: time_hi + 1.0,
    }
)

color_mapper = LinearColorMapper(palette=VELOCITY_PALETTE, low=df[VELOCITY].min(), high=df[VELOCITY].max())

p = figure(
    width=3200,
    height=1800,
    title="piano-roll-midi · python · bokeh · anyplot.ai",
    x_axis_label=START,
    y_axis_label=PITCH,
    x_range=Range1d(-0.5, time_hi + 0.5),
    y_range=Range1d(pitch_lo - 0.5, pitch_hi + 0.5),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)

# Piano key rows sit beneath everything else
p.rect(
    x=START,
    y=PITCH,
    width=DURATION,
    height=1.0,
    source=ColumnDataSource(key_rows),
    fill_color=ROW_FILL,
    line_color=None,
    level="underlay",
)

# Beat grid lines, with stronger lines at the measure boundaries, drawn behind the notes
beats = np.arange(time_hi + 1)
is_measure = beats % BEATS_PER_MEASURE == 0
beat_grid = ColumnDataSource(
    {
        "beat": beats,
        "y0": np.full(len(beats), pitch_lo - 0.5),
        "y1": np.full(len(beats), pitch_hi + 0.5),
        "alpha": np.where(is_measure, 0.60, 0.30),
        "width": np.where(is_measure, 4, 2),
    }
)
p.segment(
    x0="beat",
    y0="y0",
    x1="beat",
    y1="y1",
    source=beat_grid,
    line_color=INK_SOFT,
    line_alpha="alpha",
    line_width="width",
    level="underlay",
)

# Notes: x = onset, width = duration, color = velocity
note_glyphs = p.rect(
    x=X_MID,
    y=PITCH,
    width=DURATION,
    height=0.82,
    source=ColumnDataSource(df),
    fill_color={"field": VELOCITY, "transform": color_mapper},
    line_color=PAGE_BG,
    line_width=2,
    line_alpha=0.9,
)

p.add_tools(
    HoverTool(
        renderers=[note_glyphs],
        tooltips=[
            ("Note", f"@{NOTE}"),
            (START, f"@{{{START}}}"),
            (DURATION, f"@{{{DURATION}}}"),
            ("Velocity", f"@{{{VELOCITY}}}"),
        ],
    )
)

p.add_layout(
    ColorBar(
        color_mapper=color_mapper,
        label_standoff=14,
        width=40,
        location=(0, 0),
        title=VELOCITY,
        title_text_font_size="34pt",
        title_text_color=INK,
        major_label_text_font_size="28pt",
        major_label_text_color=INK_SOFT,
        background_fill_color=PAGE_BG,
        border_line_color=None,
    ),
    "right",
)

# Style
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Y axis: a tick per pitch row, labeled with its note name; X axis: one tick per beat
p.yaxis.ticker = [int(r) for r in rows]
p.yaxis.major_label_overrides = {int(r): f"{NOTE_NAMES[r % 12]}{r // 12 - 1}" for r in rows}
p.xaxis.ticker = list(range(time_hi + 1))

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save: interactive HTML, then a headless Chrome screenshot pinned to the canvas size
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
