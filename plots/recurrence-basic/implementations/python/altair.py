"""anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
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

# Imprint sequential ramp for colored cells that fill the plot (fields stops), low → high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 1  # embedding delay in steps
THRESHOLD = 0.17  # recurrence threshold ε
GROWTH_RATE = 3.8284  # logistic map near type-I intermittency
N_STEPS = 100

# Column names
TIME_I = "Time index i (step)"  # role: time
TIME_J = "Time index j (step)"  # role: extra
DISTANCE = "Distance"  # role: value

# Data — logistic map time series, time-delay embedding, thresholded distance matrix
x = np.zeros(N_STEPS)
x[0] = 0.1
for i in range(1, N_STEPS):
    x[i] = GROWTH_RATE * x[i - 1] * (1 - x[i - 1])
n_embedded = N_STEPS - (EMBEDDING_DIM - 1) * DELAY
embedded = np.column_stack([x[d * DELAY : d * DELAY + n_embedded] for d in range(EMBEDDING_DIM)])
diff = embedded[:, np.newaxis, :] - embedded[np.newaxis, :, :]
distance_matrix = np.sqrt(np.sum(diff**2, axis=2))
rows, cols = np.where(distance_matrix < THRESHOLD)
df = pd.DataFrame({TIME_I: rows, TIME_J: cols, DISTANCE: distance_matrix[rows, cols]})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
n_cells = int(max(df[TIME_I].max(), df[TIME_J].max())) + 1
tick_values = list(range(0, n_cells, 20))
lo, hi = df[DISTANCE].min(), df[DISTANCE].max()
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
    alt.Chart(df)
    .mark_rect(stroke=None)
    .encode(
        x=alt.X(
            TIME_I.translate(ESCAPE),
            type="ordinal",
            title=TIME_I,
            axis=alt.Axis(**axis_style),
            scale=alt.Scale(paddingInner=0, paddingOuter=0),
        ),
        y=alt.Y(
            TIME_J.translate(ESCAPE),
            type="ordinal",
            title=TIME_J,
            axis=alt.Axis(**axis_style),
            scale=alt.Scale(paddingInner=0, paddingOuter=0),
        ),
        color=alt.Color(
            DISTANCE.translate(ESCAPE),
            type="quantitative",
            title=DISTANCE,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                titleFontSize=12,
                labelFontSize=12,
                orient="right",
                direction="vertical",
                gradientLength=220,
                gradientThickness=14,
                padding=10,
                titlePadding=8,
                offset=10,
                format=".2f",
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        tooltip=[
            alt.Tooltip(TIME_I.translate(ESCAPE), type="quantitative", title=TIME_I),
            alt.Tooltip(TIME_J.translate(ESCAPE), type="quantitative", title=TIME_J),
            alt.Tooltip(DISTANCE.translate(ESCAPE), type="quantitative", title=DISTANCE, format=".4f"),
        ],
    )
    .properties(
        width=600,
        height=578,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "recurrence-basic · python · altair · anyplot.ai",
            subtitle=[
                f"Logistic map r={GROWTH_RATE} (type-I intermittency) · ε={THRESHOLD} · Takens d={EMBEDDING_DIM}, τ={DELAY}",
                "Green = near-identical states · Diagonal lines = determinism · Blocks = laminar phases",
            ],
            fontSize=18,
            subtitleFontSize=12,
            subtitleColor=INK_MUTED,
            anchor="start",
            offset=12,
            color=INK,
        ),
        padding={"left": 10, "right": 10, "top": 10, "bottom": 10},
    )
    .configure_axis(grid=False)
    .configure_title(color=INK)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save PNG, then pad to exactly 2400 × 2400 (square target); the view stays square
TARGET = 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.width > TARGET or _img.height > TARGET:
    raise SystemExit(f"altair vl-convert produced {_img.size}, exceeds {TARGET}×{TARGET}; shrink width/height")
if _img.size != (TARGET, TARGET):
    _canvas = Image.new("RGB", (TARGET, TARGET), PAGE_BG)
    _canvas.paste(_img, ((TARGET - _img.width) // 2, (TARGET - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML (interactive view)
chart.save(f"plot-{THEME}.html")
