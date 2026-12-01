"""anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
"""

import importlib
import os
import sys

import numpy as np
import pandas as pd


# Import pygal avoiding name collision with this filename
_cwd = sys.path[0]
sys.path[:] = [p for p in sys.path if p != _cwd]
pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style
sys.path.insert(0, _cwd)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # measurement annotations, outside the categorical pool

# Imprint sequential ramp for colored cells (fields), (position, hex) stops low → high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in zip(stops, stops[1:], strict=False) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
N_BANDS = 8  # density classes drawn as pygal series
BAND_NAMES = ["Rare", "Low", "Low-Med", "Medium", "Med-High", "High", "V.High", "Peak"]
N_XBINS, N_YBINS = 240, 140  # density grid
SMOOTH_PASSES = 4  # 3x3 box-filter passes
MIN_CELL = 0.2  # cells below this smoothed count are not drawn
BAND_SCALE = 0.55  # share of the peak density that reaches the top band
OPEN_SHARE = 0.15  # a cell below this share of the peak density counts as open eye

# Columns: set these to your table's column names
TRACE_ID = "Trace"  # role: trace_id
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage

# Data: replace this block with your own table, for example df = pd.read_csv("eye.csv")
np.random.seed(42)
n_traces = 400
samples_per_ui = 200
total_samples = samples_per_ui * 2  # 2 UI window
time_ui = np.linspace(0, 2, total_samples)
transition_width = 0.07  # UI, controls bandwidth-limited rise/fall

trace_ids, times, volts = [], [], []
for trace in range(n_traces):
    bits = np.random.randint(0, 2, 6)
    extended_time = np.linspace(-1, 3, samples_per_ui * 4)
    voltage = np.zeros_like(extended_time)
    for bit_idx in range(1, len(bits)):
        boundary = bit_idx - 2
        voltage += (bits[bit_idx] - bits[bit_idx - 1]) / (1.0 + np.exp(-(extended_time - boundary) / transition_width))
    voltage += bits[0]
    voltage = np.clip(voltage, -0.2, 1.2)
    mask = (extended_time >= 0) & (extended_time <= 2)
    trace_voltage = voltage[mask][:total_samples]
    trace_voltage = trace_voltage + np.random.normal(0, 0.05, len(trace_voltage))
    trace_ids.append(np.full(len(trace_voltage), trace))
    times.append(time_ui + np.random.normal(0, 0.03))
    volts.append(trace_voltage)

df = pd.DataFrame({TRACE_ID: np.concatenate(trace_ids), TIME: np.concatenate(times), VOLTAGE: np.concatenate(volts)})

# Plot: reads only df and the constants above
t_all = df[TIME].to_numpy()
v_all = df[VOLTAGE].to_numpy()
span = max(1, round(np.nanmax(t_all)))  # window length in UI
v_lo, v_hi = np.nanquantile(v_all, [0.0005, 0.9995])
pad = 0.05 * (v_hi - v_lo)
y_edges = np.linspace(v_lo - pad, v_hi + pad, N_YBINS + 1)
x_edges = np.linspace(-0.025 * span, 1.025 * span, N_XBINS + 1)

# 2D density histogram, smoothed with a box filter
density, _, _ = np.histogram2d(
    v_all[~np.isnan(t_all + v_all)], t_all[~np.isnan(t_all + v_all)], bins=(y_edges, x_edges)
)
for _ in range(SMOOTH_PASSES):
    padded = np.pad(density, 1, mode="edge")
    density = sum(padded[dy : dy + N_YBINS, dx : dx + N_XBINS] for dy in range(3) for dx in range(3)) / 9.0
max_density = density.max()
x_centers = (x_edges[:-1] + x_edges[1:]) / 2
y_centers = (y_edges[:-1] + y_edges[1:]) / 2

# Eye opening: low-density gap between the signal levels at the centre of the first eye
low_level, high_level = np.nanquantile(v_all, [0.02, 0.98])
mid_level = (low_level + high_level) / 2
swing = high_level - low_level
threshold = max_density * OPEN_SHARE
center_col = int(np.argmin(np.abs(x_centers - span / 4)))
mid_row = int(np.argmin(np.abs(y_centers - mid_level)))
open_y = np.where(
    (density[:, center_col] < threshold)
    & (y_centers > low_level + 0.15 * swing)
    & (y_centers < high_level - 0.15 * swing)
)[0]
open_x = np.where((density[mid_row, :] < threshold) & (x_centers > 0.2 * span / 2) & (x_centers < 0.8 * span / 2))[0]
has_eye = len(open_y) > 2 and len(open_x) > 2
if has_eye:
    eye_bottom, eye_top = y_centers[open_y[0]], y_centers[open_y[-1]]
    eye_left, eye_right = x_centers[open_x[0]], x_centers[open_x[-1]]
    eye_height = round(eye_top - eye_bottom, 3)
    eye_width = round(eye_right - eye_left, 3)

