""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import math
import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one colour per finger number, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}
N_STRINGS = 6  # a standard guitar
N_FRETS = 5  # fret spaces drawn in every diagram
FRET_GAP = 1.25  # height of one fret space; strings are 1 unit apart
DOT_R = 0.36  # dot radius, clear of the fret lines above and below


def label_ink(fill):
    """Dark or light ink, whichever contrasts more with the fill (WCAG relative luminance)."""
    lin = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in lin]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / 0.0602 > 0.910 / (lum + 0.05) else "#F0EFE8"  # inks' luminance 0.0102, 0.860


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# Chords of the invented song "Segfault Serenade", in the order they first appear;
# frets and fingers run from string 6 (low E) to string 1 (high E), -1 = not played
shapes = {
    "Am": ([-1, 0, 2, 2, 1, 0], [None, None, 2, 3, 1, None]),
    "C": ([-1, 3, 2, 0, 1, 0], [None, 3, 2, None, 1, None]),
    "G": ([3, 2, 0, 0, 0, 3], [2, 1, None, None, None, 3]),
    "D": ([-1, -1, 0, 2, 3, 2], [None, None, None, 1, 3, 2]),
    "Em": ([0, 2, 2, 0, 0, 0], [None, 2, 3, None, None, None]),
    "F": ([1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]),
    "B♭": ([-1, 1, 3, 3, 3, 1], [None, 1, 2, 3, 4, 1]),
    "C♯m": ([-1, 4, 6, 6, 5, 4], [None, 1, 3, 4, 2, 1]),
}
df = pd.DataFrame(
    [
        {CHORD: name, STRING: 6 - k, FRET: frets[k], FINGER: fingers[k]}
        for name, (frets, fingers) in shapes.items()
        for k in range(6)
    ]
).astype({FINGER: "Int64"})

# Plot: reads only df and the constants above
chords = list(df[CHORD].unique())
n_cols = math.ceil(math.sqrt(len(chords) * 1.6))
cell_w, cell_h = 7.5, N_FRETS * FRET_GAP + 3.6

