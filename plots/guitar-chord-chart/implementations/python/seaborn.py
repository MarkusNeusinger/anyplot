""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 83/100 | Created: 2026-12-25
"""

import math
import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one colour per finger, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK, "legend.edgecolor": INK_SOFT},
)

# Constants
OPEN_MIDI = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]
FLAT_MAJOR_ROOTS = {"F", "B♭", "E♭", "A♭", "D♭", "G♭"}
FLAT_MINOR_ROOTS = {"D", "G", "C", "F", "B♭", "E♭"}
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}
MIN_FRETS = 4  # every diagram shows at least four frets
FRET_H = 1.25  # height of one fret space, in string gaps
DOT_D = 0.74  # dot diameter, in string gaps
CELL_W, CELL_H = 8.0, 9.0  # one diagram with its name, markers and note row
TITLE_BAND, KEY_BAND = 1.7, 1.6


def note_name(midi, chord_name):
    """Note name with octave, spelled with flats in flat keys, sharps otherwise."""
    root = chord_name[:2] if chord_name[1:2] in ("♯", "♭") else chord_name[:1]
    minor = chord_name[len(root) : len(root) + 1] == "m" and chord_name[len(root) : len(root) + 3] != "maj"
    flats = root in (FLAT_MINOR_ROOTS if minor else FLAT_MAJOR_ROOTS)
    return f"{(FLAT_NAMES if flats else SHARP_NAMES)[midi % 12]}{midi // 12 - 1}"


def ink_on(hex_color):
    """The darker or lighter ink, whichever contrasts more with a fill."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lum = sum(
        w * (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        for w, c in zip((0.2126, 0.7152, 0.0722), rgb, strict=True)
    )
    return "#1A1A17" if (lum + 0.05) / 0.0603 > 1.05 / (lum + 0.05) else "#FAF8F1"


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# Chord sheet of an invented barn-dance song, "Harvest Supper Reel"; frets from string 6 to 1
chords = {
    "G": ([3, 2, 0, 0, 0, 3], [2, 1, None, None, None, 3]),
    "C": ([-1, 3, 2, 0, 1, 0], [None, 3, 2, None, 1, None]),
    "D": ([-1, -1, 0, 2, 3, 2], [None, None, None, 1, 3, 2]),
    "Em": ([0, 2, 2, 0, 0, 0], [None, 2, 3, None, None, None]),
    "Am": ([-1, 0, 2, 2, 1, 0], [None, None, 2, 3, 1, None]),
    "F": ([1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]),
    "C♯m": ([-1, 4, 6, 6, 5, 4], [None, 1, 3, 4, 2, 1]),
    "A (barre)": ([5, 7, 7, 6, 5, 5], [1, 3, 4, 2, 1, 1]),
}
df = pd.DataFrame(
    [
        {CHORD: name, STRING: 6 - i, FRET: frets[i], FINGER: fingers[i]}
        for name, (frets, fingers) in chords.items()
        for i in range(6)
    ]
)
df[FINGER] = df[FINGER].astype("Int64")

# Plot: reads only df and the constants above
names = list(dict.fromkeys(df[CHORD].dropna()))
n_chords = len(names)
n_cols = n_chords if n_chords < 6 else math.ceil(n_chords / 2)
n_rows = math.ceil(n_chords / n_cols)
pressed_all = df[df[FRET] > 0]
spans = pressed_all.groupby(CHORD, sort=False)[FRET].agg(lambda f: f.max() - f.min() + 1)
n_frets = int(max(MIN_FRETS, math.ceil(spans.max()) if len(spans) else MIN_FRETS))

# Canvas in data units (one unit = one string gap), padded to 16:9
width = n_cols * CELL_W + 1.0
height = TITLE_BAND + n_rows * CELL_H + KEY_BAND
if width / height < 16 / 9:
    width = height * 16 / 9
else:
    height = width * 9 / 16
pts_per_unit = 8 * 72 / width
x_pad = (width - n_cols * CELL_W) / 2
y_pad = (height - TITLE_BAND - n_rows * CELL_H - KEY_BAND) / 2

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
ax.set_xlim(0, width)
ax.set_ylim(0, height)
ax.set_axis_off()

