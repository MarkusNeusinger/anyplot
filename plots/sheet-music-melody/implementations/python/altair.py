""" anyplot.ai
sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Created: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1; the notation itself stays in ink, as printed music is

# Constants
TUNE = "London Bridge Is Falling Down"
ORIGIN = "Traditional, England"
KEY_FIFTHS = 3  # A major: three sharps (negative numbers are flats, 0 is C major)
KEY_NAME = "A major"
BEATS_PER_MEASURE = 4  # 4/4 time, counted in quarter notes
MEASURES_PER_STAFF = 4
LETTERS = "CDEFGAB"
SHARP_ORDER = ["F5", "C5", "G5", "D5", "A4", "E5", "B4"]  # usual treble-clef places
FLAT_ORDER = ["B4", "E5", "A4", "D5", "G4", "C5", "F4"]
LENGTH_NAMES = {4: "whole", 2: "half", 1: "quarter", 0.5: "eighth", 0.25: "sixteenth"}
SIGN_TEXT = {1: "♯", -1: "♭", 0: "♮"}


def staff_position(letter, octave):
    """Half line distances above the bottom line (E4 = 0), from letter and octave alone."""
    return LETTERS.index(letter) + 7 * octave - (2 + 7 * 4)


def ellipse_path(rx, ry, tilt_deg, clockwise=False, n=28):
    """SVG sub-path of a tilted ellipse in staff-space units (y down, as SVG draws)."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False) * (-1 if clockwise else 1)
    a = np.radians(tilt_deg)
    x = rx * np.cos(t) * np.cos(a) + ry * np.sin(t) * np.sin(a)
    y = -rx * np.cos(t) * np.sin(a) + ry * np.sin(t) * np.cos(a)
    return "M" + " L".join(f"{px:.3f} {py:.3f}" for px, py in zip(x, y, strict=True)) + " Z"


# Columns: set these to your table's column names
MEASURE = "Measure"  # role: measure
BEAT = "Beat"  # role: beat
PITCH = "Pitch"  # role: pitch
DURATION = "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df = pd.read_csv("melody.csv")
# "London Bridge Is Falling Down", moved to A major, two verses written out
verse = [
    (1, 1.0, "E5", 1.5),
    (1, 2.5, "F#5", 0.5),
    (1, 3.0, "E5", 1.0),
    (1, 4.0, "D5", 1.0),
    (2, 1.0, "C#5", 1.0),
    (2, 2.0, "D5", 1.0),
    (2, 3.0, "E5", 2.0),
    (3, 1.0, "B4", 1.0),
    (3, 2.0, "C#5", 1.0),
    (3, 3.0, "D5", 2.0),
    (4, 1.0, "C#5", 1.0),
    (4, 2.0, "D5", 1.0),
    (4, 3.0, "E5", 2.0),
    (5, 1.0, "E5", 1.5),
    (5, 2.5, "F#5", 0.5),
    (5, 3.0, "E5", 1.0),
    (5, 4.0, "D5", 1.0),
    (6, 1.0, "C#5", 1.0),
    (6, 2.0, "D5", 1.0),
    (6, 3.0, "E5", 2.0),
    (7, 1.0, "B4", 2.0),
    (7, 3.0, "E5", 2.0),
    (8, 1.0, "C#5", 1.0),
    (8, 2.0, "A4", 3.0),
]
rows = verse + [(m + 8, b, p, d) for m, b, p, d in verse]
df = pd.DataFrame(rows, columns=[MEASURE, BEAT, PITCH, DURATION])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LENGTH = "Length"
NOTE = "Note"

# Key signature: the alteration every letter carries, and where its signs stand
key_places = SHARP_ORDER[:KEY_FIFTHS] if KEY_FIFTHS >= 0 else FLAT_ORDER[:-KEY_FIFTHS]
key_sign = 1 if KEY_FIFTHS >= 0 else -1
key_alter = {place[0]: key_sign for place in key_places}