# Assign density cells to Imprint sequential colour bands
band_of = np.minimum((np.minimum(0.999, density / (max_density * BAND_SCALE)) * N_BANDS).astype(int), N_BANDS - 1)
band_data = []
for b in range(N_BANDS):
    rows, cols = np.nonzero((band_of == b) & (density >= MIN_CELL))
    band_data.append(
        [
            {
                "value": (round(x_centers[c], 3), round(y_centers[r], 3)),
                "label": f"{x_centers[c]:.2f} UI, {y_centers[r]:.3f} V — {density[r, c] / max_density * 100:.1f}%",
            }
            for r, c in zip(rows, cols, strict=True)
        ]
    )
density_colors = tuple(ramp_color(SEQ_FIELDS, i / (N_BANDS - 1)) for i in range(N_BANDS))

# Style
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=density_colors + (ANYPLOT_AMBER,) * 3,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=32,
    stroke_width=4,
    font_family="'Courier New', monospace",
    title_font_family="'Courier New', monospace",
    label_font_family="'Courier New', monospace",
    legend_font_family="'Courier New', monospace",
    value_font_family="'Courier New', monospace",
)

# XY scatter chart: 3200×1800 landscape canvas
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="eye-diagram-basic · python · pygal · anyplot.ai",
    x_title=TIME,
    y_title=VOLTAGE,
    stroke=False,
    dots_size=12,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=6,
    legend_box_size=22,
    show_x_guides=False,
    show_y_guides=False,
    x_labels=[round(float(v), 3) for v in np.linspace(0, span, 9)],
    range=(float(y_edges[0]), float(y_edges[-1])),
    x_label_rotation=0,
    truncate_label=-1,
    print_values=False,
    show_dots=True,
    margin=70,
    margin_bottom=110,
    spacing=15,
    js=[],
)

for name, cells in zip(BAND_NAMES, band_data, strict=True):
    chart.add(name, cells, allow_interruptions=True)

if has_eye:
    mid_x = (eye_left + eye_right) / 2
    mid_y = (eye_bottom + eye_top) / 2
    x_l, x_r, y_b, y_t = (round(float(v), 3) for v in (eye_left, eye_right, eye_bottom, eye_top))
    eye_height_line = [
        {"value": (round(float(mid_x), 3), y_b), "label": f"Eye Height: {eye_height:.3f} V"},
        {"value": (round(float(mid_x), 3), y_t), "label": f"Eye Height: {eye_height:.3f} V"},
    ]
    eye_width_line = [
        {"value": (x_l, round(float(mid_y), 3)), "label": f"Eye Width: {eye_width:.3f} UI"},
        {"value": (x_r, round(float(mid_y), 3)), "label": f"Eye Width: {eye_width:.3f} UI"},
    ]
    corners = [(x_l, y_b), (x_l, y_t), (x_r, y_t), (x_r, y_b), (x_l, y_b)]
    eye_aperture_box = [{"value": corner, "label": "Eye Aperture"} for corner in corners]
    dashed = {"width": 4, "dasharray": "10, 5"}
    chart.add(f"Eye H {eye_height:.2f}V", eye_height_line, stroke=True, dots_size=10, stroke_style=dashed)
    chart.add(f"Eye W {eye_width:.2f}UI", eye_width_line, stroke=True, dots_size=10, stroke_style=dashed)
    chart.add(
        "Eye Aperture", eye_aperture_box, stroke=True, show_dots=False, stroke_style={"width": 3, "dasharray": "6, 4"}
    )

# Save PNG and interactive HTML
chart.render_to_png(f"plot-{THEME}.png")

svg_content = chart.render(is_unicode=True)
html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>eye-diagram-basic · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center;
               min-height: 100vh; background: {PAGE_BG}; }}
        .chart {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    <figure class="chart">
        {svg_content}
    </figure>
</body>
</html>
"""

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as fout:
    fout.write(html_content)
