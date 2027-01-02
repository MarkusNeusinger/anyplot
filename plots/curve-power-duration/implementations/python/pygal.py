""" anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os
import sys


# Script filename shadows the installed `pygal` package when run as `python pygal.py`;
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402
from scipy.interpolate import PchipInterpolator  # noqa: E402


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
CP = 280  # W, critical power (aerobic asymptote)
W_PRIME = 20000  # J, finite anaerobic work capacity
MODEL_MIN_S = 30  # the hyperbolic model holds from here on
# Tick labels on the log time axis, in seconds
TICKS = {1: "1s", 5: "5s", 30: "30s", 60: "1min", 300: "5min", 1200: "20min", 3600: "1h", 18000: "5h"}
# Reference durations annotated with vertical markers
REFERENCES = {5: "5 s sprint", 60: "1 min", 300: "5 min", 1200: "20 min (FTP)"}

# Columns
DURATION = "Duration (s)"  # role: duration_s
POWER = "Mean-maximal power (W)"  # role: power_w
MODEL = "Model power (W)"  # role: model_power_w

# Data
# Physiology-informed reference points (CP ≈ 280 W, P_max ≈ 1100 W at 1 s), joined by a monotone cubic
_ref_dur = np.array([1, 5, 15, 30, 60, 120, 180, 300, 600, 1200, 1800, 3600, 7200, 18000])
_ref_pow = np.array([1100, 930, 800, 720, 565, 437, 388, 345, 313, 296, 291, 285, 279, 272])
_pchip = PchipInterpolator(np.log10(_ref_dur), _ref_pow)
_durations = np.unique(np.concatenate([np.geomspace(1, 18000, 40).round(), list(TICKS), list(REFERENCES)]))
df = pd.DataFrame({DURATION: _durations})
df[POWER] = _pchip(np.log10(df[DURATION])).round(1)
df[MODEL] = (CP + W_PRIME / df[DURATION]).round(1).where(df[DURATION] >= MODEL_MIN_S)

# Plot
x_all = np.log10(df[DURATION])
x_min, x_max = x_all.min(), x_all.max()
y_lo = float(np.floor(df[POWER].min() / 100) * 100) - 40
y_hi = float(np.ceil(df[POWER].max() / 100) * 100) + 150
y_marker = y_hi - 70

title_str = "curve-power-duration · python · pygal · anyplot.ai"
n_chars = len(title_str)
title_fs = max(44, round(66 * (67 / n_chars if n_chars > 67 else 1.0)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE[:3] + (IMPRINT_PALETTE[3],) * len(REFERENCES),
    title_font_size=title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    value_label_font_size=44,
    value_colors=(INK,) * (3 + len(REFERENCES)),
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title_str,
    x_title="Effort duration (log scale)",
    y_title="Power (W)",
    show_dots=True,
    dots_size=10,
    legend_at_bottom=True,
    legend_box_size=30,
    show_y_guides=True,
    show_x_guides=False,
    range=(y_lo, y_hi),
    xrange=(x_min - 0.04, x_max + 0.04),
    x_labels=[{"value": float(np.log10(s)), "label": name} for s, name in TICKS.items()],
    y_labels=list(range(int(y_lo // 100 + 1) * 100, int(y_hi), 200)),
    truncate_legend=-1,
    print_values=False,
    print_labels=True,
    # pygal's own two style files, then: axis labels no longer answer hover with their raw position
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis { pointer-events: none; }",
        # Measured curve thick underneath, CP model thinner on top, so both stay visible where they coincide
        "inline:.serie-0 .line { stroke-width: 9px !important; }",
        "inline:.serie-1 .line { stroke-width: 6px !important; }",
    ],
)

# Empirical mean-maximal curve — Imprint brand green, primary series
chart.add(
    "Mean-maximal power",
    list(zip(x_all.tolist(), df[POWER].tolist(), strict=True)),
    formatter=lambda p: f"{p[1]:.0f} W at {10 ** p[0]:.0f} s",
)

# CP model overlay — dashed, from the shortest duration where the model holds
model = df.dropna(subset=[MODEL])
chart.add(
    "CP model: P = CP + W′/t",
    list(zip(np.log10(model[DURATION]).tolist(), model[MODEL].tolist(), strict=True)),
    stroke_style={"width": 6, "dasharray": "14, 7"},
    show_dots=False,
)

# Critical power asymptote — dotted horizontal line at CP
chart.add(
    f"Critical power: CP = {CP} W",
    [(float(x_min), float(CP)), (float(x_max), float(CP))],
    stroke_style={"width": 4, "dasharray": "10, 8"},
    show_dots=False,
)

# Reference durations — one vertical marker per duration, labelled at its top
for seconds, name in REFERENCES.items():
    x_ref = float(np.log10(seconds))
    chart.add(
        name,
        [(x_ref, y_lo), {"value": (x_ref, y_marker), "label": name}],
        stroke_style={"width": 3, "dasharray": "10, 8"},
        dots_size=6,
        formatter=lambda p: "",
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
