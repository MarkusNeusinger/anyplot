""" anyplot.ai
guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    facet_wrap,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per finger, the same in every diagram and in the key
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Constants
FRETS_SHOWN = 4  # fret spaces in every diagram
FINGER_NAMES = {1: "1 index", 2: "2 middle", 3: "3 ring", 4: "4 little"}
BARRE_CAP = 8.0  # round ends of a barre, as wide as the bar itself
NO_FINGER = "no finger given"  # outside the key, drawn in the scale's grey
OPEN, MUTED = "Open string", "Not played"
OPEN_MIDI = {6: 40, 5: 45, 4: 50, 3: 55, 2: 59, 1: 64}  # standard tuning E2 A2 D3 G3 B3 E4
SHARP_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
FLAT_NAMES = ["C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B"]


def luminance(hex_color):
    """Relative luminance of a #RRGGBB colour (WCAG)."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def label_ink(hex_color):
    """The ink, dark or light, that contrasts more with a fill."""
    fill = luminance(hex_color)
    dark = (fill + 0.05) / (luminance(DARK_INK) + 0.05)
    light = (luminance(LIGHT_INK) + 0.05) / (fill + 0.05)
    return DARK_INK if dark >= light else LIGHT_INK


# Columns: set these to your table's column names
CHORD = "Chord"  # role: chord
STRING = "String"  # role: string
FRET = "Fret"  # role: fret
FINGER = "Finger"  # role: finger

# Data: replace this block with your own table, for example df = pd.read_csv("chords.csv")
# The chords of an invented travel song, "Last Ferry Home", in the order it plays them
shapes = {
    "G": ([3, 2, 0, 0, 0, 3], [2, 1, None, None, None, 3]),
    "D": ([-1, -1, 0, 2, 3, 2], [None, None, None, 1, 3, 2]),
    "Em": ([0, 2, 2, 0, 0, 0], [None, 2, 3, None, None, None]),
    "C": ([-1, 3, 2, 0, 1, 0], [None, 3, 2, None, 1, None]),
    "Am": ([-1, 0, 2, 2, 1, 0], [None, None, 2, 3, 1, None]),
    "F (barre)": ([1, 3, 3, 2, 1, 1], [1, 3, 4, 2, 1, 1]),
    "Bm (barre)": ([-1, 2, 4, 4, 3, 2], [None, 1, 3, 4, 2, 1]),
    "C♯m": ([-1, 4, 6, 6, 5, 4], [None, 1, 3, 4, 2, 1]),
}
df = pd.DataFrame(
    [
        {CHORD: name, STRING: string, FRET: fret, FINGER: finger}
        for name, (frets, fingers) in shapes.items()
        for string, fret, finger in zip([6, 5, 4, 3, 2, 1], frets, fingers, strict=True)
    ]
).astype({STRING: "Int64", FRET: "Int64", FINGER: "Int64"})

# Plot: reads only df and the constants above
chords = df[CHORD].dropna().unique().tolist()
d = df.dropna(subset=[CHORD, STRING, FRET]).copy()
d[CHORD] = pd.Categorical(d[CHORD], categories=chords)
n_strings = len(OPEN_MIDI)
d["x"] = n_strings - d[STRING].astype(float)
pressed = d[d[FRET] > 0].copy()
finger_color = dict(zip(FINGER_NAMES.values(), IMPRINT_PALETTE, strict=False)) | {NO_FINGER: INK_MUTED}
finger_ink = {name: label_ink(color) for name, color in finger_color.items()}

# Each chord starts at the nut when its highest fret fits, otherwise at its lowest pressed fret
top = pressed.groupby(CHORD, observed=False)[FRET].max()
low = pressed.groupby(CHORD, observed=False)[FRET].min()
base = pd.Series(np.where(top <= FRETS_SHOWN, 1, low), index=top.index).fillna(1).astype(int)
pressed["y"] = -(pressed[FRET] - pressed[CHORD].map(base).astype(int) + 0.5).astype(float)
pressed["finger_name"] = pressed[FINGER].map(FINGER_NAMES).fillna(NO_FINGER)
pressed["number"] = pressed[FINGER].astype("string").fillna("")
pressed["ink"] = pressed["finger_name"].map(finger_ink).fillna(INK)

# A barre: one finger pressing several strings at its fret, drawn from its first to its last string
span = pressed.dropna(subset=[FINGER]).groupby([CHORD, FINGER], observed=True)
barres = span.agg(x0=("x", "min"), x1=("x", "max"), y=("y", "first"), n=("x", "size")).reset_index()
barres = barres[barres["n"] > 1].copy()
barres["finger_name"] = barres[FINGER].map(FINGER_NAMES).fillna(NO_FINGER)
barres["xm"] = (barres["x0"] + barres["x1"]) / 2
barres["number"] = barres[FINGER].astype("string")
barres["ink"] = barres["finger_name"].map(finger_ink).fillna(INK)
barre_keys = set(zip(barres[CHORD], barres[FINGER], strict=True))
dots = pressed[[(c, f) not in barre_keys for c, f in zip(pressed[CHORD], pressed[FINGER], strict=True)]]
barre_ends = pd.concat([barres.assign(x=barres["x0"]), barres.assign(x=barres["x1"])])
# Hover rows of a barre: every string it presses, naming the chord, its strings, fret and finger
under = pressed[[(c, f) in barre_keys for c, f in zip(pressed[CHORD], pressed[FINGER], strict=True)]].copy()
reach = barres.assign(
    strings=lambda b: (
        (n_strings - b["x0"]).astype(int).astype(str) + "–" + (n_strings - b["x1"]).astype(int).astype(str)
    )
)
under = under.merge(reach[[CHORD, FINGER, "strings"]], on=[CHORD, FINGER])

