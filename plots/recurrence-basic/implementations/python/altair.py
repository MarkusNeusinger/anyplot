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

# Imprint sequential colormap for continuous single-polarity distances
SEQ_LOW = "#009E73"  # brand green — near-identical states (distance ≈ 0)
SEQ_HIGH = "#4467A3"  # blue — close to threshold

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 1  # Takens embedding delay
TICK_COUNT = 5  # labelled ticks per axis

# Column names, once
TIME = "Time Index (step)"  # role: time
VALUE = "State x"  # role: value
THRESHOLD = "Threshold ε"  # role: threshold

# Data — logistic map near type-I intermittency (r = 3.8284)
r = 3.8284
x = np.zeros(100)
x[0] = 0.1
for i in range(1, len(x)):
    x[i] = r * x[i - 1] * (1 - x[i - 1])
df = pd.DataFrame({TIME: np.arange(len(x)), VALUE: x, THRESHOLD: 0.17})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
DISTANCE = "Distance"
TIME_I = "Time i"
TIME_J = "Time j"

# Time-delay embedding (Takens' theorem), then pairwise Euclidean distances
threshold = df[THRESHOLD].iloc[0]
series = df[VALUE].to_numpy()
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.column_stack([series[d * DELAY : d * DELAY + n_embedded] for d in range(EMBEDDING_DIM)])
diff = embedded[:, np.newaxis, :] - embedded[np.newaxis, :, :]
distance_matrix = np.sqrt(np.sum(diff**2, axis=2))

# Sparse encoding: recurrent pairs only (absent cells show the page background)
rows, cols = np.where(distance_matrix < threshold)
pairs = pd.DataFrame({TIME_I: rows, TIME_J: cols, DISTANCE: distance_matrix[rows, cols]})

hover = alt.selection_point(on="pointerover", fields=[TIME_I], nearest=True, empty=False)
color_scale = alt.Scale(domain=[0, threshold], range=[SEQ_LOW, SEQ_HIGH])
tick_values = list(range(0, n_embedded, max(1, int(round(n_embedded / TICK_COUNT, -1)))))


def axis():
    return alt.Axis(
        labelFontSize=12,
        labelAngle=0,
        titleFontSize=14,
        titlePadding=10,
        values=tick_values,
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )


title_str = "recurrence-basic · python · altair · anyplot.ai"
chart = (
    alt.Chart(pairs)
    .mark_rect(stroke=None)
    .encode(
        x=alt.X(
            TIME_I.translate(ESCAPE),
            type="ordinal",
            title=TIME,
            axis=axis(),
            scale=alt.Scale(paddingInner=0, paddingOuter=0),
        ),
        y=alt.Y(
            TIME_J.translate(ESCAPE),
            type="ordinal",
            title=TIME,
            axis=axis(),
            scale=alt.Scale(paddingInner=0, paddingOuter=0),
        ),
        color=alt.Color(
            DISTANCE,
            type="quantitative",
            title="Distance",
            scale=color_scale,
            legend=alt.Legend(
                titleFontSize=12,
                labelFontSize=12,
                orient="right",
                direction="vertical",
                gradientLength=220,
                gradientThickness=14,
                titlePadding=6,
                padding=8,
                offset=8,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.9)),
        tooltip=[
            alt.Tooltip(TIME_I, type="quantitative", title=TIME_I),
            alt.Tooltip(TIME_J, type="quantitative", title=TIME_J),
            alt.Tooltip(DISTANCE, type="quantitative", title=DISTANCE, format=".4f"),
        ],
    )
    .add_params(hover)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            subtitle=[
                f"Logistic map (type-I intermittency) · ε={threshold} · Takens d={EMBEDDING_DIM}, τ={DELAY}",
                "Diagonal lines = determinism · Blocks = laminar phases",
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

# Save PNG (square target 2400 × 2400), then fit-to-canvas guard (never crop)
TW, TH = 2400, 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML (interactive view)
chart.save(f"plot-{THEME}.html")
