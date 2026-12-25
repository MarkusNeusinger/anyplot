""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: pygal 3.1.3 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-25
"""

import math
import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: finger n takes position n, in every diagram and in the key
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
N_FRETS = 4  # fret spaces per diagram
OPEN_MIDI = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]
FLAT_SIGN = "♭"  # a chord named with a flat spells its notes with flats
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}
OPEN_KEY, MUTE_KEY = "○  open string", "×  not played"


def ink_on(fill):
    """The theme ink that reads on a fill: light ink only on dark fills (luminance below 0.2)."""
    rgb = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return "#F0EFE8" if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] < 0.2 else "#1A1A17"


def finger_text(finger):
    """Hover text for a finger: its number and name."""
    return f"finger {int(finger)} ({FINGER_NAMES.get(int(finger), 'other')})"


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# A weekend practice sheet: open chords first, then two barre chords and C♯m up the neck
shapes = {
    "C": ([-1, 3, 2, 0, 1, 0], [None, 3, 2, None, 1, None]),
    "G": ([3, 2, 0, 0, 0, 3], [2, 1, None, None, None, 3]),
    "D": ([-1, -1, 0, 2, 3, 2], [None, None, None, 1, 3, 2]),
    "Am": ([-1, 0, 2, 2, 1, 0], [None, None, 2, 3, 1, None]),
    "Em": ([0, 2, 2, 0, 0, 0], [None, 2, 3, None, None, None]),
    "F": ([1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]),
    "B♭": ([-1, 1, 3, 3, 3, 1], [None, 1, 2, 3, 4, 1]),
    "C♯m": ([-1, 4, 6, 6, 5, 4], [None, 1, 3, 4, 2, 1]),
}
df = pd.DataFrame(
    [
        {CHORD: name, STRING: 6 - i, FRET: frets[i], FINGER: fingers[i]}
        for name, (frets, fingers) in shapes.items()
        for i in range(6)
    ]
)

# Plot: one grid of equal diagrams; x = string position, y = fret position, in diagram units
chords = list(dict.fromkeys(df[CHORD].dropna()))
strings = sorted(df[STRING].dropna().unique(), reverse=True)  # low E (6) leftmost
span = len(strings) - 1
n_rows = math.ceil(len(chords) / 4)
n_cols = math.ceil(len(chords) / n_rows)
left_pad = 1.7  # room for the "n fr" label left of each grid
cell_w = left_pad + span + 0.6
head, cell_h = 2.0, 2.0 + N_FRETS + 1.3  # name and open/mute row above the grid, note names below

grid_lines, nut_lines, cross_lines = [], [], []
dots, barres = {}, {}
open_marks, name_marks, note_marks, fret_marks = [], [], [], []

for k, chord in enumerate(chords):
    rows = df[(df[CHORD] == chord) & df[FRET].notna() & df[STRING].notna()]
    x0 = left_pad + (k % n_cols) * cell_w
    top = -(k // n_cols) * cell_h - head
    pressed = rows[rows[FRET] > 0]
    highest = pressed[FRET].max() if len(pressed) else 0
    base = 1 if highest <= N_FRETS else int(pressed[FRET].min())
    sx = {s: x0 + i for i, s in enumerate(strings)}

    # Strings and frets: string lines from the top line to the last fret line, frets from string 6 to 1
    for s in strings:
        grid_lines += [(sx[s], top), (sx[s], top - N_FRETS), None]
    for j in range(0 if base > 1 else 1, N_FRETS + 1):
        grid_lines += [(x0, top - j), (x0 + span, top - j), None]
    if base == 1:
        nut_lines += [(x0, top), (x0 + span, top), None]
    else:
        fret_marks.append({"value": (x0 - 0.75, top - 0.5), "label": f"{base} fr"})

    name_marks.append({"value": (x0 + span / 2, top + 1.35), "label": str(chord)})

    # Barres: one finger on several strings at the same fret, numbered once at its centre
    barre_keys = set()
    for (finger, fret), grp in pressed.dropna(subset=[FINGER]).groupby([FINGER, FRET]):
        if len(grp) > 1:
            barre_keys.add((int(finger), int(fret)))
            y = top - (fret - base + 0.5)
            ends = (sx[grp[STRING].max()], sx[grp[STRING].min()])
            barres.setdefault(int(finger), []).extend([(ends[0], y), (ends[1], y), None])
            tip = f"{chord} · strings {int(grp[STRING].max())}–{int(grp[STRING].min())} · fret {int(fret)} · {finger_text(finger)}"
            # the hover text reaches the whole bar: invisible-by-colour dots every quarter string, the number once
            steps = int(round((ends[1] - ends[0]) * 4))
            for t in range(steps + 1):
                point = {"value": (ends[0] + t / 4, y), "formatter": lambda _, tip=tip: tip}
                if t == steps // 2 and steps % 2 == 0:
                    point["label"] = str(int(finger))
                dots.setdefault(int(finger), []).append(point)

    spell = FLAT_NAMES if FLAT_SIGN in str(chord) else SHARP_NAMES
    for _, r in rows.iterrows():
        s, fret = r[STRING], int(r[FRET])
        if fret < 0:
            cross_lines += [(sx[s] - 0.17, top + 0.4), (sx[s] + 0.17, top + 0.74), None]
            cross_lines += [(sx[s] - 0.17, top + 0.74), (sx[s] + 0.17, top + 0.4), None]
            continue
        if s in OPEN_MIDI:
            midi = OPEN_MIDI[s] + fret
            note_marks.append({"value": (sx[s], top - N_FRETS - 0.55), "label": f"{spell[midi % 12]}{midi // 12 - 1}"})
        if fret == 0:
            open_marks.append({"value": (sx[s], top + 0.57)})
        elif pd.notna(r[FINGER]) and (int(r[FINGER]), fret) not in barre_keys:
            tip = f"{chord} · string {int(s)} · fret {fret} · {finger_text(r[FINGER])}"
            dots.setdefault(int(r[FINGER]), []).append(
                {
                    "value": (sx[s], top - (fret - base + 0.5)),
                    "label": str(int(r[FINGER])),
                    "formatter": lambda _, tip=tip: tip,
                }
            )

# Series: (title, values, line width or None for dots, dot size, color, text color); no title, no key entry
fingers = sorted(set(FINGER_NAMES) | set(dots))
finger_color = {f: IMPRINT_PALETTE[f - 1] if 1 <= f <= len(IMPRINT_PALETTE) else INK_MUTED for f in fingers}
series = [(None, grid_lines, 5, 0, INK, INK), (None, nut_lines, 18, 0, INK, INK)]
series += [(None, barres[f], 74, 0, finger_color[f], INK) for f in fingers if f in barres]
series += [
    (
        f"{f} {FINGER_NAMES[f]}" if f in FINGER_NAMES else None,
        dots.get(f, []),
        None,
        36,
        finger_color[f],
        ink_on(finger_color[f]),
    )
    for f in fingers
]
series += [
    (OPEN_KEY, open_marks, None, 19, INK, INK),
    (MUTE_KEY, cross_lines, 7, 0, INK, INK),
    (None, name_marks, None, 1, INK, INK),
    (None, note_marks, None, 1, INK_SOFT, INK_SOFT),
    (None, fret_marks, None, 1, INK_SOFT, INK_SOFT),
]
series = [s for s in series if s[1]]
index = {s[0]: i for i, s in enumerate(series) if s[0]}

# CSS: pygal prints values beside a point, so these rules centre them on it; its .reactive rule
# would also reset every line to width 1 and opacity 0.8
VALUE_FS, NAME_FS, SMALL_FS = 44, 64, 40
label_rules = [
    f".serie-{i} text.label{{text-anchor:middle;font-size:{fs}px !important;"
    f"font-weight:{'bold' if fs != SMALL_FS else 'normal'};"
    f"transform:translate(-{VALUE_FS}px,{-VALUE_FS * 0.833 + 0.36 * fs:.0f}px)}}"
    for i, s in enumerate(series)
    if s[3] >= 1 and s[1] is not open_marks
    for fs in [NAME_FS if s[1] is name_marks else SMALL_FS if s[3] == 1 else VALUE_FS]
]
line_rules = [
    f".serie-{i} .line{{stroke-width:{s[2]}px !important;stroke-opacity:1 !important;"
    f"stroke-linecap:{'butt' if s[1] is nut_lines else 'round'}}}"
    for i, s in enumerate(series)
    if s[2]
]
hidden_rules = [
    f".serie-{i} .dot{{fill:none !important;stroke:none !important}}" for i, s in enumerate(series) if s[3] == 1
]
key_rules = [
    f"#activate-serie-{index[key]} rect{{fill-opacity:0 !important;stroke-opacity:0 !important}}"
    for key in (OPEN_KEY, MUTE_KEY)
    if key in index
]
# printed numbers come from the labels; the value text (the hover text) stays out of the picture
# and the pointer reaches the dots through the text layer and never the key
value_rule = ".text-overlay text.value{display:none}"
pointer_rule = ".text-overlay, .legends, .legends *{pointer-events:none !important}"
open_rule = (
    f".serie-{index.get(OPEN_KEY, -1)} .dot{{fill:{PAGE_BG} !important;stroke:{INK} !important;"
    "stroke-width:7px !important}"
)
css_text = "\n".join([value_rule, pointer_rule, open_rule, *label_rules, *line_rules, *hidden_rules, *key_rules])

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(s[4] for s in series),
    value_colors=tuple(s[5] for s in series),
    title_font_size=56,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=46,
    value_font_size=VALUE_FS,
    value_label_font_size=NAME_FS,
    tooltip_font_size=36,
    opacity="1",
    opacity_hover="1",
)

title = "Weekend Practice Chord Sheet · guitar-chord-chart · python · pygal · anyplot.ai"
chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    css=["file://style.css", "file://graph.css", f"inline:{css_text}"],
    title=title,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, n_cols * cell_w),
    range=(-n_rows * cell_h, 0),
    allow_interruptions=True,
    print_values=True,
    print_labels=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=6,
    legend_box_size=40,
    margin=30,
    spacing=24,
)
for name, values, width, size, _, _ in series:
    chart.add(
        name, values, stroke=width is not None, show_dots=width is None, dots_size=max(size, 1), formatter=lambda _: ""
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
