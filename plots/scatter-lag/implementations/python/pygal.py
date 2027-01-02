"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import re
import sys
from itertools import pairwise

import numpy as np
import pandas as pd


# Avoid name collision: pygal.py filename shadows the pygal package
_cwd = sys.path[0] if sys.path[0] else "."
if _cwd in sys.path:
    sys.path.remove(_cwd)

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp (marks) — time runs along it, early to late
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


N_QUARTILES = 4
QUARTILE_COLORS = [ramp_color(SEQ_MARKS, k / (N_QUARTILES - 1)) for k in range(N_QUARTILES)]
IMPRINT_PALETTE = (
    *QUARTILE_COLORS,  # time quartiles, ordered steps of the Imprint ramp
    INK_MUTED,  # +1σ envelope (structural, muted)
    INK_MUTED,  # −1σ envelope (structural, muted)
    INK_SOFT,  # y = x reference diagonal
)

# Columns: set these to your table's column names
VALUE = "Temperature (°C)"  # role: value
LAG = "Lag order k"  # role: lag

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
np.random.seed(42)
n = 400
phi = 0.78
noise = np.random.normal(0, 1.0, n)
temperature = np.zeros(n)
temperature[0] = 20.0
for i in range(1, n):
    temperature[i] = 20.0 + phi * (temperature[i - 1] - 20.0) + noise[i]
df = pd.DataFrame({VALUE: temperature, LAG: 1})

# Plot: lagged pairs, derived from df
lag = int(np.clip(round(df[LAG].iloc[0]), 1, len(df) // 2))
series = df[VALUE].to_numpy()
y_t = series[:-lag]
y_t_lag = series[lag:]
valid = np.isfinite(y_t) & np.isfinite(y_t_lag)

# Temporal quartiles — color by time to reveal temporal structure
time_idx = np.arange(len(y_t))
q_bounds = np.percentile(time_idx, [25, 50, 75])
quartile = np.searchsorted(q_bounds, time_idx, side="right")
groups = []
for q in range(len(q_bounds) + 1):
    members = np.flatnonzero((quartile == q) & valid)
    if len(members) == 0:
        continue
    points = [{"value": (float(y_t[i]), float(y_t_lag[i])), "label": f"Hour {i + 1}"} for i in members]
    groups.append((f"Hours {members[0] + 1}–{members[-1] + 1}", points))

# Correlation coefficient for title annotation
r = np.corrcoef(y_t[valid], y_t_lag[valid])[0, 1]

# Reference geometry — diagonal y = x and ±1σ spread envelope
data_min = float(min(np.nanmin(y_t), np.nanmin(y_t_lag)))
data_max = float(max(np.nanmax(y_t), np.nanmax(y_t_lag)))
pad = (data_max - data_min) * 0.05
ref_start = data_min - pad
ref_end = data_max + pad
ref_line = [(ref_start, ref_start), (ref_end, ref_end)]

sigma = float(np.nanstd(y_t_lag - y_t))
sigma = min(sigma, (ref_end - ref_start) / 2)
upper_env = [(ref_start, ref_start + sigma), (ref_end - sigma, ref_end)]
lower_env = [(ref_start + sigma, ref_start), (ref_end, ref_end - sigma)]

# Title — length-aware font scaling (baseline 66px for ~67 chars)
title = f"Lag Plot (k={lag}, r={r:.2f}) · scatter-lag · python · pygal · anyplot.ai"
title_len = len(title)
title_font_size = round(66 * 67 / title_len) if title_len > 67 else 66
title_font_size = max(title_font_size, 44)

font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    font_family=font,
    title_font_family=font,
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    tooltip_font_size=32,
    tooltip_font_family=font,
    opacity=0.45,
    opacity_hover=0.95,
    stroke_width=2.5,
)

# Hover text of a dot: both values with the unit the column names in brackets
unit_match = re.search(r"\(([^)]*)\)", VALUE)
unit = f" {unit_match.group(1)}" if unit_match else ""


def dot_text(point):
    return f"y(t) {point[0]:.1f}{unit}, y(t+{lag}) {point[1]:.1f}{unit}"


# Legend boxes opaque like the dots they explain; a click on the reference entry
# also hides and restores the two envelope lines (runs after pygal's own handler)
LEGEND_CSS = '[id^="chart-"] .legends .legend rect { fill-opacity: 1 !important; stroke-opacity: 1 !important; }'
ENVELOPE_JS = """<script type="text/javascript">
(function () {
  function attach() {
    var entry = document.getElementById("activate-serie-%d");
    if (!entry) { return; }
    entry.addEventListener("click", function () {
      setTimeout(function () {
        var first = document.querySelector(".serie-%d .reactive");
        var display = (first ? first.style.display : "") === "none" ? "none" : "";
        [%d, %d].forEach(function (k) {
          document.querySelectorAll(".serie-" + k + " .reactive").forEach(function (el) {
            el.style.display = display;
          });
        });
      }, 0);
    });
  }
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", attach); }
  else { attach(); }
})();
</script>""" % (len(groups) + 2, len(groups) + 2, len(groups), len(groups) + 1)

# Chart — canvas at 3200×1800 (landscape 16:9, hard contract)
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"y(t)  — {VALUE}",
    y_title=f"y(t+{lag})  — {VALUE}",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    legend_box_size=28,
    stroke=False,
    dots_size=8,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda x: f"{x:.1f}",
    value_formatter=lambda y: f"{y:.1f}",
    margin_bottom=65,
    margin_left=80,
    margin_right=30,
    margin_top=40,
    range=(ref_start, ref_end),
    xrange=(ref_start, ref_end),
    x_labels_major_count=8,
    y_labels_major_count=8,
    print_values=False,
    print_zeroes=False,
    truncate_legend=40,
    css=["file://style.css", "file://graph.css", f"inline:{LEGEND_CSS}"],
    defs=[ENVELOPE_JS],
)

# Temporal quartile scatter series — size encodes temporal recency
for k, (name, points) in enumerate(groups):
    chart.add(name, points, stroke=False, dots_size=7 + k, formatter=dot_text)

# ±1σ spread envelope (structural layer — no legend entry)
env_style = {"width": 3, "dasharray": "6, 8", "linecap": "round"}
chart.add(None, upper_env, stroke=True, show_dots=False, stroke_style=env_style)
chart.add(None, lower_env, stroke=True, show_dots=False, stroke_style=env_style)

# Diagonal reference line y = x (strong autocorrelation aligns points to this)
chart.add(
    "y = x (±1σ)",
    ref_line,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 6, "dasharray": "24, 12", "linecap": "round"},
)

# Save — PNG + interactive HTML (pygal is interactive)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
