"""anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import math
import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per finger, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_FRETS = 4  # fret spaces drawn in every diagram
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}
OPEN_MIDI = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]
FLAT_SIGN = "♭"  # a chord named with a flat spells its notes with flats
OPEN_LABEL = "Open string (rings)"
MUTED_LABEL = "Not played"
NUT_PX = 7  # stroke width of the thick nut
CROSS = "M-1,-1L1,1M1,-1L-1,1"  # an X drawn as two strokes


def ink_on(hex_color):
    """Dark or light text, whichever reads better on the given fill."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    lum = sum(
        w * (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        for w, c in zip((0.2126, 0.7152, 0.0722), (r, g, b), strict=True)
    )
    return "#1A1A17" if (lum + 0.05) / 0.05 > 1.05 / (lum + 0.05) else "#FAF8F1"


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# Reference poster of the chords in the key of A, strings listed 6 (low E) to 1 (high E)
shapes = {
    "A": [(-1, None), (0, None), (2, 1), (2, 2), (2, 3), (0, None)],
    "D": [(-1, None), (-1, None), (0, None), (2, 1), (3, 3), (2, 2)],
    "E": [(0, None), (2, 2), (2, 3), (1, 1), (0, None), (0, None)],
    "F♯m": [(2, 1), (4, 3), (4, 4), (2, 1), (2, 1), (2, 1)],
    "Bm": [(-1, None), (2, 1), (4, 3), (4, 4), (3, 2), (2, 1)],
    "C♯m": [(-1, None), (4, 1), (6, 3), (6, 4), (5, 2), (4, 1)],
    "E7": [(0, None), (2, 2), (0, None), (1, 1), (0, None), (0, None)],
    "Dmaj7": [(-1, None), (-1, None), (0, None), (2, 1), (2, 2), (2, 3)],
}
df = pd.DataFrame(
    [
        {CHORD: chord, STRING: 6 - i, FRET: fret, FINGER: finger}
        for chord, frets in shapes.items()
        for i, (fret, finger) in enumerate(frets)
    ]
).astype({FINGER: "Int64"})

# Plot: reads only df and the constants above
chords = list(df[CHORD].dropna().unique())
n_strings = len(OPEN_MIDI)
n_cols = math.ceil(math.sqrt(2 * len(chords)))
n_rows = math.ceil(len(chords) / n_cols)
fret_h = 1.25  # height of one fret space, in string spacings
cell_w, cell_h = 8.6, 4.6 + N_FRETS * fret_h
top_off, grid_off = 1.15, 2.15  # open/muted row and top line, below the chord name