# Events: one row per note or rest, in beat order inside its measure
events = df.dropna(subset=[MEASURE, BEAT, DURATION]).copy()
events = events[events[DURATION] > 0]
events[MEASURE] = events[MEASURE].round().astype(int)
events = events.sort_values([MEASURE, BEAT], kind="stable").reset_index(drop=True)
parsed = events[PITCH].astype("string").str.strip().str.extract(r"^([A-Ga-g])([#b♯♭n♮]?)(-?\d+)$")
events["letter"] = parsed[0].str.upper()
events["alter"] = parsed[1].map({"#": 1, "♯": 1, "b": -1, "♭": -1, "n": 0, "♮": 0, "": 0})
events["octave"] = pd.to_numeric(parsed[2], errors="coerce")
events["is_rest"] = events["letter"].isna() | events["octave"].isna()
events["pos"] = [
    np.nan if rest else staff_position(letter, int(octave))
    for rest, letter, octave in zip(events["is_rest"], events["letter"], events["octave"], strict=True)
]

# Printed accidentals: only where a note differs from the key or from an earlier sign in its measure
printed = []
state = {}
current_measure = None
for measure, rest, letter, octave, alter in zip(
    events[MEASURE], events["is_rest"], events["letter"], events["octave"], events["alter"], strict=True
):
    if measure != current_measure:
        state, current_measure = {}, measure
    if rest:
        printed.append(None)
        continue
    held = state.get((letter, octave), key_alter.get(letter, 0))
    printed.append(SIGN_TEXT[int(alter)] if int(alter) != held else None)
    state[(letter, octave)] = int(alter)
events["sign"] = printed

# Lengths: dotted values are 1.5 times a power of two
base = events[DURATION] / 1.5
events["dotted"] = np.isclose(2 ** np.round(np.log2(base)), base)
events["plain"] = np.where(events["dotted"], base, events[DURATION])
events["plain"] = 2 ** np.round(np.log2(events["plain"]))
events[LENGTH] = [
    ("dotted " if dotted else "") + LENGTH_NAMES.get(plain, f"{plain:g}-beat") + (" rest" if rest else "")
    for dotted, plain, rest in zip(events["dotted"], events["plain"], events["is_rest"], strict=True)
]
events[NOTE] = [
    "rest" if rest else f"{letter}{ {1: '♯', -1: '♭'}.get(int(alter), '') }{int(octave)}"
    for rest, letter, alter, octave in zip(
        events["is_rest"], events["letter"], events["alter"].fillna(0), events["octave"].fillna(0), strict=True
    )
]

# Beams: an eighth on a whole beat and an eighth on the half beat after it, in one measure
events["beam"] = -1
eighth = np.isclose(events[DURATION], 0.5) & ~events["is_rest"]
for i in range(len(events) - 1):
    same_measure = events.at[i, MEASURE] == events.at[i + 1, MEASURE]
    on_beat = np.isclose(events.at[i, BEAT] % 1, 0)
    follows = np.isclose(events.at[i + 1, BEAT], events.at[i, BEAT] + 0.5)
    if eighth[i] and eighth[i + 1] and same_measure and on_beat and follows:
        events.loc[[i, i + 1], "beam"] = i

# Stem direction: up below the middle line; a beam pair follows its note farther from it
events["up"] = events["pos"] < 4
for _, pair in events[events["beam"] >= 0].groupby("beam"):
    offsets = pair["pos"] - 4
    far = offsets.abs().max()
    up = bool((offsets.loc[offsets.abs() == far] < 0).all())
    events.loc[pair.index, "up"] = up

