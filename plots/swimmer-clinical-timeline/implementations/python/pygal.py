""" anyplot.ai
swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
Library: pygal 3.1.3 | Python 3.14.10
Quality: 82/100 | Updated: 2026-11-30
"""

import os
import re
import sys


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

# Canvas 3200x1800 (landscape, hard rule)
WIDTH, HEIGHT = 3200, 1800

# Columns: set these to your table's column names
PATIENT_ID = "Patient ID"  # role: patient_id
DURATION = "Time on treatment (weeks)"  # role: duration
ARM = "Treatment arm"  # role: group
ONGOING = "Ongoing at data cutoff"  # role: extra
PARTIAL = "Partial response"  # role: events
COMPLETE = "Complete response"
PROGRESSION = "Progressive disease"
ADVERSE = "Adverse event"
EVENTS = [PARTIAL, COMPLETE, PROGRESSION, ADVERSE]

# Event marker colors: Imprint positions 3-6, visually distinct from both arm colors
EVENT_STYLES = [
    {"color": IMPRINT_PALETTE[2], "label": "Partial Response", "symbol": "▲"},
    {"color": IMPRINT_PALETTE[3], "label": "Complete Response", "symbol": "★"},
    {"color": IMPRINT_PALETTE[4], "label": "Progressive Disease", "symbol": "◆"},
    {"color": IMPRINT_PALETTE[5], "label": "Adverse Event", "symbol": "■"},
]

# Data: replace this block with your own table, one row per patient, for example df = pd.read_csv("trial.csv")
# (a blank event cell means that event did not happen)
np.random.seed(42)
n_a, n_b = 13, 12
durations_a = np.random.exponential(scale=28, size=n_a) + 6
durations_b = np.random.exponential(scale=18, size=n_b) + 4
durations = np.clip(np.concatenate([durations_a, durations_b]), 4, 60).round(1)

event_times = []
for dur in durations:
    pat = dict.fromkeys(EVENTS, np.nan)
    if np.random.random() < 0.75:
        pr_time = np.random.uniform(4, min(12, dur - 1))
        pat[EVENTS[0]] = round(pr_time, 1)
        if np.random.random() < 0.35 and dur > pr_time + 6:
            cr_time = pr_time + np.random.uniform(6, min(16, dur - pr_time - 1))
            pat[EVENTS[1]] = round(cr_time, 1)
    if np.random.random() < 0.4:
        pat[EVENTS[2]] = round(np.random.uniform(min(max(8, dur * 0.5), dur - 1), dur), 1)
    if np.random.random() < 0.3:
        pat[EVENTS[3]] = round(np.random.uniform(2, min(dur - 1, 20)), 1)
    event_times.append(pat)

ongoing = [
    bool(np.isnan(pat[EVENTS[2]]) and dur > 30 and np.random.random() < 0.6)
    for pat, dur in zip(event_times, durations, strict=True)
]

df = pd.DataFrame(event_times)
df.insert(0, PATIENT_ID, [f"PT-{i:03d}" for i in range(1, n_a + n_b + 1)])
df.insert(1, ARM, ["Arm A (Combo)"] * n_a + ["Arm B (Mono)"] * n_b)
df.insert(2, DURATION, durations)
df.insert(3, ONGOING, ongoing)

# Plot: reads only df and the constants above
# The event columns follow the four identifying columns, in the order of EVENT_STYLES
EVENT_CONFIG = dict(zip(df.columns[4:], EVENT_STYLES, strict=False))
arm_colors = dict(zip(df[ARM].unique(), IMPRINT_PALETTE, strict=False))

# Sort by duration, longest at top; pygal HorizontalBar draws bottom-to-top, so the order is reversed
table = df.iloc[np.argsort(-df[DURATION].to_numpy())].iloc[::-1].reset_index(drop=True)
num_patients = len(table)
max_duration = float(np.ceil(table[DURATION].max() / 10) * 10)

title = "swimmer-clinical-timeline · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=52,
    major_label_font_size=52,
    legend_font_size=40,
    value_font_size=30,
    stroke_width=2.5,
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
    margin_bottom=230,
    spacing=4,
    range=(0, max_duration),
    rounded_bars=4,
    y_labels_major_every=1,
    truncate_label=8,
)

chart.x_labels = table[PATIENT_ID].tolist()

