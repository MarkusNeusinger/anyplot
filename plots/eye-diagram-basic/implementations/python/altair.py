""" anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file from shadowing the installed altair package on sys.path
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
del _here

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
ANNOTATION_COLOR = "#AE3030"  # Imprint matte-red for measurement indicators

# Imprint continuous ramp (fields): cells fill the plot, stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage
TRACE_ID = "Trace"  # role: trace_id

# Data: replace this block with your own table, for example df = pd.read_csv("eye.csv")
np.random.seed(42)
n_traces = 300
samples_per_ui = 200
noise_sigma = 0.05
jitter_sigma = 0.03
transition_center = 0.3  # UI within the bit where the edge is halfway
transition_scale = 0.07  # sigmoid scale: a 10-90 % edge takes about 0.3 UI (band-limited)

n_bits = n_traces + 4
bits = np.random.randint(0, 2, n_bits)
sample_idx = np.arange(n_bits * samples_per_ui)
bit_idx = sample_idx // samples_per_ui
frac = sample_idx / samples_per_ui - bit_idx
prev_level = bits[np.maximum(bit_idx - 1, 0)]
blend = 1.0 / (1.0 + np.exp(-(frac - transition_center) / transition_scale))
signal = prev_level + (bits[bit_idx] - prev_level) * blend
signal = signal + np.random.normal(0, noise_sigma, signal.size)

window = 2 * samples_per_ui
frames = []
for trace in range(n_traces):
    start = (trace + 1) * samples_per_ui
    jitter_offset = np.random.normal(0, jitter_sigma)
    frames.append(
        pd.DataFrame(
            {TIME: np.linspace(0, 2, window) + jitter_offset, VOLTAGE: signal[start : start + window], TRACE_ID: trace}
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
# Pre-bin all samples into a 2D histogram; the bin edges span the data with a small margin
time_span = df[TIME].max() - df[TIME].min()
volt_span = df[VOLTAGE].max() - df[VOLTAGE].min()
time_edges = np.linspace(df[TIME].min() - 0.02 * time_span, df[TIME].max() + 0.02 * time_span, 351)
volt_edges = np.linspace(df[VOLTAGE].min() - 0.05 * volt_span, df[VOLTAGE].max() + 0.05 * volt_span, 226)
hist, _, _ = np.histogram2d(df[TIME], df[VOLTAGE], bins=[time_edges, volt_edges])

# One rect per occupied bin, drawn with exact bin edges (x/x2/y/y2) for seamless tiling
ti, vi = np.nonzero(hist)
cells = pd.DataFrame(
    {
        "t_left": time_edges[ti],
        "t_right": time_edges[ti + 1],
        "v_bottom": volt_edges[vi],
        "v_top": volt_edges[vi + 1],
        "density": hist[ti, vi],
    }
)
lo, hi = cells["density"].min(), cells["density"].max()

# Eye measurements: signal levels are the outer quantiles; the eye lies between two edge crossings
level_low, level_high = df[VOLTAGE].quantile([0.05, 0.95])
level_span = level_high - level_low
eye_center_v = (level_low + level_high) / 2
ui = time_span / 2
mid_time = (df[TIME].min() + df[TIME].max()) / 2

near_level = (df[VOLTAGE] - eye_center_v).abs() < 0.1 * level_span
crossing_times = df[near_level][TIME]
first_crossing = float(crossing_times[crossing_times < mid_time].median())
eye_center_t = first_crossing + ui / 2

slab = (df[TIME] - eye_center_t).abs().nsmallest(max(len(df) // 20, 20)).index
at_center = df.loc[slab, VOLTAGE]
eye_top = float(at_center[at_center > eye_center_v].quantile(0.05))
eye_bottom = float(at_center[at_center <= eye_center_v].quantile(0.95))
eye_height_val = eye_top - eye_bottom

eye_left = float(crossing_times[crossing_times < mid_time].quantile(0.95))
eye_right = float(crossing_times[crossing_times >= mid_time].quantile(0.05))
eye_width_val = eye_right - eye_left

# Title scaling: 67-char baseline at 16px default for altair
title_str = "eye-diagram-basic · python · altair · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / max(len(title_str), 67)))

# Heatmap using exact bin edges (x2/y2) — eliminates tiling gaps
heatmap = (
    alt.Chart(cells)
    .mark_rect()
    .encode(
        x=alt.X("t_left:Q", title=TIME, scale=alt.Scale(domain=[time_edges[0], time_edges[-1]], nice=False)),
        x2=alt.X2("t_right:Q"),
        y=alt.Y("v_bottom:Q", title=VOLTAGE, scale=alt.Scale(domain=[volt_edges[0], volt_edges[-1]], nice=False)),
        y2=alt.Y2("v_top:Q"),
        color=alt.Color(
            "density:Q",
            # Log scale: stops placed by position along the log range, legend ticks read in trace counts
            scale=alt.Scale(
                type="log",
                domain=[lo * (hi / lo) ** p for p, _ in SEQ_FIELDS],
                range=[c for _, c in SEQ_FIELDS],
                interpolate="rgb",
            ),
            legend=alt.Legend(title="Count per bin", gradientLength=200, orient="right"),
        ),
        tooltip=[
            alt.Tooltip("t_left:Q", title=TIME, format=".3f"),
            alt.Tooltip("v_bottom:Q", title=VOLTAGE, format=".3f"),
            alt.Tooltip("density:Q", title="Trace Count", format=".0f"),
        ],
    )
)

# Eye height annotation (vertical dashed line)
height_rule = (
    alt.Chart(pd.DataFrame([{"x": eye_center_t, "y": eye_bottom, "y2": eye_top}]))
    .mark_rule(color=ANNOTATION_COLOR, strokeWidth=2.5, strokeDash=[8, 4])
    .encode(x="x:Q", y="y:Q", y2="y2:Q")
)

# Eye width annotation (horizontal dashed line)
width_rule = (
    alt.Chart(pd.DataFrame([{"x": eye_left, "x2": eye_right, "y": eye_center_v}]))
    .mark_rule(color=ANNOTATION_COLOR, strokeWidth=2.5, strokeDash=[8, 4])
    .encode(x="x:Q", x2="x2:Q", y="y:Q")
)

# Measurement labels
ann_labels = pd.DataFrame(
    [
        {
            "x": eye_center_t - 0.04 * ui,
            "y": eye_center_v + 0.19 * level_span,
            "text": f"Height {eye_height_val:.3f} V",
        },
        {"x": eye_center_t - 0.04 * ui, "y": eye_center_v - 0.12 * level_span, "text": f"Width {eye_width_val:.2f} UI"},
    ]
)
labels = (
    alt.Chart(ann_labels)
    .mark_text(color=ANNOTATION_COLOR, fontSize=12, fontWeight="bold", align="right", baseline="middle")
    .encode(x="x:Q", y="y:Q", text="text:N")
)

# Diamond markers at eye opening corners
eye_markers = pd.DataFrame(
    [
        {"x": eye_center_t, "y": eye_top},
        {"x": eye_center_t, "y": eye_bottom},
        {"x": eye_left, "y": eye_center_v},
        {"x": eye_right, "y": eye_center_v},
    ]
)
markers = (
    alt.Chart(eye_markers)
    .mark_point(shape="diamond", color=ANNOTATION_COLOR, size=120, filled=True, opacity=0.9)
    .encode(x="x:Q", y="y:Q")
)

# Compose layers and configure
chart = (
    (heatmap + height_rule + width_rule + labels + markers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=title_fontsize,
            fontWeight=500,
            color=INK,
            subtitle=f"NRZ signal — {df[TRACE_ID].nunique()} traces",
            subtitleFontSize=13,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        labelColor=INK_SOFT,
        titleColor=INK,
        tickColor=INK_SOFT,
        domainColor=INK_SOFT,
        grid=False,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=12,
    )
    .configure_title(color=INK)
)

# Save PNG, then fit to the 3200×1800 canvas (never crop)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML
chart.save(f"plot-{THEME}.html")