lines, dots, barres, marks, names, fret_labels, notes = [], [], [], [], [], [], []
for k, chord in enumerate(chords):
    rows = df[df[CHORD] == chord].dropna(subset=[STRING, FRET])
    x0 = (k % n_cols) * cell_w + 2.4
    y0 = (k // n_cols) * cell_h
    top = y0 + grid_off
    pressed = rows[rows[FRET] > 0]
    high = pressed[FRET].max() if len(pressed) else 0
    base = 1 if high <= N_FRETS else int(pressed[FRET].min())
    note_names = FLAT_NAMES if FLAT_SIGN in str(chord) else SHARP_NAMES

    names.append({"x": x0 + (n_strings - 1) / 2, "y": y0, "text": chord})
    for s in range(n_strings):
        lines.append({"x": x0 + s, "x2": x0 + s, "y": top, "y2": top + N_FRETS * fret_h, "w": 1.6, "nut": False})
    for f in range(N_FRETS + 1):
        lines.append(
            {
                "x": x0,
                "x2": x0 + n_strings - 1,
                "y": top + f * fret_h,
                "y2": top + f * fret_h,
                "w": NUT_PX if f == 0 and base == 1 else 1.6,
                "nut": f == 0 and base == 1,
            }
        )
    if base > 1:
        fret_labels.append({"x": x0 - 0.45, "y": top + 0.5 * fret_h, "text": f"{base} fr"})

    # A barre: one finger pressing several strings at the same fret
    fingered = pressed.dropna(subset=[FINGER])
    barre_keys = set()
    for (finger, fret), grp in fingered.groupby([FINGER, FRET]):
        if len(grp) > 1:
            barre_keys.add((finger, fret))
            y = top + (fret - base + 0.5) * fret_h
            barres.append(
                {
                    "x": x0 + n_strings - grp[STRING].max(),
                    "x2": x0 + n_strings - grp[STRING].min(),
                    "y": y,
                    "finger": int(finger),
                }
            )
            dots.append(
                {
                    "x": x0 + n_strings - (grp[STRING].max() + grp[STRING].min()) / 2,
                    "y": y,
                    "finger": int(finger),
                    "show": False,
                }
            )

    for _, row in rows.iterrows():
        x = x0 + n_strings - row[STRING]
        fret = row[FRET]
        if fret < 0:
            marks.append({"x": x, "y": y0 + top_off, "state": MUTED_LABEL})
            continue
        open_note = OPEN_MIDI.get(int(row[STRING]))
        if open_note is not None:
            midi = int(open_note + fret)
            notes.append({"x": x, "y": top + N_FRETS * fret_h + 0.75, "text": note_names[midi % 12]})
        if fret == 0:
            marks.append({"x": x, "y": y0 + top_off, "state": OPEN_LABEL})
        elif (row[FINGER], fret) not in barre_keys:
            finger = int(row[FINGER]) if pd.notna(row[FINGER]) else 0
            dots.append({"x": x, "y": top + (fret - base + 0.5) * fret_h, "finger": finger, "show": True})

lines, dots = pd.DataFrame(lines), pd.DataFrame(dots, columns=["x", "y", "finger", "show"])
barres = pd.DataFrame(barres, columns=["x", "x2", "y", "finger"])
marks, names, notes = pd.DataFrame(marks, columns=["x", "y", "state"]), pd.DataFrame(names), pd.DataFrame(notes)
fret_labels = pd.DataFrame(fret_labels, columns=["x", "y", "text"])

# Finger key: the same Imprint hue for the same finger everywhere; a dot without a finger number is plain ink
finger_ids = sorted(set(dots["finger"]) | set(barres["finger"]))
finger_fill = {f: IMPRINT_PALETTE[f - 1] if 0 < f <= len(IMPRINT_PALETTE) else INK for f in finger_ids}
finger_label = {f: f"{f} {FINGER_NAMES.get(f, '')}".strip() if f > 0 else "pressed" for f in finger_ids}
for table in (dots, barres):
    table["key"] = table["finger"].map(finger_label)
dots["num"] = dots["finger"].map(lambda f: str(f) if f > 0 else "")
dots["ink"] = dots["finger"].map(lambda f: ink_on(finger_fill[f]))

# Equal units on both axes: widen the shorter span so one string spacing is as long as one unit down the neck
view_w, view_h = 650, 405  # approximate view after the title and the key
x_span, y_span = n_cols * cell_w, n_rows * cell_h
unit = min(view_w / x_span, view_h / y_span)
x_dom = [-(view_w / unit - x_span) / 2, x_span + (view_w / unit - x_span) / 2]
y_dom = [-0.6 - (view_h / unit - y_span) / 2, y_span - 0.6 + (view_h / unit - y_span) / 2]
# The thick nut grows upward from the top line: its lower edge sits on the line
lines.loc[lines["nut"], ["y", "y2"]] -= NUT_PX / 2 / unit
dot_px = 0.72 * fret_h * unit
# Round caps grow past the rule's ends: pull them in so each end stays on its outer string
cap_inset = 0.35 * dot_px / unit
barres["x"] += cap_inset
barres["x2"] -= cap_inset
x_enc = alt.X("x:Q", scale=alt.Scale(domain=x_dom), axis=None)
y_enc = alt.Y("y:Q", scale=alt.Scale(domain=y_dom, reverse=True), axis=None)

finger_color = alt.Color(
    "key:N",
    title="Fingers",
    scale=alt.Scale(domain=[finger_label[f] for f in finger_ids], range=[finger_fill[f] for f in finger_ids]),
    legend=alt.Legend(orient="right", symbolType="circle", symbolSize=dot_px**2 * 0.6, offset=8),
)

grid = (
    alt.Chart(lines)
    .mark_rule(color=INK, strokeCap="butt")
    .encode(x=x_enc, x2="x2:Q", y=y_enc, y2="y2:Q", strokeWidth=alt.StrokeWidth("w:Q", scale=None))
)
barre_bar = (
    alt.Chart(barres)
    .mark_rule(strokeCap="round", strokeWidth=dot_px)
    .encode(x=x_enc, x2="x2:Q", y=y_enc, color=finger_color)
)
dot_marks = (
    alt.Chart(dots)
    .transform_filter("datum.show")
    .mark_circle(size=dot_px**2, opacity=1)
    .encode(x=x_enc, y=y_enc, color=finger_color)
)
finger_text = (
    alt.Chart(dots)
    .mark_text(fontSize=dot_px * 0.62, fontWeight="bold", baseline="middle")
    .encode(x=x_enc, y=y_enc, text="num:N", color=alt.Color("ink:N", scale=None))
)
state_marks = (
    alt.Chart(marks)
    .mark_point(filled=False, strokeWidth=1.8, size=(0.55 * unit) ** 2, opacity=1)
    .encode(
        x=x_enc,
        y=y_enc,
        shape=alt.Shape(
            "state:N",
            title="Above the strings",
            scale=alt.Scale(domain=[OPEN_LABEL, MUTED_LABEL], range=["circle", CROSS]),
            legend=alt.Legend(orient="right", symbolStrokeColor=INK, symbolStrokeWidth=1.8, symbolSize=110, offset=8),
        ),
        color=alt.value(INK),
    )
)
chord_names = (
    alt.Chart(names)
    .mark_text(fontSize=15, fontWeight="bold", color=INK, baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text:N")
)
fret_text = (
    alt.Chart(fret_labels)
    .mark_text(fontSize=11, color=INK_SOFT, align="right", baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text:N")
)
note_text = (
    alt.Chart(notes).mark_text(fontSize=10, color=INK_SOFT, baseline="middle").encode(x=x_enc, y=y_enc, text="text:N")
)

title = "guitar-chord-chart · python · altair · anyplot.ai"
chart = (
    alt.layer(grid, barre_bar, dot_marks, finger_text, state_marks, chord_names, fret_text, note_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            fontSize=round(16 * min(1.0, 67 / len(title))),
            subtitle="The letters below each diagram name the notes of its sounding strings",
            subtitleColor=INK_SOFT,
            subtitleFontSize=11,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, anchor="middle")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=10,
        cornerRadius=4,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
