""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import math
import os
import re
import sys
from itertools import pairwise


# Remove this file's directory from sys.path to prevent importing itself
# instead of the installed pygal package (file and package share the same name).
_here = os.path.abspath(os.path.dirname(__file__) or ".")
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for marks (colored bars on the page), low -> high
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


# Canvas 3200x1800 (landscape, hard rule)
WIDTH, HEIGHT = 3200, 1800

# Columns: set these to your table's column names
PATIENT_ID = "Patient ID"  # role: patient_id
DURATION = "Time on the new drug (months)"  # role: duration
AGE_GROUP = "Age group"  # role: group
EVENT_TIME = "Event month"  # role: event_time
EVENT_TYPE = "Event type"  # role: event_type

SEIZURE_FREE, DOSE_CHANGE, RELAPSE, STOPPED, ONGOING = (
    "first_seizure_free",
    "dose_change",
    "relapse",
    "stopped",
    "ongoing",
)
EVENT_LABELS = {
    SEIZURE_FREE: "First seizure-free month",
    DOSE_CHANGE: "Dose change",
    RELAPSE: "Relapse",
    STOPPED: "Stopped",
    ONGOING: "Still on the drug",
}
AGE_GROUPS = ["Age 2 to 5 years", "Age 6 to 11 years", "Age 12 to 17 years"]
TITLE_PREFIX = "Childhood Epilepsy"

# Data: replace this block with your own table, one row per clinical event of a patient (one row for a patient
# without events), for example df = pd.read_csv("trial.csv")
rng = np.random.default_rng(7)
n_per_group, MAX_MONTH = 8, 20  # data cutoff: a child still on the drug at month 20 is censored there
stops_drug = rng.permutation(3 * n_per_group) < 8  # eight children stopped the drug, sixteen are still on it
no_response_yet = rng.permutation(3 * n_per_group) < 3  # a few ongoing children have no seizure-free month yet