dots, bars, opens, mutes, nuts, frets, strings, names, fret_marks = [], [], [], [], [], [], [], [], []
for idx, chord in enumerate(chords):
    rows = df[df[CHORD] == chord]
    x0 = (idx % n_cols) * cell_w  # x of string 6
    y_top = -(idx // n_cols) * cell_h  # y of the top line
    pressed = rows[rows[FRET] > 0]
    high = pressed[FRET].max() if len(pressed) else 0
    base = 1 if high <= N_FRETS else int(pressed[FRET].min())

    for k in range(N_FRETS + 1):
        line = nuts if (k == 0 and base == 1) else frets
        line.append(([x0, x0 + N_STRINGS - 1], [y_top - k * FRET_GAP] * 2))
    for s in range(N_STRINGS):
        strings.append(([x0 + s, x0 + s], [y_top, y_top - N_FRETS * FRET_GAP]))
    names.append({"x": x0 + (N_STRINGS - 1) / 2, "y": y_top + 1.25, "text": chord})
    if base > 1:
        fret_marks.append({"x": x0 - 0.45, "y": y_top - 0.5 * FRET_GAP, "text": f"{base} fr"})

    for _, row in rows.iterrows():
        x = x0 + N_STRINGS - row[STRING]
        if pd.isna(row[FRET]):
            continue
        if row[FRET] == 0:
            opens.append({"x": x, "y": y_top + 0.5})
        elif row[FRET] < 0:
            mutes.append({"x": x, "y": y_top + 0.5})

    for finger, group in pressed.dropna(subset=[FINGER]).groupby(FINGER):
        color = IMPRINT_PALETTE[int(finger) - 1] if finger in FINGER_NAMES else INK  # no finger 1-4: ink
        for fret_no, at_fret in group.groupby(FRET):
            y = y_top - (fret_no - base + 0.5) * FRET_GAP
            xs = sorted(x0 + N_STRINGS - at_fret[STRING])
            if len(xs) > 1:
                bars.append({"x": (xs[0] + xs[-1]) / 2, "y": y, "w": xs[-1] - xs[0], "x1": xs[0], "x2": xs[-1]})
                bars[-1].update(color=color, ink=label_ink(color), label=f"{finger:g}")
            else:
                dots.append({"x": xs[0], "y": y, "color": color, "ink": label_ink(color), "label": f"{finger:g}"})
    for _, row in pressed[pressed[FINGER].isna()].iterrows():
        y = y_top - (row[FRET] - base + 0.5) * FRET_GAP
        dots.append({"x": x0 + N_STRINGS - row[STRING], "y": y, "color": INK, "ink": PAGE_BG, "label": ""})

title = 'Chord Sheet for "Segfault Serenade" (an invented song) · guitar-chord-chart · python · bokeh · anyplot.ai'
p = figure(
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,
    match_aspect=True,
    min_border_bottom=60,
    min_border_left=80,
    min_border_top=110,
    min_border_right=60,
)
p.title.text_font_size = f"{max(34, round(50 * 67 / len(title)))}pt"
p.title.text_color = INK
p.title.align = "center"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.axis.visible = False
p.grid.visible = False

# Fretboard: thin fret lines, a thick nut, strings in the ink
p.multi_line([f[0] for f in frets], [f[1] for f in frets], line_color=INK, line_width=4)
if nuts:
    p.multi_line([f[0] for f in nuts], [f[1] for f in nuts], line_color=INK, line_width=16, line_cap="square")
p.multi_line([s[0] for s in strings], [s[1] for s in strings], line_color=INK, line_width=4)

# Barres: one bar with rounded ends from the first to the last string its finger presses
bar_src = ColumnDataSource(pd.DataFrame(bars, columns=["x", "y", "w", "x1", "x2", "color", "ink", "label"]))
p.rect(x="x", y="y", width="w", height=2 * DOT_R, color="color", source=bar_src)
p.circle(x="x1", y="y", radius=DOT_R, color="color", source=bar_src)
p.circle(x="x2", y="y", radius=DOT_R, color="color", source=bar_src)
p.text(
    x="x",
    y="y",
    text="label",
    text_color="ink",
    text_font_size="30pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
    source=bar_src,
)

# Finger dots: centred on the string, in the middle of the fret space
dot_src = ColumnDataSource(pd.DataFrame(dots, columns=["x", "y", "color", "ink", "label"]))
p.circle(x="x", y="y", radius=DOT_R, color="color", source=dot_src)
p.text(
    x="x",
    y="y",
    text="label",
    text_color="ink",
    text_font_size="30pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
    source=dot_src,
)

# Open and unplayed strings above the top line
open_r = p.scatter(
    x="x",
    y="y",
    source=ColumnDataSource(pd.DataFrame(opens, columns=["x", "y"])),
    marker="circle",
    size=40,
    fill_color=None,
    line_color=INK,
    line_width=5,
)
mute_r = p.scatter(
    x="x",
    y="y",
    source=ColumnDataSource(pd.DataFrame(mutes, columns=["x", "y"])),
    marker="x",
    size=40,
    line_color=INK,
    line_width=5,
)

# Chord names and starting-fret labels
p.text(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(pd.DataFrame(names, columns=["x", "y", "text"])),
    text_color=INK,
    text_font_size="46pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="bottom",
)
p.text(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(pd.DataFrame(fret_marks, columns=["x", "y", "text"])),
    text_color=INK_SOFT,
    text_font_size="32pt",
    text_align="right",
    text_baseline="middle",
)

# Key: the four fingers in their colours, then the two string symbols
key_items = []
for finger, name in FINGER_NAMES.items():
    swatch = p.scatter(x=[math.nan], y=[math.nan], marker="circle", size=40, color=IMPRINT_PALETTE[finger - 1])
    key_items.append(LegendItem(label=f"{finger}  {name} finger", renderers=[swatch]))
key_items.append(LegendItem(label="open string", renderers=[open_r]))
key_items.append(LegendItem(label="string not played", renderers=[mute_r]))
legend = Legend(items=key_items, title="Key", location="center")
legend.label_text_font_size = "34pt"
legend.title_text_font_size = "36pt"
legend.title_text_font_style = "bold"
legend.label_text_color = INK_SOFT
legend.title_text_color = INK
legend.glyph_height = 64
legend.glyph_width = 64
legend.label_standoff = 20
legend.spacing = 24
legend.padding = 36
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
legend.border_line_alpha = 0.4
p.add_layout(legend, "right")

# Save: interactive HTML, then a headless-Chrome screenshot as PNG
output_file(f"plot-{THEME}.html", title=title)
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
