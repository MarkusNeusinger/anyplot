""" anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import importlib
import math
import os
import sys


# Drop script directory from sys.path so `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
pd = importlib.import_module("pandas")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
# Background track opacity — bumped for dark theme where it would otherwise vanish
TRACK_OPACITY = 0.18 if THEME == "light" else 0.28

# Imprint palette — one position per ring, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal

# Data — daily fitness tracker goals
df = pd.DataFrame({METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12]})

# Plot: a track and a rounded arc per ring, then the centre labels
# Ring geometry (pixels in the 600x600 view): outer ring = first metric, inner = last
OUTER_R = 255
HOLE_R = 0.36 * OUTER_R
GAP = 6
n_rings = len(df)
step = (OUTER_R - HOLE_R) / n_rings
fractions = (df[VALUE] / df[GOAL]).tolist()
fractions_s = pd.Series(fractions, dtype="float")
best_idx = int(fractions_s.idxmax())

# Title with adaptive fontsize
title = "gauge-activity-rings · python · altair · anyplot.ai"
title_size = max(11, round(16 * (67 / len(title) if len(title) > 67 else 1.0)))

layers = []
for i, row in df.iterrows():
    frac = fractions[i]
    r_out = OUTER_R - i * step
    r_in = r_out - step + GAP
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    tip = f"{row[VALUE]} / {row[GOAL]}  ({round(frac * 100)}%)"
    track_df = pd.DataFrame([{"s": 0.0, "e": 2 * math.pi}])
    arc_df = pd.DataFrame([{"s": 0.0, "e": min(frac, 1.0) * 2 * math.pi, "metric": row[METRIC], "tip": tip}])
    corner = (r_out - r_in) / 2
    track = (
        alt.Chart(track_df)
        .mark_arc(innerRadius=r_in, outerRadius=r_out, cornerRadius=corner)
        .encode(
            theta=alt.Theta("s:Q", scale=None), theta2="e:Q", color=alt.value(color), opacity=alt.value(TRACK_OPACITY)
        )
    )
    arc = (
        alt.Chart(arc_df)
        .mark_arc(innerRadius=r_in, outerRadius=r_out, cornerRadius=corner)
        .encode(
            theta=alt.Theta("s:Q", scale=None),
            theta2="e:Q",
            color=alt.value(color),
            opacity=alt.value(1.0),
            tooltip=[alt.Tooltip("metric:N", title="Activity"), alt.Tooltip("tip:N", title="Progress")],
        )
    )
    layers.append(track + arc)

# Centre labels, stacked and anchored on the arcs' centre (radius 0) so they follow the view
LINE_H = 24
for i, row in df.iterrows():
    is_best = i == best_idx
    label_text = f"{'★ ' if is_best else ''}{row[METRIC]}  {round(fractions[i] * 100)}%"
    label_df = pd.DataFrame([{"txt": label_text, "t": 0.0, "r": 0.0}])
    layers.append(
        alt.Chart(label_df)
        .mark_text(
            fontSize=17 if is_best else 14,
            fontWeight="bold",
            align="center",
            baseline="middle",
            dy=(i - (n_rings - 1) / 2) * LINE_H,
        )
        .encode(
            theta=alt.Theta("t:Q", scale=None),
            radius=alt.Radius("r:Q", scale=None),
            text="txt:N",
            color=alt.value(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
        )
    )

chart = (
    alt.layer(*layers)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.TitleParams(text=title, fontSize=title_size, color=INK, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, fontSize=title_size)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
