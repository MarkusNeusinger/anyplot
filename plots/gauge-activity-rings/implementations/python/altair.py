"""anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import importlib
import os
import sys


# Drop script directory from sys.path so `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
Image = importlib.import_module("PIL.Image")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
# Background track opacity — bumped for dark theme where it would otherwise vanish
TRACK_OPACITY = 0.18 if THEME == "light" else 0.28

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TWO_PI = 2 * np.pi
RING_OUTER = 250  # outer radius of the first ring, chart px
HOLE_SHARE = 0.34  # share of the outer radius left free for the center labels

# Columns
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal

# Data — daily fitness tracker goals
df = pd.DataFrame({METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 25, 9], GOAL: [600, 30, 12]})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "gauge-activity-rings · python · altair · anyplot.ai"
title_size = max(11, round(16 * (67 / len(title) if len(title) > 67 else 1.0)))

fractions = (df[VALUE] / df[GOAL]).astype(float).fillna(0.0)
ring_step = RING_OUTER * (1 - HOLE_SHARE) / len(df)
ring_width = ring_step * 0.84
best_idx = int(fractions.idxmax())
n_rings = len(df)

layers = []
for i, row in df.iterrows():
    frac = fractions[i]
    r_out = RING_OUTER - i * ring_step
    r_in = r_out - ring_width
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    arc_df = pd.DataFrame(
        {
            "s": [0.0],
            "e": [min(frac, 1.0) * TWO_PI],
            "metric": [row[METRIC]],
            "tip": [f"{row[VALUE]} / {row[GOAL]}  ({round(frac * 100)}%)"],
        }
    )
    track_df = pd.DataFrame({"s": [0.0], "e": [TWO_PI]})
    track = (
        alt.Chart(track_df)
        .mark_arc(innerRadius=r_in, outerRadius=r_out, cornerRadius=ring_width / 2)
        .encode(
            theta=alt.Theta("s:Q", scale=None), theta2="e:Q", color=alt.value(color), opacity=alt.value(TRACK_OPACITY)
        )
    )
    arc = (
        alt.Chart(arc_df)
        .mark_arc(innerRadius=r_in, outerRadius=r_out, cornerRadius=ring_width / 2)
        .encode(
            theta=alt.Theta("s:Q", scale=None),
            theta2="e:Q",
            color=alt.value(color),
            tooltip=[alt.Tooltip("metric:N", title="Activity"), alt.Tooltip("tip:N", title="Progress")],
        )
    )
    layers.append(track + arc)

# Center labels stacked at the view center (radius 0), best ring starred and larger
for i, row in df.iterrows():
    is_best = i == best_idx
    lbl_df = pd.DataFrame(
        {"txt": [f"{'★ ' if is_best else ''}{row[METRIC]}  {round(fractions[i] * 100)}%"], "t": [0.0]}
    )
    layers.append(
        alt.Chart(lbl_df)
        .mark_text(
            fontSize=15 if is_best else 13,
            fontWeight="bold",
            align="center",
            baseline="middle",
            radius=0,
            dy=(i - (n_rings - 1) / 2) * 22,
        )
        .encode(theta=alt.Theta("t:Q", scale=None), text="txt:N", color=alt.value(IMPRINT_PALETTE[i % 8]))
    )

chart = (
    alt.layer(*layers)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.TitleParams(text=title, fontSize=title_size, color=INK, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, fontSize=title_size)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
