"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import re
import sys


# This file is named pygal.py; remove its directory from sys.path so the
# import below resolves to the installed pygal package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p not in ("", _here)]

import cairosvg  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ROW_SHADE = "#E5E0D0" if THEME == "light" else "#252521"  # black-key row tint
BEAT_COLOR = "#C0B8A8" if THEME == "light" else "#3C3C37"  # beat subdivision lines

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Velocity colormap: Imprint soft(blue)→loud(red) matches spec "piano→forte" semantic
VELOCITY_COLORS = (IMPRINT_PALETTE[2], IMPRINT_PALETTE[5], IMPRINT_PALETTE[0], IMPRINT_PALETTE[3], IMPRINT_PALETTE[4])

# Constants
CHROMATIC = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_KEYS = {1, 3, 6, 8, 10}
BEATS_PER_MEASURE = 4
GUIDE_CLASS = "guide"  # class pygal puts on its grid paths
VELOCITY_BANDS = [
    ("pp (65-74)", 65, 74),
    ("p (75-84)", 75, 84),
    ("mp (85-94)", 85, 94),
    ("f (95-104)", 95, 104),
    ("ff (105-115)", 105, 115),
]

# Columns: set these to your table's column names
START = "Time (beats)"  # role: start
DURATION = "Duration (beats)"  # role: duration
PITCH = "Pitch"  # role: pitch
VELOCITY = "Velocity"  # role: velocity

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# D-minor jazz ii–V–I–vi (Dm7–G7–Cmaj7–Am7), 8 measures, 4/4 time.
# Three layers: bass (bottom), chord voicings (middle), melody (top).
df = pd.DataFrame(
    [
        (0, 4, 50, 70),
        (4, 4, 50, 65),
        (0, 2, 62, 75),
        (0, 2, 65, 72),
        (0, 2, 69, 72),
        (2, 2, 62, 70),
        (2, 2, 65, 68),
        (4, 2, 62, 73),
        (4, 2, 65, 70),
        (6, 2, 62, 68),
        (6, 2, 65, 65),
        (0, 1, 74, 95),
        (1, 1, 72, 88),
        (2, 2, 69, 100),
        (4, 1.5, 72, 105),
        (5.5, 0.5, 74, 88),
        (6, 2, 77, 110),
        (8, 4, 55, 72),
        (12, 4, 55, 67),
        (8, 2, 59, 78),
        (8, 2, 62, 75),
        (8, 2, 65, 73),
        (10, 2, 59, 73),
        (10, 2, 62, 70),
        (12, 2, 59, 76),
        (12, 2, 62, 73),
        (14, 2, 59, 70),
        (14, 2, 62, 68),
        (8, 1, 77, 105),
        (9, 0.5, 76, 92),
        (9.5, 0.5, 74, 87),
        (10, 2, 72, 100),
        (12, 1, 74, 108),
        (13, 1, 76, 95),
        (14, 2, 77, 112),
        (16, 4, 48, 75),
        (20, 4, 48, 70),
        (16, 2, 60, 80),
        (16, 2, 64, 77),
        (16, 2, 67, 77),
        (18, 2, 60, 75),
        (18, 2, 64, 73),
        (20, 2, 60, 78),
        (20, 2, 64, 75),
        (22, 2, 60, 72),
        (22, 2, 64, 70),
        (16, 2, 76, 100),
        (18, 1, 74, 92),
        (19, 1, 72, 88),
        (20, 2, 71, 95),
        (22, 1, 72, 90),
        (23, 1, 74, 87),
        (24, 4, 45, 72),
        (28, 4, 45, 68),
        (24, 2, 57, 78),
        (24, 2, 60, 75),
        (24, 2, 64, 75),
        (26, 2, 57, 73),
        (26, 2, 60, 72),
        (28, 2, 57, 76),
        (28, 2, 60, 73),
        (30, 2, 57, 70),
        (30, 2, 60, 68),
        (24, 1.5, 72, 95),
        (25.5, 0.5, 71, 83),
        (26, 1, 69, 88),
        (27, 1, 67, 82),
        (28, 2, 65, 78),
        (30, 2, 62, 75),
    ],
    columns=[START, DURATION, PITCH, VELOCITY],
)

# Plot
min_pitch = int(df[PITCH].min())
max_pitch = int(df[PITCH].max())
pitch_range = list(range(min_pitch, max_pitch + 1))
pitch_names = {p: f"{CHROMATIC[p % 12]}{p // 12 - 1}" for p in pitch_range}
total_beats = (df[START] + df[DURATION]).max()

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=VELOCITY_COLORS,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=38,
    font_family="'DejaVu Sans', Arial, sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="piano-roll-midi · python · pygal · anyplot.ai",
    x_title=START,
    y_title=PITCH,
    show_x_guides=True,
    show_y_guides=True,
    show_dots=False,
    stroke=True,
    fill=False,
    allow_interruptions=True,
    margin_left=140,
    margin_right=60,
    margin_top=80,
    margin_bottom=130,
    legend_at_bottom=True,
    legend_box_size=36,
    x_labels=list(range(0, int(total_beats) + 1, BEATS_PER_MEASURE)),
    truncate_legend=-1,
)

chart.y_labels = [{"value": p, "label": pitch_names[p]} for p in pitch_range]