# Layout in staff spaces: staff rows, header room, spacing by length but not in strict proportion
measures = sorted(events[MEASURE].unique())
n_staves = max(1, int(np.ceil(len(measures) / MEASURES_PER_STAFF)))
staff_of = {m: i // MEASURES_PER_STAFF for i, m in enumerate(measures)}
STAFF_GAP, TOP_ROOM, BOTTOM_ROOM = 5.2, 3.2, 2.0
y_units = TOP_ROOM + n_staves * 4 + (n_staves - 1) * STAFF_GAP + BOTTOM_ROOM
VIEW_W, VIEW_H = 780, 398  # the plotting area inside the 800x450 chart after padding and title
space_px = VIEW_H / y_units
x_units = VIEW_W / space_px
staff_left, staff_right = 0.4, x_units - 0.4
staff_bottom = {i: y_units - TOP_ROOM - 4 - i * (4 + STAFF_GAP) for i in range(n_staves)}
key_width = 1.0 * len(key_places) + (0.6 if key_places else 0)
header = {i: 3.6 + key_width + (2.6 if i == 0 else 0.6) for i in range(n_staves)}

events["staff"] = events[MEASURE].map(staff_of)
events["room"] = 2.0 + 2.6 * events[DURATION] ** 0.55 + np.where(events["dotted"], 0.6, 0)
events["pre"] = np.where(events["sign"].notna(), 1.3, 0.0)
natural = (events["room"] + events["pre"]).groupby(events[MEASURE]).sum() + 1.2

events["x"] = 0.0
measure_bounds = []
for staff, staff_measures in pd.Series(measures).groupby(pd.Series(measures).map(staff_of)):
    x0 = staff_left + header[staff]
    scale = (staff_right - x0) / natural[staff_measures].sum()
    for m in staff_measures:
        rows_m = events[events[MEASURE] == m]
        left = x0 + 1.0 * scale
        for idx in rows_m.index:
            left += events.at[idx, "pre"] * scale
            events.at[idx, "x"] = left + 0.6
            left += events.at[idx, "room"] * scale
        measure_bounds.append({MEASURE: m, "staff": staff, "x0": x0, "x1": x0 + natural[m] * scale})
        x0 += natural[m] * scale
bounds = pd.DataFrame(measure_bounds)
events["y"] = events["staff"].map(staff_bottom) + events["pos"] / 2
events["rest_y"] = events["staff"].map(staff_bottom) + 2
notes = events[~events["is_rest"]].copy()
rests = events[events["is_rest"]].copy()

# Staff lines, bar lines and ledger lines
staff_lines = pd.DataFrame(
    [
        {"x": staff_left, "x2": staff_right, "y": staff_bottom[i] + k, "w": 0.9}
        for i in range(n_staves)
        for k in range(5)
    ]
)
bar_rows = [
    {"x": r["x1"], "y": staff_bottom[r["staff"]], "y2": staff_bottom[r["staff"]] + 4} for _, r in bounds.iterrows()
]
bar_rows[-1]["x"] = bounds["x1"].iloc[-1] - 0.75  # the thin line of the final double bar
bar_lines = pd.DataFrame(bar_rows)
final_bar = pd.DataFrame(
    [
        {
            "x": bounds["x1"].iloc[-1] - 0.5,
            "x2": bounds["x1"].iloc[-1],
            "y": staff_bottom[bounds["staff"].iloc[-1]],
            "y2": staff_bottom[bounds["staff"].iloc[-1]] + 4,
        }
    ]
)
ledger_rows = []
for _, n in notes.iterrows():
    below = range(-2, int(n["pos"]) - 1, -2) if n["pos"] <= -2 else []
    above = range(10, int(n["pos"]) + 1, 2) if n["pos"] >= 10 else []
    for p in [*below, *above]:
        base_y = staff_bottom[n["staff"]]
        ledger_rows.append({"x": n["x"] - 1.05, "x2": n["x"] + 1.05, "y": base_y + p / 2, "w": 1.1})
ledgers = pd.DataFrame(ledger_rows, columns=["x", "x2", "y", "w"], dtype=float)

# Note heads: filled for quarter and eighth, hollow for half and whole (a ring drawn with opposite winding)
HEAD_PATHS = {
    "filled": ellipse_path(0.66, 0.42, 22),
    "hollow": ellipse_path(0.66, 0.42, 22) + " " + ellipse_path(0.52, 0.2, 35, clockwise=True),
    "whole": ellipse_path(0.8, 0.5, 8) + " " + ellipse_path(0.4, 0.3, -50, clockwise=True),
}
notes["head"] = np.select([notes[DURATION] >= 4, notes[DURATION] >= 2], ["whole", "hollow"], "filled")

# Stems: right side going up, left side going down, 3.5 spaces; beam pairs meet their beam
notes["sx"] = np.where(notes["up"], notes["x"] + 0.6, notes["x"] - 0.6)
notes["sy1"] = notes["y"] + np.where(notes["up"], 0.15, -0.15)
notes["sy2"] = notes["y"] + np.where(notes["up"], 3.5, -3.5)
stems = notes[notes[DURATION] < 4].copy()
beamed = stems[stems["beam"] >= 0]
beam_rows = []
for _, pair in beamed.groupby("beam"):
    up = bool(pair["up"].iloc[0])
    tip = pair["y"].max() + 3.5 if up else pair["y"].min() - 3.5
    side = 0.6 if up else -0.6
    stems.loc[pair.index, "sx"] = pair["x"] + side
    stems.loc[pair.index, "sy2"] = tip
    beam_rows.append(
        {"x": (pair["x"] + side).min(), "x2": (pair["x"] + side).max(), "y": tip - (0.25 if up else -0.25)}
    )
beams = pd.DataFrame(beam_rows, columns=["x", "x2", "y"], dtype=float)

# Flags on single eighths, always to the right of the stem
flagged = stems[(stems["plain"] <= 0.5) & (stems["beam"] < 0)].copy()
flagged["flag"] = np.where(flagged["up"], "up", "down")
FLAG_PATHS = {
    "up": "M0 0 C0.1 0.9 1.3 1.3 1.1 2.6 C1.05 1.8 0.6 1.4 0 1.15 Z",
    "down": "M0 0 C0.1 -0.9 1.3 -1.3 1.1 -2.6 C1.05 -1.8 0.6 -1.4 0 -1.15 Z",
}

# Dots: right of the head, in a space; a note on a line has its dot in the space above
notes["dot_y"] = notes["y"] + np.where(notes["pos"] % 2 == 0, 0.5, 0)
dots = notes[notes["dotted"]]

# Accidentals in the measure and the key signature, at the height of their note
ACCIDENTAL_PATHS = {
    "♯": "M-0.28 -1.2 L-0.16 -1.2 L-0.16 1.3 L-0.28 1.3 Z M0.16 -1.3 L0.28 -1.3 L0.28 1.2 L0.16 1.2 Z "
    "M-0.55 -0.2 L0.55 -0.55 L0.55 -0.25 L-0.55 0.1 Z M-0.55 0.55 L0.55 0.2 L0.55 0.5 L-0.55 0.85 Z",
    "♭": "M-0.32 -2.0 L-0.2 -2.0 L-0.2 0.0 C0.2 -0.55 0.75 -0.3 0.5 0.15 C0.3 0.5 -0.05 0.65 -0.32 0.8 Z "
    "M-0.2 0.5 C0.05 0.35 0.35 0.15 0.35 -0.05 C0.3 -0.3 0.0 -0.2 -0.2 0.15 Z",
    "♮": "M-0.3 -1.3 L-0.18 -1.3 L-0.18 0.55 L-0.3 0.55 Z M0.18 -0.55 L0.3 -0.55 L0.3 1.3 L0.18 1.3 Z "
    "M-0.3 -0.35 L0.3 -0.55 L0.3 -0.3 L-0.3 -0.1 Z M-0.3 0.3 L0.3 0.1 L0.3 0.35 L-0.3 0.55 Z",
}
signs = notes[notes["sign"].notna()].assign(sx=lambda t: t["x"] - 1.35, sign_y=lambda t: t["y"])
key_rows = [
    {
        "x": staff_left + 3.9 + 1.0 * k,
        "y": staff_bottom[i] + staff_position(place[0], int(place[1])) / 2,
        "sign": SIGN_TEXT[key_sign],
    }
    for i in range(n_staves)
    for k, place in enumerate(key_places)
]
key_signs = pd.DataFrame(key_rows, columns=["x", "y", "sign"])

# Rests: whole rest hangs from the fourth line, half rest sits on the middle line, shorter ones stand mid-staff
REST_PATHS = {
    "whole": "M-0.6 -1.0 L0.6 -1.0 L0.6 -0.5 L-0.6 -0.5 Z",
    "half": "M-0.6 -0.5 L0.6 -0.5 L0.6 0.0 L-0.6 0.0 Z",
    "quarter": "M-0.25 -1.5 L0.45 -0.6 C0.1 -0.3 0.0 0.0 0.35 0.5 L0.3 0.55 C-0.3 0.3 -0.2 0.9 0.15 1.5 "
    "C-0.5 1.1 -0.45 0.35 0.05 0.35 L-0.4 -0.2 C-0.05 -0.5 0.05 -0.8 -0.3 -1.45 Z",
    "eighth": "M0.55 -0.75 L0.67 -0.7 L0.05 1.3 L-0.08 1.3 Z M0.6 -0.72 C0.3 -0.25 -0.1 -0.35 -0.25 -0.45 "
    "A0.3 0.3 0 1 1 -0.25 -0.4 C0.0 -0.35 0.3 -0.35 0.55 -0.7 Z",
}
rests["rest"] = np.select(
    [rests["plain"] >= 4, rests["plain"] >= 2, rests["plain"] >= 1], ["whole", "half", "quarter"], "eighth"
)
rests["dot_y"] = rests["rest_y"] + 0.5
rest_dots = rests[rests["dotted"]]

# Treble clef: one smooth curve whose curl circles the G line, from above the top line to below the bottom line
CLEF = [
    (0.32, 1.25), (0.05, 1.6), (-0.4, 1.35), (-0.45, 0.7), (0.05, 0.2), (0.75, 0.3), (1.15, 0.95),
    (1.0, 1.75), (0.35, 2.35), (-0.3, 3.0), (-0.6, 3.9), (-0.35, 4.9), (0.2, 5.7), (0.5, 5.6),
    (0.55, 4.9), (0.3, 4.1), (0.15, 3.0), (0.3, 1.2), (0.45, -0.6), (0.3, -1.25), (-0.15, -1.35),
    (-0.4, -1.05),
]  # fmt: skip
clef = pd.DataFrame(
    [
        {"x": staff_left + 1.6 + cx, "y": staff_bottom[i] + cy, "staff": i, "order": k}
        for i in range(n_staves)
        for k, (cx, cy) in enumerate(CLEF)
    ]
)
clef_dot = pd.DataFrame([{"x": staff_left + 1.6 - 0.22, "y": staff_bottom[i] - 0.95} for i in range(n_staves)])

# Time signature on the first staff only, as two stacked numbers; measure numbers above each staff
time_x = staff_left + 3.6 + key_width + 1.1
time_sig = pd.DataFrame(
    [
        {"x": time_x, "y": staff_bottom[0] + 3, "t": str(BEATS_PER_MEASURE)},
        {"x": time_x, "y": staff_bottom[0] + 1, "t": "4"},
    ]
)
first_measures = bounds.groupby("staff").first().reset_index()
numbers = pd.DataFrame(
    {
        "x": staff_left + 0.1,
        "y": first_measures["staff"].map(staff_bottom) + 6.4,
        "t": first_measures[MEASURE].astype(str),
    }
)
origin = pd.DataFrame([{"x": staff_right, "y": staff_bottom[0] + 6.7, "t": f"{ORIGIN}  ·  {KEY_NAME}"}])

# Chart: one shared coordinate system in staff spaces, no axes
xs = alt.Scale(domain=[0, x_units], nice=False, zero=False)
ys = alt.Scale(domain=[0, y_units], nice=False, zero=False)
size = 4 * space_px**2  # custom symbol paths are drawn in staff-space units


def xy(x="x", y="y"):
    return {
        "x": alt.X(x, type="quantitative", scale=xs, axis=None),
        "y": alt.Y(y, type="quantitative", scale=ys, axis=None),
    }


note_tips = [
    alt.Tooltip(NOTE, type="nominal", title="Note"),
    alt.Tooltip(LENGTH, type="nominal", title="Length"),
    alt.Tooltip(DURATION.translate(ESCAPE), type="quantitative", title=DURATION, format="~g"),
    alt.Tooltip(MEASURE.translate(ESCAPE), type="quantitative", title=MEASURE),
    alt.Tooltip(BEAT.translate(ESCAPE), type="quantitative", title=BEAT, format="~g"),
]
rest_tips = note_tips[1:]
hover_cols = [NOTE, LENGTH, DURATION, MEASURE, BEAT]

layers = [
    alt.Chart(staff_lines).mark_rule(color=INK, strokeWidth=0.8).encode(**xy(), x2=alt.X2("x2")),
    alt.Chart(bar_lines).mark_rule(color=INK, strokeWidth=0.9).encode(**xy(), y2=alt.Y2("y2")),
    alt.Chart(final_bar).mark_rect(color=INK).encode(**xy(), x2=alt.X2("x2"), y2=alt.Y2("y2")),
    alt.Chart(ledgers).mark_rule(color=INK, strokeWidth=0.9).encode(**xy(), x2=alt.X2("x2")),
    alt.Chart(clef)
    .mark_line(color=INK, strokeWidth=space_px * 0.2, interpolate="catmull-rom", strokeCap="round")
    .encode(**xy(), detail="staff:N", order="order:Q"),
    alt.Chart(clef_dot).mark_circle(color=INK, opacity=1, size=(space_px * 0.55) ** 2).encode(**xy()),
    alt.Chart(key_signs)
    .mark_point(filled=True, color=INK, opacity=1, strokeWidth=0, size=size)
    .encode(
        **xy(),
        shape=alt.Shape(
            "sign:N", scale=alt.Scale(domain=list(ACCIDENTAL_PATHS), range=list(ACCIDENTAL_PATHS.values())), legend=None
        ),
    ),
    alt.Chart(time_sig)
    .mark_text(
        color=INK, fontSize=space_px * 2.7, fontWeight="bold", font="serif", baseline="middle", dy=space_px * 0.1
    )
    .encode(**xy(), text="t:N"),
    alt.Chart(numbers)
    .mark_text(color=INK_MUTED, fontSize=9, align="left", baseline="bottom")
    .encode(**xy(), text="t:N"),
    alt.Chart(origin)
    .mark_text(color=INK_SOFT, fontSize=10, fontStyle="italic", align="right", baseline="bottom")
    .encode(**xy(), text="t:N"),
    alt.Chart(stems[["sx", "sy1", "sy2"]])
    .mark_rule(color=INK, strokeWidth=space_px * 0.12)
    .encode(**xy("sx", "sy1"), y2=alt.Y2("sy2")),
    alt.Chart(beams).mark_rule(color=INK, strokeWidth=space_px * 0.5, strokeCap="butt").encode(**xy(), x2=alt.X2("x2")),
    alt.Chart(flagged[["sx", "sy2", "flag"]])
    .mark_point(filled=True, color=INK, opacity=1, strokeWidth=0, size=size)
    .encode(
        **xy("sx", "sy2"),
        shape=alt.Shape(
            "flag:N", scale=alt.Scale(domain=list(FLAG_PATHS), range=list(FLAG_PATHS.values())), legend=None
        ),
    ),
    alt.Chart(signs[["sx", "sign_y", "sign"]])
    .mark_point(filled=True, color=INK, opacity=1, strokeWidth=0, size=size)
    .encode(
        **xy("sx", "sign_y"),
        shape=alt.Shape(
            "sign:N", scale=alt.Scale(domain=list(ACCIDENTAL_PATHS), range=list(ACCIDENTAL_PATHS.values())), legend=None
        ),
    ),
    alt.Chart(dots[["x", "dot_y"]].assign(x=lambda t: t["x"] + 1.05))
    .mark_circle(color=INK, opacity=1, size=(space_px * 0.42) ** 2)
    .encode(**xy("x", "dot_y")),
    alt.Chart(rest_dots[["x", "dot_y"]].assign(x=lambda t: t["x"] + 1.0))
    .mark_circle(color=INK, opacity=1, size=(space_px * 0.42) ** 2)
    .encode(**xy("x", "dot_y")),
    alt.Chart(rests[["x", "rest_y", "rest", *hover_cols[1:]]])
    .mark_point(filled=True, color=INK, opacity=1, strokeWidth=0, size=size)
    .encode(
        **xy("x", "rest_y"),
        shape=alt.Shape(
            "rest:N", scale=alt.Scale(domain=list(REST_PATHS), range=list(REST_PATHS.values())), legend=None
        ),
        tooltip=rest_tips,
    ),
    alt.Chart(notes[["x", "y", "head", *hover_cols]])
    .mark_point(filled=True, color=INK, opacity=1, strokeWidth=0, size=size)
    .encode(
        **xy(),
        shape=alt.Shape(
            "head:N", scale=alt.Scale(domain=list(HEAD_PATHS), range=list(HEAD_PATHS.values())), legend=None
        ),
        tooltip=note_tips,
    ),
]

title = f"{TUNE} · sheet-music-melody · python · altair · anyplot.ai"
chart = (
    alt.layer(*layers)
    .resolve_scale(shape="independent")
    .properties(
        width=800,
        height=450,
        padding=10,
        background=PAGE_BG,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(
            title, fontSize=max(11, round(16 * min(1, 67 / len(title)))), color=INK, fontWeight=600, anchor="middle"
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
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
