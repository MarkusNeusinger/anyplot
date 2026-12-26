"""anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: first position is the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_PEAKS = 3  # the dominant components that get a label
PEAK_WINDOW = 151  # bins (±150 Hz); a peak is the highest bin within a full window
Y_HEADROOM = 1.2  # share of the level range kept free above the highest peak for its label

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
LEVEL = "Sound level (dB re 20 µPa)"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Invented hum of a beehive: a wide hump near 250 Hz, weaker ones near 500 and 750 Hz,
# over a floor that falls with frequency, averaged over many records to a calm line.
rng = np.random.default_rng(42)
freq = np.arange(0, 1001, 2.0)  # bins every 2 Hz
floor_db = np.interp(freq, [0, 1000], [35, 20])
humps = [(250, 55, 38), (500, 42, 30), (750, 33, 28)]  # centre Hz, peak dB, width Hz
power = 10 ** (floor_db / 10)
for centre, peak_db, width in humps:
    power += 10 ** (peak_db / 10) * np.exp(-((freq - centre) ** 2) / (2 * width**2))
df = pd.DataFrame({FREQUENCY: freq, LEVEL: 10 * np.log10(power) + rng.normal(0, 0.5, freq.size)})

# Plot: reads only df and the constants above
y_low = np.floor(df[LEVEL].min() / 5) * 5 - 5
y_high = df[LEVEL].max() + Y_HEADROOM * (df[LEVEL].max() - df[LEVEL].min()) * 0.3

fig = go.Figure()
# Invisible baseline at the bottom of the axis, so the fill reaches down to the plot's edge
fig.add_trace(go.Scatter(x=df[FREQUENCY], y=np.full(len(df), y_low), mode="lines", line={"width": 0}, hoverinfo="skip"))
fig.add_trace(
    go.Scatter(
        x=df[FREQUENCY],
        y=df[LEVEL],
        mode="lines",
        line={"color": IMPRINT_PALETTE[0], "width": 2.5},
        fill="tonexty",
        fillcolor="rgba(0, 158, 115, 0.15)",
        name="Spectrum",
        hovertemplate=f"<b>{FREQUENCY}:</b> %{{x:.0f}}<br><b>{LEVEL}:</b> %{{y:.1f}}<extra></extra>",
    )
)

# Label the highest bin of each hump, found by rule
is_peak = df[LEVEL] == df[LEVEL].rolling(PEAK_WINDOW, center=True).max()
for idx in df.loc[is_peak, LEVEL].nlargest(N_PEAKS).index:
    fig.add_annotation(
        x=df.loc[idx, FREQUENCY],
        y=df.loc[idx, LEVEL],
        text=f"{df.loc[idx, FREQUENCY]:.0f} Hz",
        showarrow=True,
        arrowhead=2,
        arrowsize=1.2,
        arrowwidth=1.5,
        arrowcolor=INK_SOFT,
        font={"size": 12, "color": INK},
        ax=0,
        ay=-40,
    )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 40, "t": 70, "b": 60},
    title={
        "text": "Hum of a Beehive · spectrum-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": FREQUENCY, "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "type": "linear",
        "range": [0, 1000],
        "dtick": 100,
        "tickformat": ",d",
        "gridcolor": GRID,
        "gridwidth": 0.8,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": LEVEL, "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 11, "color": INK_SOFT},
        "range": [y_low, y_high],
        "gridcolor": GRID,
        "gridwidth": 0.8,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    hovermode="x unified",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