for band_name, v_lo, v_hi in VELOCITY_BANDS:
    pts = []
    for start, duration, pitch in (
        df.loc[df[VELOCITY].between(v_lo, v_hi), [START, DURATION, PITCH]].dropna().itertuples(index=False)
    ):
        pts.append((start, pitch))
        pts.append((start + duration, pitch))
        pts.append(None)
    chart.add(band_name, pts)

# Climax: the two consecutive measures with the highest mean velocity get an amber wash
measure = df[START] // BEATS_PER_MEASURE
measure_mean = df.groupby(measure)[VELOCITY].mean()
measure_mean = measure_mean.reindex(range(int(measure_mean.index.min()), int(measure_mean.index.max()) + 1))
climax_first = int(measure_mean.add(measure_mean.shift(-1), fill_value=0).idxmax())

# SVG post-processing: inject grid layers and row shading behind the data
svg_bytes = chart.render()
svg_str = svg_bytes.decode("utf-8")

try:
    h_guides = []  # (y, width) — horizontal pitch-row guides
    v_guides = []  # (x, y0, height) — vertical measure guides

    for m in re.finditer(r"<path\b([^>]+)>", svg_str):
        tag = m.group(1)
        if GUIDE_CLASS not in tag:
            continue
        # Horizontal guide: M{x} {y} h{w}
        hm = re.search(r'\bd="M[\d.]+\s+([\d.]+)\s+h([\d.]+)"', tag)
        if hm:
            y, w = float(hm.group(1)), float(hm.group(2))
            if w > 200:
                h_guides.append((y, w))
        # Vertical guide: M{x} {y0} v{h}  OR  M{x} {y0} L{x} {y1}
        vm = re.search(r'\bd="M([\d.]+)\s+([\d.]+)\s+(?:v([\d.]+)|L[\d.]+\s+([\d.]+))"', tag)
        if vm:
            x, y0 = float(vm.group(1)), float(vm.group(2))
            h = float(vm.group(3)) if vm.group(3) else float(vm.group(4)) - y0
            if h > 200:
                v_guides.append((x, y0, h))

    h_guides = sorted({(round(y, 3), w) for y, w in h_guides}, key=lambda t: t[0])
    v_guides = sorted({(round(x, 1), round(y0, 1), round(h, 1)) for x, y0, h in v_guides}, key=lambda t: t[0])

    inject_parts = []

    # 1. Black-key row shading
    if len(h_guides) == len(pitch_range) and len(h_guides) > 1:
        pitch_sorted = sorted(pitch_range)
        y_map = {pitch_sorted[-(i + 1)]: h_guides[i][0] for i in range(len(pitch_sorted))}
        plot_w = h_guides[0][1]
        row_h = abs(h_guides[1][0] - h_guides[0][0])
        for p in pitch_range:
            if p % 12 in BLACK_KEYS and p in y_map:
                inject_parts.append(
                    f'<rect x="0" y="{y_map[p] - row_h / 2:.3f}" '
                    f'width="{plot_w:.1f}" height="{row_h:.3f}" '
                    f'fill="{ROW_SHADE}"/>'
                )

    # Beat -> x: the guide at beat 0 coincides with the axis and is not parsed, so the
    # first parsed guide is the first measure line after beat 0
    if len(v_guides) >= 2:
        gy0, gh = v_guides[0][1], v_guides[0][2]
        dx_per_beat = (v_guides[1][0] - v_guides[0][0]) / BEATS_PER_MEASURE
        x_beat0 = v_guides[0][0] - BEATS_PER_MEASURE * dx_per_beat
        n_beats = int(total_beats)

        # 2. Climax highlight: amber wash over the two loudest measures
        cx1 = x_beat0 + climax_first * BEATS_PER_MEASURE * dx_per_beat
        cx2 = cx1 + 2 * BEATS_PER_MEASURE * dx_per_beat
        climax_fill = "rgba(221,204,119,0.10)" if THEME == "light" else "rgba(221,204,119,0.07)"
        inject_parts.append(
            f'<rect x="{cx1:.2f}" y="{gy0:.2f}" width="{cx2 - cx1:.2f}" height="{gh:.2f}" fill="{climax_fill}"/>'
        )

        # 3. Beat subdivision lines (quarter-note grid, thinner/muted vs measure lines)
        for beat in range(1, n_beats):
            if beat % BEATS_PER_MEASURE:
                bx = x_beat0 + beat * dx_per_beat
                inject_parts.append(
                    f'<line x1="{bx:.2f}" y1="{gy0:.2f}" x2="{bx:.2f}" y2="{gy0 + gh:.2f}" '
                    f'stroke="{BEAT_COLOR}" stroke-width="1.5" stroke-dasharray="6,4"/>'
                )

        # 4. Measure boundary lines re-injected above row shading (stronger than beat lines)
        for beat in range(BEATS_PER_MEASURE, n_beats + 1, BEATS_PER_MEASURE):
            mx = x_beat0 + beat * dx_per_beat
            inject_parts.append(
                f'<line x1="{mx:.2f}" y1="{gy0:.2f}" x2="{mx:.2f}" y2="{gy0 + gh:.2f}" '
                f'stroke="{INK_MUTED}" stroke-width="2.5"/>'
            )

    if inject_parts:
        inject_svg = "\n".join(inject_parts) + "\n"
        svg_str = re.sub(
            r'(<g\b[^>]*\bclass="[^"]*\bserie\b[^"]*"[^>]*>)', lambda mo: inject_svg + mo.group(1), svg_str, count=1
        )

except Exception:
    pass  # graceful degradation: render without custom grid/shading

cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg_str)