chart.add(
    "Duration",
    [
        {
            "value": float(row[DURATION]),
            "color": arm_colors[row[ARM]],
            "label": f"{row[PATIENT_ID]}: {row[DURATION]:.1f} wk ({row[ARM]})",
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

# Build SVG marker elements for events and ongoing arrows
STROKE = PAGE_BG  # outline matches page bg for clean contrast on both themes
marker_svgs = []
ms = 18  # marker half-size in SVG user units


def star_points(ex, cy):
    """Ten vertices of a five-pointed star centred at (ex, cy)."""
    return " ".join(
        f"{ex + (ms if j % 2 == 0 else ms * 0.42) * np.cos(-np.pi / 2 + j * np.pi / 5):.1f},"
        f"{cy + (ms if j % 2 == 0 else ms * 0.42) * np.sin(-np.pi / 2 + j * np.pi / 5):.1f}"
        for j in range(10)
    )


if len(bar_rects) == num_patients:
    for (_, row), bar in zip(table.iterrows(), bar_rects, strict=True):
        bx, bw = bar["x"], bar["width"]
        cy = bar["y"] + bar["height"] / 2
        dur = row[DURATION]

        if row[ONGOING]:
            ax = bx + bw
            marker_svgs.append(
                f'<polygon points="{ax:.1f},{cy - ms:.1f} '
                f'{ax + ms * 2:.1f},{cy:.1f} {ax:.1f},{cy + ms:.1f}" '
                f'fill="{arm_colors[row[ARM]]}" opacity="0.9"/>'
            )

        for etype, cfg in EVENT_CONFIG.items():
            etime = row[etype]
            if np.isnan(etime):
                continue
            col = cfg["color"]
            ex = bx + (etime / dur) * bw

            if cfg["symbol"] == "▲":
                marker_svgs.append(
                    f'<polygon points="{ex:.1f},{cy - ms:.1f} '
                    f'{ex - ms:.1f},{cy + ms:.1f} {ex + ms:.1f},{cy + ms:.1f}" '
                    f'fill="{col}" stroke="{STROKE}" stroke-width="2"/>'
                )
            elif cfg["symbol"] == "★":
                marker_svgs.append(
                    f'<polygon points="{star_points(ex, cy)}" fill="{col}" stroke="{STROKE}" stroke-width="2"/>'
                )
            elif cfg["symbol"] == "◆":
                marker_svgs.append(
                    f'<polygon points="{ex:.1f},{cy - ms:.1f} {ex + ms:.1f},{cy:.1f} '
                    f'{ex:.1f},{cy + ms:.1f} {ex - ms:.1f},{cy:.1f}" '
                    f'fill="{col}" stroke="{STROKE}" stroke-width="2"/>'
                )
            else:
                h = ms * 0.8
                marker_svgs.append(
                    f'<rect x="{ex - h:.1f}" y="{cy - h:.1f}" '
                    f'width="{h * 2:.1f}" height="{h * 2:.1f}" '
                    f'fill="{col}" stroke="{STROKE}" stroke-width="2" rx="3"/>'
                )

# Two-row legend at the bottom edge: row 1 = treatment arms, row 2 = event types
leg_y1, leg_y2 = HEIGHT - 75, HEIGHT - 22
font_lg = 44

for idx, (arm_name, arm_col) in enumerate(arm_colors.items()):
    x = WIDTH * (0.3125 + 0.234 * idx)
    marker_svgs += [
        f'<rect x="{x:.0f}" y="{leg_y1 - 12}" width="26" height="18" fill="{arm_col}" rx="3"/>',
        f'<text x="{x + 36:.0f}" y="{leg_y1 + 3}" font-size="{font_lg}" fill="{INK_SOFT}">{arm_name}</text>',
    ]

event_legend = [(cfg["symbol"], cfg["color"], cfg["label"]) for cfg in EVENT_CONFIG.values()]
event_legend.append(("▶", INK_SOFT, "Ongoing"))
for idx, (sym, col, lbl) in enumerate(event_legend):
    x = WIDTH * (0.05 + 0.185 * idx)
    marker_svgs += [
        f'<text x="{x:.0f}" y="{leg_y2 + 2}" font-size="42" fill="{col}" text-anchor="middle">{sym}</text>',
        f'<text x="{x + 26:.0f}" y="{leg_y2 + 2}" font-size="{font_lg}" fill="{INK_SOFT}">{lbl}</text>',
    ]

svg_output = svg_str.replace("</svg>", "\n".join(marker_svgs) + "\n</svg>")
svg_output = svg_output.replace(">No data<", "><")

# Save
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg_output)

cairosvg.svg2png(bytestring=svg_output.encode(), write_to=f"plot-{THEME}.png")
