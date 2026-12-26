"""anyplot.ai
heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored cells (fields stops)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Column constants
AMPLITUDE = "Stress Amplitude (MPa)"  # role: amplitude
MEAN = "Mean Stress (MPa)"  # role: mean
COUNT = "Cycle Count"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("rainflow.csv")
# Synthetic rainflow counting matrix for a steel component under variable-amplitude loading
np.random.seed(42)
amplitude_edges = np.linspace(25, 500, 21)
mean_edges = np.linspace(-200, 200, 21)
amplitude_centers = (amplitude_edges[:-1] + amplitude_edges[1:]) / 2
mean_centers = (mean_edges[:-1] + mean_edges[1:]) / 2
amp_grid, mean_grid = np.meshgrid(amplitude_centers, mean_centers, indexing="ij")

# Exponential decay in amplitude, Gaussian in mean, plus a dominant load cluster at moderate amplitude
taper = np.exp(-((amp_grid / 330) ** 4))  # few cycles at the highest amplitudes
base_counts = 5000 * np.exp(-amp_grid / 120) * np.exp(-0.5 * (mean_grid / 100) ** 2) * taper
cluster = 800 * np.exp(-0.5 * ((amp_grid - 175) / 50) ** 2 - 0.5 * ((mean_grid - 50) / 40) ** 2)
raw_counts = base_counts + cluster + np.random.exponential(scale=5, size=base_counts.shape) * taper

# Above 346 MPa the counts keep falling steadily (geometrically) to 3 cycles in the top row
knee = 346
knee_row = np.abs(amplitude_centers - knee).argmin()
knee_level = raw_counts[knee_row].max()
steps = np.clip(np.arange(len(amplitude_centers)) - knee_row, 0, None)
level = knee_level * (3 / knee_level) ** (steps / steps.max())
tail = level[:, None] * np.exp(-0.5 * (mean_grid / 100) ** 2) * (1 + 0.1 * np.random.randn(*raw_counts.shape))
raw_counts = np.where(amp_grid > knee + 1, tail, raw_counts)
cycle_counts = np.clip(np.round(raw_counts).astype(int), 0, None)
cycle_counts[(amp_grid > knee + 1) & (raw_counts < 1.2)] = 0  # the sparsest corner bins stay empty

# One row per occupied bin; zero-count bins are left out so the page shows through
df = pd.DataFrame(
    {
        AMPLITUDE: np.round(amp_grid).astype(int).ravel(),
        MEAN: np.round(mean_grid).astype(int).ravel(),
        COUNT: cycle_counts.ravel(),
    }
)
df = df[df[COUNT] > 0].reset_index(drop=True)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LOG_COUNT = "log10 " + COUNT
plot_df = df.copy()
plot_df[LOG_COUNT] = np.log10(df[COUNT])
amp_ticks = sorted(df[AMPLITUDE].unique().tolist())
mean_ticks = sorted(df[MEAN].unique().tolist())
lo, hi = plot_df[LOG_COUNT].min(), plot_df[LOG_COUNT].max()
title = "heatmap-rainflow · python · altair · anyplot.ai"

chart = (
    alt.Chart(plot_df)
    .mark_rect(cornerRadius=1)
    .encode(
        x=alt.X(
            MEAN.translate(ESCAPE),
            type="ordinal",
            title=MEAN,
            sort="ascending",
            axis=alt.Axis(labelAngle=-45, labelPadding=6, titlePadding=12, values=mean_ticks[::2]),
        ),
        y=alt.Y(
            AMPLITUDE.translate(ESCAPE),
            type="ordinal",
            title=AMPLITUDE,
            sort="descending",
            axis=alt.Axis(labelPadding=6, titlePadding=12, values=amp_ticks[::2]),
        ),
        color=alt.Color(
            LOG_COUNT.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                title=COUNT,
                titleFontSize=10,
                labelFontSize=10,
                gradientLength=220,
                gradientThickness=15,
                orient="right",
                titlePadding=8,
                padding=6,
                offset=12,
                values=np.log10([10, 30, 100, 300, 1000, 3000]).tolist(),
                labelExpr="format(pow(10, datum.value), pow(10, datum.value) < 10 ? '.0f' : ',.0f')",
            ),
        ),
        tooltip=[
            alt.Tooltip(AMPLITUDE.translate(ESCAPE), type="ordinal", title=AMPLITUDE),
            alt.Tooltip(MEAN.translate(ESCAPE), type="ordinal", title=MEAN),
            alt.Tooltip(COUNT.translate(ESCAPE), type="quantitative", title=COUNT, format=","),
        ],
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle="Rainflow cycle counting matrix — variable-amplitude fatigue loading on steel",
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        grid=False, domain=False, ticks=False, labelColor=INK_SOFT, titleColor=INK, labelFontSize=10, titleFontSize=12
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit to the canvas (never crop)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
