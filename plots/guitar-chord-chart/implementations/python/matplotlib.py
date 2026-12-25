""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 90/100 | Created: 2026-12-25
"""

import math
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_TEXT = "#1A1A17"  # the dark ink, for labels on light fills in either theme
LIGHT_TEXT = "#F0EFE8"  # the light ink, for labels on dark fills in either theme

# Imprint palette: one colour per finger, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NUM_FRETS = 4  # fret spaces drawn in every diagram
DOT_R = 0.34  # dot and barre radius, in string spacings (a fret space is 1.0 tall)
OPEN_PITCH = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4 as MIDI numbers
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]
FLAT_MAJOR_ROOTS = {"F"}  # natural roots whose major keys are written with flats
FLAT_MINOR_ROOTS = {"D", "G", "C", "F"}  # natural roots whose minor keys are written with flats
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}


def luminance(color):
    """WCAG relative luminance of a colour."""
    c = np.array(to_rgb(color))
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def text_on(fill):
    """The ink, dark or light, that contrasts more with the fill."""
    lf, ld, ll = luminance(fill), luminance(DARK_TEXT), luminance(LIGHT_TEXT)
    return DARK_TEXT if (lf + 0.05) / (ld + 0.05) >= (ll + 0.05) / (lf + 0.05) else LIGHT_TEXT


def spelling(chord):
    """Sharp or flat note names, as the chord's root and quality spell them."""
    root = chord[:2] if chord[1:2] in ("♯", "♭") else chord[:1]
    rest = chord[len(root) :]
    minor = rest.startswith("m") and not rest.startswith("maj")
    flats = "♭" in root or root in (FLAT_MINOR_ROOTS if minor else FLAT_MAJOR_ROOTS)
    return FLAT_NAMES if flats else SHARP_NAMES


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# One row per string, strings 6 (low E) to 1 (high E); fret -1 = not played, 0 = open
songbook = {
    "C": ([-1, 3, 2, 0, 1, 0], [None, 3, 2, None, 1, None]),
    "Am": ([-1, 0, 2, 2, 1, 0], [None, None, 2, 3, 1, None]),
    "Dm": ([-1, -1, 0, 2, 3, 1], [None, None, None, 2, 3, 1]),
    "Em": ([0, 2, 2, 0, 0, 0], [None, 2, 3, None, None, None]),
    "F": ([1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]),
    "G": ([3, 2, 0, 0, 0, 3], [2, 1, None, None, None, 3]),
    "C (barre)": ([-1, 3, 5, 5, 5, 3], [None, 1, 2, 3, 4, 1]),
    "G (barre)": ([3, 5, 5, 4, 3, 3], [1, 3, 4, 2, 1, 1]),
}
df = pd.DataFrame(
    [
        (name, 6 - i, fret, finger)
        for name, (frets, fingers) in songbook.items()
        for i, (fret, finger) in enumerate(zip(frets, fingers, strict=True))
    ],
    columns=[CHORD, STRING, FRET, FINGER],
)

