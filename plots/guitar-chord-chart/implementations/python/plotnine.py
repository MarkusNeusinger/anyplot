""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    facet_wrap,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per finger number, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FRETS_SHOWN = 4  # fret spaces drawn in every diagram
FINGER_NAMES = {1: "index", 2: "middle", 3: "ring", 4: "little"}
OPEN_MIDI = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]
FLAT_SIGN = "♭"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"  # finger numbers on the dots, by the dot's fill in both themes


def needs_light_ink(fill):
    """True when a fill of this hex color is dark enough (luminance below 0.2) for the light ink."""
    rgb = np.array([int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return bool(linear @ [0.2126, 0.7152, 0.0722] < 0.2)


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# Chords of "Gale Warning", an invented sea shanty in E minor; fret -1 = not played, 0 = open
voicings = {
    "Em": [(0, None), (2, 2), (2, 3), (0, None), (0, None), (0, None)],
    "G": [(3, 2), (2, 1), (0, None), (0, None), (0, None), (3, 3)],
    "D": [(-1, None), (-1, None), (0, None), (2, 1), (3, 3), (2, 2)],
    "C": [(-1, None), (3, 3), (2, 2), (0, None), (1, 1), (0, None)],
    "Am": [(-1, None), (0, None), (2, 2), (2, 3), (1, 1), (0, None)],
    "B7": [(-1, None), (2, 2), (1, 1), (2, 3), (0, None), (2, 4)],
    "Bm": [(-1, None), (2, 1), (4, 3), (4, 4), (3, 2), (2, 1)],
    "Am (barre)": [(5, 1), (7, 3), (7, 4), (5, 1), (5, 1), (5, 1)],
}
df = pd.DataFrame(
    [
        {CHORD: chord, STRING: 6 - i, FRET: fret, FINGER: finger}
        for chord, strings in voicings.items()
        for i, (fret, finger) in enumerate(strings)
    ]
).astype({FINGER: "Int64"})

# Plot: reads only df and the constants above
chart = df.copy()
chart[FRET] = pd.to_numeric(chart[FRET], errors="coerce")
chart[FINGER] = pd.to_numeric(chart[FINGER], errors="coerce")
chart[STRING] = pd.to_numeric(chart[STRING], errors="coerce")
chart = chart.dropna(subset=[CHORD, STRING, FRET])
chord_order = chart[CHORD].astype(str).unique().tolist()
chart[CHORD] = pd.Categorical(chart[CHORD].astype(str), categories=chord_order)
string_order = sorted(chart[STRING].unique(), reverse=True)  # lowest string (6, low E) leftmost
chart["x"] = chart[STRING].map({s: float(i) for i, s in enumerate(string_order)})
last_x = len(string_order) - 1.0

# Where each diagram starts: at the nut if every pressed fret fits, else at its lowest pressed fret
pressed = chart[chart[FRET] > 0]
highest = pressed.groupby(CHORD, observed=False)[FRET].max()
lowest = pressed.groupby(CHORD, observed=False)[FRET].min()
start = pd.Series(np.where(highest.fillna(0) <= FRETS_SHOWN, 1, lowest.fillna(1)), index=highest.index)
pressed = pressed.assign(y=lambda d: -(d[FRET] - d[CHORD].map(start).astype(float) + 0.5))

# A barre: one finger pressing more than one string at the same fret
finger_strings = pressed.dropna(subset=[FINGER]).groupby([CHORD, FINGER], observed=True)
barres = finger_strings.agg(x=("x", "min"), xend=("x", "max"), y=("y", "first"), strings=("x", "size")).reset_index()
barres = barres[barres["strings"] > 1]
barre_keys = set(zip(barres[CHORD], barres[FINGER], strict=True))
under_barre = [(c, f) in barre_keys for c, f in zip(pressed[CHORD], pressed[FINGER], strict=True)]
dots = pressed[~np.array(under_barre, dtype=bool)]

# Finger key: one Imprint hue per finger while they fit the palette, else every dot in brand green
fingers = sorted(int(f) for f in chart[FINGER].dropna().unique())
finger_label = {f: f"{f} {FINGER_NAMES.get(f, 'finger')}".strip() for f in fingers}
by_finger = len(fingers) <= len(IMPRINT_PALETTE)
finger_colors = {finger_label[f]: IMPRINT_PALETTE[i if by_finger else 0] for i, f in enumerate(fingers)}
dot_layer = dots[dots[FINGER].notna()].assign(name=lambda d: d[FINGER].astype(int).map(finger_label))
barre_layer = barres.assign(name=barres[FINGER].astype(int).map(finger_label))
# The barre's number stands once, at its first string
numbers = pd.concat([dot_layer, barre_layer])[["x", "y", FINGER, "name", CHORD]]
numbers = numbers.assign(num=numbers[FINGER].astype(int).astype(str))
light_text = numbers["name"].map(lambda n: needs_light_ink(finger_colors[n])).astype(bool)

# Open and unplayed strings above the top line
STATE_OPEN, STATE_MUTED = "Open string (rings)", "Not played"
above = chart[chart[FRET] <= 0].assign(state=lambda d: np.where(d[FRET] == 0, STATE_OPEN, STATE_MUTED), y=0.62)

# Grid of strings and frets, one copy per chord
chords = pd.Categorical(chord_order, categories=chord_order)
n_strings = len(string_order)
strings_grid = pd.DataFrame(
    {CHORD: np.repeat(chords, n_strings), "x": np.tile(np.arange(n_strings, dtype=float), len(chord_order))}
).assign(top=0.0, bottom=-float(FRETS_SHOWN))
frets_grid = pd.DataFrame(
    {CHORD: np.repeat(chords, FRETS_SHOWN + 1), "y": -np.tile(np.arange(FRETS_SHOWN + 1.0), len(chord_order))}
)
at_nut = frets_grid[CHORD].map(start).astype(float).eq(1) & frets_grid["y"].eq(0)
frets_grid = frets_grid.assign(left=0.0, right=last_x, nut=at_nut)
# The nut grows upward from the top line, so the space below it stays a full fret space
NUT_HEIGHT = 0.12
nut_bar = pd.DataFrame(
    {CHORD: chords[at_nut[at_nut].index.map(lambda i: i // (FRETS_SHOWN + 1))], "left": -0.03, "right": last_x + 0.03}
).assign(bottom=0.0, top=NUT_HEIGHT)
# Chord names centered over the strings, above the open and muted marks
chord_names = pd.DataFrame({CHORD: chords, "label": chord_order, "x": last_x / 2, "y": 1.5})
fret_label = pd.DataFrame({CHORD: chords, "label": [f"{int(start[c])} fr" for c in chord_order]})
fret_label = fret_label[[start[c] > 1 for c in chord_order]].assign(x=-0.75, y=-0.5)

# Sounding notes under the strings, spelled with flats only when the chord name has one
sounding = chart[chart[FRET] >= 0].copy()
midi = sounding[STRING].map(OPEN_MIDI) + sounding[FRET]
names = [
    (FLAT_NAMES if FLAT_SIGN in str(c) else SHARP_NAMES)[int(m) % 12] + str(int(m) // 12 - 1) if pd.notna(m) else ""
    for c, m in zip(sounding[CHORD], midi, strict=True)
]
sounding = sounding.assign(note=names, y=-FRETS_SHOWN - 0.42)

DOT_SIZE = 7
plot = (
    ggplot()
    + geom_segment(aes(x="x", xend="x", y="top", yend="bottom"), strings_grid, color=INK, size=0.6)
    + geom_segment(aes(x="left", xend="right", y="y", yend="y"), frets_grid[~frets_grid["nut"]], color=INK, size=0.6)
    + geom_rect(aes(xmin="left", xmax="right", ymin="bottom", ymax="top"), nut_bar, fill=INK, color=INK, size=0.3)
    + geom_segment(
        aes(x="x", xend="xend", y="y", yend="y", color="name"),
        barre_layer,
        size=DOT_SIZE,
        lineend="round",
        show_legend=False,
    )
    + geom_point(aes("x", "y", fill="name"), dot_layer, shape="o", size=DOT_SIZE, color=PAGE_BG, stroke=0.6)
    + geom_text(aes("x", "y", label="num"), numbers[~light_text], color=DARK_INK, size=7.5, fontweight="bold")
    + geom_text(aes("x", "y", label="num"), numbers[light_text], color=LIGHT_INK, size=7.5, fontweight="bold")
    + geom_point(aes("x", "y", shape="state"), above, size=4.2, color=INK, fill="none", stroke=1.1)
    + geom_text(aes("x", "y", label="label"), fret_label, color=INK_SOFT, size=8.5, ha="right")
    + geom_text(aes("x", "y", label="label"), chord_names, color=INK, size=11, fontweight="bold")
    + geom_text(aes("x", "y", label="note"), sounding, color=INK_MUTED, size=8)
    + facet_wrap(CHORD, ncol=4)
    + scale_fill_manual(values=finger_colors, name=FINGER)
    + scale_color_manual(values=finger_colors, guide=None)
    + scale_shape_manual(values={STATE_OPEN: "o", STATE_MUTED: "x"}, name="Above the grid")
    + scale_x_continuous(limits=(-1.75, last_x + 0.6), expand=(0, 0))
    + scale_y_continuous(limits=(-FRETS_SHOWN - 0.75, 1.9), expand=(0, 0))
    + guides(
        fill=guide_legend(order=1, override_aes={"size": DOT_SIZE, "color": PAGE_BG}),
        shape=guide_legend(order=2, override_aes={"size": 4.2}),
    )
    + labs(
        title="guitar-chord-chart · python · plotnine · anyplot.ai",
        subtitle="Chord chart for “Gale Warning”, an invented sea shanty in E minor",
    )
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, color=INK, weight="bold", ha="center"),
        plot_subtitle=element_text(size=9, color=INK_SOFT, ha="center"),
        strip_text=element_blank(),
        strip_background=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, color=INK, weight="bold"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="bottom",
        legend_direction="horizontal",
        panel_spacing_x=0.02,
        panel_spacing_y=0.04,
        plot_margin=0.025,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
