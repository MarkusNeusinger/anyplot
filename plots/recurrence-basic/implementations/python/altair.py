""" anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
"""

import importlib
import os
import sys

from PIL import Image


# Drop script directory from sys.path so the `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (all eight positions) and the single-polarity marks ramp for distances.
# Cells start at brand green (distance 0) and run on the Imprint marks ramp from there.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 1  # Takens embedding delay (steps)

# Columns: set these to your table's column names
TIME = "Time index (step)"  # role: time
VALUE = "State value"  # role: value
EPSILON = "Threshold (epsilon)"  # role: threshold

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
# Logistic map near type-I intermittency (r = 3.8284), 200 iterates
n_steps = 200
r = 3.8284
state = np.zeros(n_steps)
state[0] = 0.1
for i in range(1, n_steps):
    state[i] = r * state[i - 1] * (1 - state[i - 1])
df = pd.DataFrame({TIME: np.arange(n_steps), VALUE: state, EPSILON: 0.17})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TIME_J = "Time j"
DISTANCE = "Distance"
series = df[VALUE].to_numpy(dtype=float)
threshold = df[EPSILON].iloc[0]

# Time-delay embedding per Takens' theorem, then pairwise Euclidean distances
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.column_stack([series[d * DELAY : d * DELAY + n_embedded] for d in range(EMBEDDING_DIM)])
diff = embedded[:, np.newaxis, :] - embedded[np.newaxis, :, :]
distance_matrix = np.sqrt(np.sum(diff**2, axis=2))

# Sparse encoding: recurrent pairs only (absent cells show the page background)
rows, cols = np.where(distance_matrix < threshold)
pairs = pd.DataFrame({TIME: rows, TIME_J: cols, DISTANCE: distance_matrix[rows, cols]})

# Distance ramp: one domain value per stop, placed by its position in the data's range
lo, hi = pairs[DISTANCE].min(), pairs[DISTANCE].max()
color_scale = alt.Scale(
    domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
)

indices = list(range(n_embedded))
tick_values = indices[:: max(1, int(round(n_embedded / 8, -1)))]
axis_style = {
    "labelFontSize": 12,
    "titleFontSize": 14,
    "titlePadding": 10,
    "labelAngle": 0,
    "values": tick_values,
    "grid": False,
    "domainColor": INK_SOFT,
    "tickColor": INK_SOFT,
    "labelColor": INK_SOFT,
    "titleColor": INK,
}

chart = (
    alt.Chart(pairs)
    .mark_rect(stroke=None)
    .encode(
        x=alt.X(
            TIME.translate(ESCAPE),
            type="ordinal",
            title=TIME,
            axis=alt.Axis(**axis_style),
            scale=alt.Scale(domain=indices, paddingInner=0, paddingOuter=0),
        ),
        y=alt.Y(
            TIME_J,
            type="ordinal",
            title=TIME,
            axis=alt.Axis(**axis_style),
            scale=alt.Scale(domain=indices, paddingInner=0, paddingOuter=0),
        ),
        color=alt.Color(
            DISTANCE,
            type="quantitative",
            title=DISTANCE,
            scale=color_scale,
            legend=alt.Legend(
                titleFontSize=12,
                labelFontSize=11,
                orient="right",
                direction="vertical",
                gradientLength=240,
                gradientThickness=14,
                titlePadding=8,
                padding=10,
                offset=8,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        tooltip=[
            alt.Tooltip(TIME.translate(ESCAPE), type="quantitative", title="Time i"),
            alt.Tooltip(TIME_J, type="quantitative", title="Time j"),
            alt.Tooltip(DISTANCE, type="quantitative", title=DISTANCE, format=".4f"),
        ],
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "recurrence-basic · python · altair · anyplot.ai",
            subtitle=[
                f"Logistic map r=3.8284 (type-I intermittency) · ε={threshold:g} · Takens d={EMBEDDING_DIM}, τ={DELAY}",
                "Green = near-identical states · Diagonal lines = determinism · Blocks = laminar phases",
            ],
            fontSize=16,
            subtitleFontSize=12,
            subtitleColor=INK_MUTED,
            anchor="start",
            offset=12,
            color=INK,
        ),
    )
    .configure_axis(grid=False)
    .configure_title(color=INK)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save PNG, then centre on the exact 2400 × 2400 square canvas if needed (never crop)
TW, TH = 2400, 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML (interactive view with tooltips)
chart.save(f"plot-{THEME}.html")
