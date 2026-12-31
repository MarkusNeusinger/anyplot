"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os
import re
import sys
from itertools import pairwise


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
BEAT_COLOR = "#A39C8A" if THEME == "light" else "#5C5C54"  # beat lines: weaker than the measure lines

# Imprint sequential ramp for marks (style guide, "Continuous Data"): (position, hex) stops, low to high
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


# Constants
CHROMATIC = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_KEYS = {1, 3, 6, 8, 10}
BEATS_PER_MEASURE = 4
VELOCITY_BANDS = [
    ("Velocity 65–74 (soft)", 65, 74),
    ("75–84", 75, 84),
    ("85–94", 85, 94),
    ("95–104", 95, 104),
    ("105–115 (loud)", 105, 115),
]
# Five evenly spaced steps of the ramp, soft to loud
VELOCITY_COLORS = [ramp_color(SEQ_MARKS, i / (len(VELOCITY_BANDS) - 1)) for i in range(len(VELOCITY_BANDS))]
BAR_PX = 38  # stroke width of a note bar, close to one pitch row
HOVER_STEP = 0.25  # beats between the invisible hover targets along a note
MAX_HOVER_TARGETS = 24  # per note, so a long note stays cheap to draw
MAX_BEAT_GUIDES = 64
CLIMAX_LABEL = "Loudest two measures"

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
total_beats = int((df[START] + df[DURATION]).max())

# The two consecutive measures with the highest mean velocity
measure = df[START] // BEATS_PER_MEASURE
measure_mean = df.groupby(measure)[VELOCITY].mean()
measure_mean = measure_mean.reindex(range(int(measure_mean.index.min()), int(measure_mean.index.max()) + 1))
climax_first = int(measure_mean.add(measure_mean.shift(-1), fill_value=0).idxmax())

# A guide per beat, thinned out only when the piece is so long that beats would crowd the axis
beat_step = max(1, -(-total_beats // MAX_BEAT_GUIDES))
beat_ticks = list(range(0, total_beats + 1, beat_step))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=BEAT_COLOR,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
    colors=VELOCITY_COLORS,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=BAR_PX,
    stroke_width_hover=BAR_PX,  # a hovered note keeps its full bar height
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
    show_dots=True,
    dots_size=BAR_PX // 2,
    stroke=True,
    fill=False,
    allow_interruptions=True,
    xrange=(0, total_beats),
    margin_left=140,
    margin_right=60,
    margin_top=130,
    margin_bottom=130,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(VELOCITY_BANDS),
    legend_box_size=36,
    truncate_legend=-1,
    # One label per beat; the measure starts are the major ones, drawn as stronger guides
    x_labels=beat_ticks,
    x_labels_major=beat_ticks[::BEATS_PER_MEASURE],
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        # 33 pitch rows are about 35 px high, so the pitch labels are set smaller than the time labels
        "inline:.axis.y text { transform: translate(-14px, 0); font-size: 38px !important; }",
        # solid beat lines 2 px wide, measure lines 5 px, pitch-row guides faint
        "inline:.axis.x .guide.line { stroke-width: 2px; }",
        "inline:.axis.x .major.guide.line { stroke-width: 5px; }",
        "inline:.axis.y .guide.line { stroke-width: 1px; stroke-opacity: 0.4; }",
        # the hover targets stay invisible; the legend swatches carry no outline
        "inline:.dot, .dot.active { fill: transparent !important; stroke: transparent !important; }",
        "inline:.legend rect { stroke-width: 0 !important; }",
        "inline:.legend text { transform: translate(14px, 0); }",
        "inline:.axis.x text:not(.major) { opacity: 0; }",
    ],
)

chart.y_labels = [{"value": p, "label": pitch_names[p]} for p in pitch_range]

for band_name, v_lo, v_hi in VELOCITY_BANDS:
    pts = []
    for start, duration, pitch, velocity in (
        df.loc[df[VELOCITY].between(v_lo, v_hi), [START, DURATION, PITCH, VELOCITY]].dropna().itertuples(index=False)
    ):
        details = f"start {start:g} · duration {duration:g} · velocity {velocity:g}"
        steps = min(max(round(duration / HOVER_STEP), 1), MAX_HOVER_TARGETS)
        for k in range(steps + 1):
            pts.append(
                {
                    "value": (start + duration * k / steps, pitch),
                    "label": pitch_names[pitch],
                    "formatter": lambda _, text=details: text,
                }
            )
        pts.append(None)
    chart.add(band_name, pts)

svg_str = chart.render().decode("utf-8")

# Black-key row shading and the climax wash go behind the grid. The rows come from pygal's pitch-row
# guides (one per semitone, bottom to top), so they sit where pygal drew the axes.
guide_rows = re.findall(r'd="M0\.0+ ([\d.]+) h([\d.]+)" class="(?:major )?guide line"', svg_str)
plot_w = float(guide_rows[0][1])
row_ys = {pitch: float(y) for pitch, (y, _) in zip(pitch_range, guide_rows, strict=True)}
row_h = (row_ys[min_pitch] - row_ys[max_pitch]) / (len(pitch_range) - 1)
plot_h = float(re.search(r'class="plot"><rect x="0" y="0" width="[\d.]+" height="([\d.]+)"', svg_str).group(1))

beat_xs = [
    float(x)
    for x in re.findall(r'd="M([\d.]+) 0\.0+ v[\d.]+" class="(?:axis major line|(?:major )?guide line)"', svg_str)
]
beat_px = (beat_xs[-1] - beat_xs[0]) / beat_ticks[-1]
wash_x = beat_xs[0] + climax_first * BEATS_PER_MEASURE * beat_px
wash_fill = "rgba(221,204,119,0.10)" if THEME == "light" else "rgba(221,204,119,0.07)"
behind = [
    f'<rect x="0" y="{row_ys[p] - row_h / 2:.2f}" width="{plot_w:.2f}" height="{row_h:.2f}" fill="{ROW_SHADE}"/>'
    for p in pitch_range
    if p % 12 in BLACK_KEYS
]
behind.append(
    f'<rect x="{wash_x:.2f}" y="0" width="{2 * BEATS_PER_MEASURE * beat_px:.2f}" height="{plot_h:.2f}" '
    f'fill="{wash_fill}"/>'
)
behind.append(
    f'<text x="{wash_x + BEATS_PER_MEASURE * beat_px:.2f}" y="-22" text-anchor="middle" font-size="40" '
    f'fill="{INK}">{CLIMAX_LABEL}</text>'
)
svg_str = svg_str.replace('<g class="axis y', "".join(behind) + '<g class="axis y', 1)


# Save
cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), write_to=f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg_str)