# Plot: reads only df and the constants above
placed = df.dropna(subset=[CHORD, STRING, FRET]).astype({STRING: float, FRET: float, FINGER: float})
chords = list(placed.groupby(CHORD, sort=False))
top_string = int(placed[STRING].max())  # the leftmost line; 6, the low E, on a guitar
fingers = sorted(set(FINGER_NAMES) | set(placed[FINGER].dropna()))  # the key names all four fingers
finger_color = dict(zip(fingers, IMPRINT_PALETTE, strict=False))
ncols = math.ceil(math.sqrt(len(chords) + 1))
nrows = math.ceil((len(chords) + 1) / ncols)

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
grid = fig.add_gridspec(nrows, ncols, left=0.02, right=0.98, top=0.875, bottom=0.01, wspace=0.04, hspace=0.06)
axes = [fig.add_subplot(grid[k // ncols, k % ncols]) for k in range(nrows * ncols)]
for ax in axes:
    ax.set_facecolor(PAGE_BG)
    ax.set_axis_off()
    ax.set_xlim(-1.45, top_string + 0.45)
    ax.set_ylim(-NUM_FRETS - 1.0, 2.05)
    ax.set_aspect("equal")

for ax, (chord, rows) in zip(axes, chords, strict=False):
    x = top_string - rows[STRING]
    pressed = rows[rows[FRET] > 0]
    top_fret = pressed[FRET].max()
    from_nut = pd.isna(top_fret) or top_fret <= NUM_FRETS
    start = 1 if from_nut else int(pressed[FRET].min())

    # Fretboard: one line per string, thin fret lines, a thick nut only when the chord starts there
    ax.vlines(np.arange(top_string), -NUM_FRETS, 0, color=INK, linewidth=1.0, zorder=1)
    ax.hlines(-np.arange(1, NUM_FRETS + 1), 0, top_string - 1, color=INK, linewidth=1.0, zorder=1)
    ax.hlines(0, 0, top_string - 1, color=INK, linewidth=4.5 if from_nut else 1.0, capstyle="butt", zorder=1)
    if not from_nut:
        ax.text(-0.42, -0.5, f"{start} fr", ha="right", va="center", fontsize=8, color=INK_SOFT)
    ax.text((top_string - 1) / 2, 1.45, str(chord), ha="center", va="center", fontsize=11, fontweight="bold", color=INK)

    # Barres: one finger on several strings at one fret, rounded ends on its outer strings
    barred = []
    for (finger, fret), bar in pressed.groupby([FINGER, FRET]):
        if len(bar) < 2:
            continue
        x0, x1 = x[bar.index].min(), x[bar.index].max()
        y = -(fret - start + 0.5)
        fill = finger_color.get(finger, INK)
        ax.add_patch(
            FancyBboxPatch(
                (x0 - DOT_R, y - DOT_R),
                x1 - x0 + 2 * DOT_R,
                2 * DOT_R,
                boxstyle=f"round,pad=0,rounding_size={DOT_R}",
                facecolor=fill,
                edgecolor="none",
                zorder=3,
            )
        )
        ax.text(
            (x0 + x1) / 2,
            y,
            f"{finger:g}",
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=text_on(fill),
            zorder=4,
        )
        barred.extend(bar.index)

    # Dots: centred on their string, in the middle of their fret space
    for idx, row in pressed.drop(index=barred).iterrows():
        y = -(row[FRET] - start + 0.5)
        has_finger = pd.notna(row[FINGER])
        fill = finger_color.get(row[FINGER], INK)  # past the eighth finger value, and without one: ink
        ax.add_patch(Circle((x[idx], y), DOT_R, facecolor=fill, edgecolor="none", zorder=3))
        if has_finger:
            ax.text(
                x[idx],
                y,
                f"{row[FINGER]:g}",
                ha="center",
                va="center",
                fontsize=8,
                fontweight="bold",
                color=text_on(fill),
                zorder=4,
            )

    # Open and unplayed strings above the top line
    open_x, muted_x = x[rows[FRET] == 0], x[rows[FRET] < 0]
    ax.scatter(open_x, np.full(len(open_x), 0.58), s=34, marker="o", facecolors="none", edgecolors=INK, linewidths=1.0)
    ax.scatter(muted_x, np.full(len(muted_x), 0.58), s=34, marker="x", color=INK, linewidths=1.1)

    # Sounding notes below the strings, spelled as the chord spells them
    names = spelling(str(chord))
    for idx, row in rows[(rows[FRET] >= 0) & rows[STRING].isin(OPEN_PITCH)].iterrows():
        pitch = OPEN_PITCH[int(row[STRING])] + int(row[FRET])
        ax.text(x[idx], -NUM_FRETS - 0.5, names[pitch % 12], ha="center", va="center", fontsize=7, color=INK_SOFT)

# Key in the first free cell
key_ax = axes[len(chords)]
handles = [
    Line2D(
        [],
        [],
        linestyle="",
        marker="o",
        markersize=10,
        markerfacecolor=color,
        markeredgecolor="none",
        label=f"{f:g}  {FINGER_NAMES.get(f, '')} finger",
    )
    for f, color in finger_color.items()
]
handles += [
    Line2D(
        [],
        [],
        linestyle="",
        marker="o",
        markersize=7,
        markerfacecolor="none",
        markeredgecolor=INK,
        markeredgewidth=1.0,
        label="open string",
    ),
    Line2D([], [], linestyle="", marker="x", markersize=7, color=INK, markeredgewidth=1.1, label="string not played"),
]
key = key_ax.legend(
    handles=handles,
    loc="center",
    title="Key",
    fontsize=8.5,
    title_fontsize=9.5,
    frameon=True,
    labelspacing=0.9,
    handletextpad=0.6,
    borderpad=1.0,
)
key.get_frame().set_facecolor(ELEVATED_BG)
key.get_frame().set_edgecolor(INK_SOFT)
key.get_frame().set_linewidth(0.6)
plt.setp(key.get_texts(), color=INK_SOFT)
key.get_title().set_color(INK)

# Title and subtitle
fig.suptitle(
    "guitar-chord-chart · python · matplotlib · anyplot.ai", y=0.965, fontsize=12, fontweight="medium", color=INK
)
fig.text(
    0.5,
    0.915,
    "Chords of “Night Bus Home”, an invented song for a public library's beginner guitar class",
    ha="center",
    va="center",
    fontsize=8.5,
    color=INK_SOFT,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