# Open and unplayed strings above the top line
unpressed = d[d[FRET] <= 0].copy()
unpressed["state"] = np.where(unpressed[FRET] == 0, OPEN, MUTED)
unpressed["y"] = 0.62

# Sounding notes under the strings, spelled with flats only in a flat-named chord
sounding = d[(d[FRET] >= 0) & d[STRING].isin(list(OPEN_MIDI))].copy()
midi = sounding[STRING].astype(int).map(OPEN_MIDI) + sounding[FRET].astype(int)
flat = sounding[CHORD].astype(str).str.contains("♭")
sounding["note"] = [
    (FLAT_NAMES if f else SHARP_NAMES)[m % 12] + str(m // 12 - 1) for m, f in zip(midi, flat, strict=True)
]
sounding["y"] = -FRETS_SHOWN - 0.6

# The grid: six strings, the fret lines, a thick nut or a thin top line with its fret number
grid = pd.DataFrame({CHORD: pd.Categorical(chords, categories=chords), "base": base.reindex(chords).to_numpy()})
last = float(n_strings - 1)
strings = grid.merge(pd.DataFrame({"x": np.arange(last + 1), "y0": 0.0, "y1": -float(FRETS_SHOWN)}), how="cross")
frets = grid.merge(pd.DataFrame({"y": -np.arange(0.0, FRETS_SHOWN + 1), "x0": 0.0, "x1": last}), how="cross")
frets = frets[(frets["y"] < 0) | (frets["base"] > 1)]
nuts = grid[grid["base"] == 1].assign(x0=-0.02, x1=last + 0.02, y=0.06)  # sits on the top line
fret_marks = grid[grid["base"] > 1].assign(label=lambda g: g["base"].astype(str) + " fr", x=-0.42, y=-0.5)

# Chord names sit above each grid, centered between string 6 and string 1
names = grid.assign(x=last / 2, y=1.5)

title = "Last Ferry Home (invented song) · guitar-chord-chart · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y0", xend="x", yend="y1"), data=strings, color=INK, size=0.9, tooltips="none")
    + geom_segment(aes(x="x0", y="y", xend="x1", yend="y"), data=frets, color=INK, size=0.9, tooltips="none")
    + geom_segment(aes(x="x0", y="y", xend="x1", yend="y"), data=nuts, color=INK, size=3.6, tooltips="none")
    + geom_text(aes(x="x", y="y", label="label"), data=fret_marks, hjust=1, size=6, color=INK, fontface="bold")
    + geom_segment(
        aes(x="x0", y="y", xend="x1", yend="y", color="finger_name"),
        data=barres,
        size=BARRE_CAP,
        show_legend=False,
        tooltips="none",
    )
    + geom_point(
        aes(x="x", y="y", color="finger_name"),
        data=barre_ends,
        shape=16,
        size=BARRE_CAP,
        show_legend=False,
        tooltips="none",
    )
    + geom_point(
        aes(x="x", y="y", fill="finger_name"),
        data=dots,
        shape=21,
        size=8.0,
        color=PAGE_BG,
        stroke=0.6,
        tooltips=layer_tooltips()
        .title(f"@{{{CHORD}}}")
        .line(f"@|@{{{STRING}}}")
        .line(f"@|@{{{FRET}}}")
        .line("Finger|@finger_name"),
    )
    + geom_point(
        aes(x="x", y="y"),
        data=under,
        shape=16,
        size=BARRE_CAP,
        alpha=0,
        tooltips=layer_tooltips()
        .title(f"@{{{CHORD}}}")
        .line("Barre on strings|@strings")
        .line(f"@|@{{{FRET}}}")
        .line("Finger|@finger_name"),
    )
    + geom_point(aes(x="x", y="y", shape="state"), data=unpressed, size=4.6, stroke=1.4, color=INK)
    + geom_text(aes(x="x", y="y", label="note"), data=sounding, size=4.6, color=INK_SOFT)
)
for ink in (DARK_INK, LIGHT_INK):
    plot = plot + geom_text(
        aes(x="x", y="y", label="number"), data=dots[dots["ink"] == ink], size=6, color=ink, fontface="bold"
    )
    plot = plot + geom_text(
        aes(x="xm", y="y", label="number"), data=barres[barres["ink"] == ink], size=6, color=ink, fontface="bold"
    )

plot = (
    plot
    + geom_text(aes(x="x", y="y", label=CHORD), data=names, size=7.5, color=INK, fontface="bold", tooltips="none")
    + facet_wrap(CHORD, ncol=(len(chords) + 1) // 2, order=0)
    + scale_fill_manual(
        values=list(finger_color.values()), limits=list(finger_color), breaks=list(FINGER_NAMES.values()), name=FINGER
    )
    + scale_color_manual(values=list(finger_color.values()), limits=list(finger_color))
    + scale_shape_manual(values=[1, 4], limits=[OPEN, MUTED], name="Above the nut")
    + guides(fill=guide_legend(override_aes={"size": 5}), shape=guide_legend(override_aes={"size": 4}))
    + scale_x_continuous(limits=[-1.25, last + 0.5], expand=[0, 0])
    + scale_y_continuous(limits=[-FRETS_SHOWN - 1.0, 2.0], expand=[0, 0])
    + labs(title=title, x="", y="")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_title=element_blank(),
        strip_background=element_blank(),
        strip_text=element_blank(),
        plot_title=element_text(color=INK, size=title_size, hjust=0.5),
        legend_position="bottom",
        legend_box="horizontal",
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_MUTED, size=0.4),
        legend_title=element_text(color=INK, size=11),
        legend_text=element_text(color=INK_SOFT, size=11),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