dot_rows, open_rows, mute_rows = [], [], []
for k, name in enumerate(names):
    chord = df[df[CHORD] == name].dropna(subset=[STRING, FRET])
    x0 = x_pad + (k % n_cols) * CELL_W + 1.8
    top = height - y_pad - TITLE_BAND - (k // n_cols) * CELL_H - 2.2
    bottom = top - n_frets * FRET_H
    pressed = chord[chord[FRET] > 0]
    from_nut = pressed.empty or pressed[FRET].max() <= n_frets
    base = 1 if from_nut else pressed[FRET].min()

    # Grid: strings run from the top line to the last fret line, low E on the left
    for s in range(len(OPEN_MIDI)):
        ax.plot([x0 + s, x0 + s], [top, bottom], color=INK, lw=1.1, solid_capstyle="butt", zorder=1)
    for j in range(n_frets + 1):
        nut = j == 0 and from_nut
        ax.plot(
            [x0 - (0.04 if nut else 0), x0 + 5 + (0.04 if nut else 0)],
            [top - j * FRET_H] * 2,
            color=INK,
            lw=4.5 if nut else 1.1,
            solid_capstyle="butt",
            zorder=1,
        )
    if not from_nut:
        ax.text(x0 - 0.45, top - FRET_H / 2, f"{base:g} fr", ha="right", va="center", fontsize=8.5, color=INK_SOFT)
    ax.text(x0 + 2.5, top + 1.45, name, ha="center", va="center", fontsize=12, fontweight="bold", color=INK)

    # Barre: a finger that presses several strings at its lowest fret
    barres = pressed.dropna(subset=[FINGER]).groupby(FINGER)
    covered = set()
    for finger, rows in barres:
        at_fret = rows[rows[FRET] == rows[FRET].min()]
        if len(at_fret) < 2:
            continue
        x_lo, x_hi = x0 + 6 - at_fret[STRING].max(), x0 + 6 - at_fret[STRING].min()
        y = top - (at_fret[FRET].iloc[0] - base + 0.5) * FRET_H
        color = IMPRINT_PALETTE[(int(finger) - 1) % len(IMPRINT_PALETTE)]
        ax.plot([x_lo, x_hi], [y, y], color=color, lw=DOT_D * pts_per_unit, solid_capstyle="round", zorder=3)
        ax.text(
            (x_lo + x_hi) / 2,
            y,
            f"{int(finger)}",
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color=ink_on(color),
            zorder=4,
        )
        covered.update(at_fret.index)

    # String states: a dot, an open circle or a cross, exactly one per string
    for idx, row in chord.iterrows():
        x = x0 + 6 - row[STRING]
        if row[FRET] < 0:
            mute_rows.append({"x": x, "y": top + 0.55})
        elif row[FRET] == 0:
            open_rows.append({"x": x, "y": top + 0.55})
        elif idx not in covered:
            finger = row[FINGER]
            dot_rows.append(
                {
                    "x": x,
                    "y": top - (row[FRET] - base + 0.5) * FRET_H,
                    "finger": "" if pd.isna(finger) else f"{int(finger)}",
                }
            )
        if row[FRET] >= 0:
            midi = int(OPEN_MIDI.get(int(row[STRING]), 40) + row[FRET])
            ax.text(
                x, bottom - 0.55, note_name(midi, str(name)), ha="center", va="center", fontsize=6.5, color=INK_SOFT
            )

dots = pd.DataFrame(dot_rows, columns=["x", "y", "finger"])
dot_palette = {f: IMPRINT_PALETTE[(int(f) - 1) % len(IMPRINT_PALETTE)] for f in dots["finger"].unique() if f}
dot_palette[""] = INK_SOFT
sns.scatterplot(
    data=dots,
    x="x",
    y="y",
    hue="finger",
    palette=dot_palette,
    s=(DOT_D * pts_per_unit) ** 2,
    linewidth=0,
    legend=False,
    ax=ax,
    zorder=3,
)
for _, d in dots[dots["finger"] != ""].iterrows():
    ax.text(
        d["x"],
        d["y"],
        d["finger"],
        ha="center",
        va="center",
        fontsize=7.5,
        fontweight="bold",
        color=ink_on(dot_palette[d["finger"]]),
        zorder=4,
    )
marker_s = (0.46 * pts_per_unit) ** 2
sns.scatterplot(
    data=pd.DataFrame(open_rows, columns=["x", "y"]),
    x="x",
    y="y",
    s=marker_s,
    marker="o",
    facecolor="none",
    edgecolor=INK,
    linewidth=1.2,
    ax=ax,
    zorder=3,
)
sns.scatterplot(
    data=pd.DataFrame(mute_rows, columns=["x", "y"]),
    x="x",
    y="y",
    s=marker_s,
    marker="x",
    color=INK,
    linewidth=1.4,
    ax=ax,
    zorder=3,
)
ax.set_xlim(0, width)
ax.set_ylim(0, height)
ax.set_xlabel("")
ax.set_ylabel("")

# Key: the four fingers, the open circle and the cross
handles = [
    Line2D(
        [],
        [],
        marker="o",
        ls="",
        markersize=9,
        markerfacecolor=IMPRINT_PALETTE[f - 1],
        markeredgewidth=0,
        label=f"{f} {FINGER_NAMES[f]}",
    )
    for f in FINGER_NAMES
]
handles += [
    Line2D(
        [],
        [],
        marker="o",
        ls="",
        markersize=7,
        markerfacecolor="none",
        markeredgecolor=INK,
        markeredgewidth=1.2,
        label="open string",
    ),
    Line2D(
        [], [], marker="x", ls="", markersize=7, markeredgecolor=INK, markeredgewidth=1.4, label="string not played"
    ),
]
fig.legend(
    handles=handles,
    loc="center",
    bbox_to_anchor=(0.5, (y_pad + KEY_BAND / 2) / height),
    ncol=len(handles),
    frameon=False,
    fontsize=9,
    handletextpad=0.4,
    columnspacing=1.6,
    labelcolor=INK_SOFT,
)

title = "Harvest Supper Reel (invented song) · guitar-chord-chart · python · seaborn · anyplot.ai"
ax.text(
    width / 2,
    height - y_pad - TITLE_BAND / 2,
    title,
    ha="center",
    va="center",
    color=INK,
    fontsize=max(8, round(12 * min(1.0, 67 / len(title)))),
    fontweight="medium",
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