rows = []
for i in range(3 * n_per_group):
    base = {PATIENT_ID: f"EP-{i + 1:02d}", AGE_GROUP: AGE_GROUPS[i // n_per_group]}
    sf = relapse = None
    if stops_drug[i] or (rng.random() < 0.4 and not no_response_yet[i]):
        # relapse after a seizure-free spell, the bar ends one or two months later
        sf = int(rng.integers(2, 9))
        relapse = sf + int(rng.integers(2, 9))
        end = relapse + int(rng.integers(1, 3))
    else:
        end = int(rng.integers(7, MAX_MONTH + 1))
        sf = None if no_response_yet[i] else int(rng.integers(2, min(8, end - 1) + 1))
    # one dose change in a month none of the other marks use
    taken = {m for m in (sf, relapse, end) if m is not None}
    dose = int(rng.choice([m for m in range(1, (relapse or end) - 1) if m not in taken]))
    events = {SEIZURE_FREE: sf, DOSE_CHANGE: dose, RELAPSE: relapse, STOPPED if stops_drug[i] else ONGOING: end}
    rows += [
        {**base, DURATION: end, EVENT_TYPE: etype, EVENT_TIME: month}
        for etype, month in events.items()
        if month is not None
    ]
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
groups = list(dict.fromkeys(df[AGE_GROUP]))
age_colors = {g: ramp_color(SEQ_MARKS, k / max(len(groups) - 1, 1)) for k, g in enumerate(groups)}

# Sort by duration, longest at top; pygal HorizontalBar draws bottom-to-top, so the order is reversed
patients = df.drop_duplicates(PATIENT_ID)
table = patients.iloc[np.argsort(-patients[DURATION].to_numpy(), kind="stable")].iloc[::-1].reset_index(drop=True)
num_patients = len(table)
max_month = float(df[DURATION].max())
events_by_patient = dict(iter(df.groupby(PATIENT_ID)))

# Event marker colors and shapes: Imprint colors apart from the green-blue-violet bar ramp
EVENT_STYLE = {
    SEIZURE_FREE: (IMPRINT_PALETTE[5], "star"),
    DOSE_CHANGE: (IMPRINT_PALETTE[3], "diamond"),
    RELAPSE: (IMPRINT_PALETTE[4], "triangle"),
    STOPPED: (IMPRINT_PALETTE[6], "square"),
}
SHAPES = ["star", "diamond", "triangle", "square"]
event_types = [t for t in df[EVENT_TYPE].dropna().unique() if t != ONGOING]
event_types.sort(key=lambda t: list(EVENT_STYLE).index(t) if t in EVENT_STYLE else len(EVENT_STYLE))
EVENT_STYLE = {t: EVENT_STYLE.get(t, (IMPRINT_PALETTE[(2 + k) % 8], SHAPES[k % 4])) for k, t in enumerate(event_types)}
EVENT_LABELS = {t: EVENT_LABELS.get(t, str(t)) for t in [*event_types, ONGOING]}

title = f"{TITLE_PREFIX} · swimmer-clinical-timeline · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=round(66 * 67 / len(title)),
    label_font_size=52,
    major_label_font_size=52,
    legend_font_size=40,
    value_font_size=30,
    stroke_width=2.5,
    opacity="1",
)

chart = pygal.HorizontalBar(
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    title=title,
    x_title=DURATION,
    y_title=PATIENT_ID,
    show_legend=False,
    print_values=False,
    show_y_guides=True,
    show_x_guides=True,
    margin=80,
    margin_bottom=330,
    spacing=4,
    range=(0, max_month + 2),
    rounded_bars=4,
    y_labels_major_every=1,
    truncate_label=8,
)

chart.x_labels = table[PATIENT_ID].tolist()
chart.y_labels = list(range(0, int(max_month) + 1, 2))

chart.add(
    "Time on the new drug",
    [
        {
            "value": float(row[DURATION]),
            "color": age_colors[row[AGE_GROUP]],
            "label": f"{row[PATIENT_ID]}: {row[DURATION]:.0f} months on the drug ({row[AGE_GROUP]})",
        }
        for _, row in table.iterrows()
    ],
)

# Render SVG and extract bar positions for event marker injection
svg_str = chart.render().decode("utf-8")

# Plot group translation offset: the first <g ... class="plot"> carries it
plot_group = re.search(r'<g transform="translate\(([^,]+),\s*([^)]+)\)" class="plot">', svg_str)
tx, ty = (float(plot_group.group(1)), float(plot_group.group(2))) if plot_group else (0.0, 0.0)

# Extract bar rects (translated to global SVG coordinates), bottom bar first
bar_rects = sorted(
    [
        {
            "x": float(m.group(1)) + tx,
            "y": float(m.group(2)) + ty,
            "width": float(m.group(3)),
            "height": float(m.group(4)),
        }
        for m in re.finditer(
            r'<rect x="([^"]+)" y="([^"]+)" rx="[^"]*" ry="[^"]*" width="([^"]+)" height="([^"]+)" '
            r'class="rect reactive tooltip-trigger"',
            svg_str,
        )
    ],
    key=lambda b: b["y"],
    reverse=True,
)

# Marker elements for events and ongoing arrows; the same size is used in the legend
STROKE = PAGE_BG  # page-colored outline separates every mark from the bar and from its neighbours
ms = 22  # marker half-size in SVG user units


def marker(shape, x, cy, fill, tip):
    """One outlined marker centred at (x, cy) with a hover tooltip."""
    h = ms * 0.82
    pts = {
        "triangle": [(x, cy - ms), (x - ms, cy + ms * 0.85), (x + ms, cy + ms * 0.85)],
        "diamond": [(x, cy - ms), (x + ms, cy), (x, cy + ms), (x - ms, cy)],
        "square": [(x - h, cy - h), (x + h, cy - h), (x + h, cy + h), (x - h, cy + h)],
        "bar": [(x - ms, cy - ms), (x + ms, cy - ms), (x + ms, cy + ms), (x - ms, cy + ms)],
        "arrow": [(x, cy - ms), (x + ms * 1.6, cy), (x, cy + ms)],
        "star": [
            (
                x + (ms * 1.1 if j % 2 == 0 else ms * 0.46) * math.cos(-math.pi / 2 + j * math.pi / 5),
                cy + (ms * 1.1 if j % 2 == 0 else ms * 0.46) * math.sin(-math.pi / 2 + j * math.pi / 5),
            )
            for j in range(10)
        ],
    }[shape]
    points = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    return (
        f'<polygon points="{points}" fill="{fill}" stroke="{STROKE}" stroke-width="3" stroke-linejoin="round">'
        f"<title>{tip}</title></polygon>"
    )


marker_svgs = []
if len(bar_rects) == num_patients:
    for (_, row), bar in zip(table.iterrows(), bar_rects, strict=True):
        cy = bar["y"] + bar["height"] / 2
        for etype, month in zip(
            events_by_patient[row[PATIENT_ID]][EVENT_TYPE], events_by_patient[row[PATIENT_ID]][EVENT_TIME], strict=True
        ):
            ex = bar["x"] + month / row[DURATION] * bar["width"]
            tip = f"{row[PATIENT_ID]} · {EVENT_LABELS[etype]} · month {month:.0f}"
            if etype == ONGOING:
                marker_svgs.append(marker("arrow", ex, cy, age_colors[row[AGE_GROUP]], tip))
            else:
                color, shape = EVENT_STYLE[etype]
                marker_svgs.append(marker(shape, ex, cy, color, tip))

# Two-row legend, centred and clear of the canvas edge: row 1 = age groups, row 2 = event marks and the ongoing arrow
CHAR_W, GAP, FONT = 0.6 * 44, 110, 44  # monospace text width per character, gap between legend entries
legend_rows = [
    [("bar", age_colors[g], g) for g in groups],
    [(EVENT_STYLE[t][1], EVENT_STYLE[t][0], EVENT_LABELS[t]) for t in event_types]
    + [("arrow", INK_SOFT, EVENT_LABELS[ONGOING])],
]
for row_y, entries in zip((HEIGHT - 125, HEIGHT - 55), legend_rows, strict=True):
    widths = [2.6 * ms + 20 + len(label) * CHAR_W for _, _, label in entries]
    x = (WIDTH - (sum(widths) + GAP * (len(entries) - 1))) / 2
    for (shape, col, label), w in zip(entries, widths, strict=True):
        marker_svgs.append(marker(shape, x + ms, row_y, col, label))
        marker_svgs.append(
            f'<text x="{x + 2.6 * ms + 20:.1f}" y="{row_y + FONT * 0.35:.1f}" font-size="{FONT}" fill="{INK_SOFT}">'
            f"{label}</text>"
        )
        x += w + GAP

svg_output = svg_str.replace("</svg>", "\n".join(marker_svgs) + "\n</svg>")
svg_output = svg_output.replace(">No data<", "><")

# Save
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_output)

cairosvg.svg2png(bytestring=svg_output.encode(), write_to=f"plot-{THEME}.png")
