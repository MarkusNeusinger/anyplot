"""anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: green for up days, matte red for down days (semantic), blue for the profile
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_RGB = "68,103,163"  # Imprint #4467A3 as rgb for the translucent tones

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_SHARE = 0.70  # the value area holds about 70 % of the volume
PRICE_UNIT = "USD"
TICKER = "Alpine Peak Resorts"  # invented ski and mountain resort operator

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open (USD)"  # role: open
HIGH = "High (USD)"  # role: high
LOW = "Low (USD)"  # role: low
CLOSE = "Close (USD)"  # role: close
VOLUME = "Volume (shares)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
days = pd.bdate_range("2024-09-02", periods=96)
drift = np.concatenate(
    [
        np.full(28, 0.22),  # steady climb into the season-pass sales window
        np.full(34, 0.0),  # sideways while early snow reports stay mixed
        np.full(6, 1.05),  # sharp rally after a record opening-weekend announcement
        np.full(28, -0.05),  # settles near the new level
    ]
)
closes = 38.0 + np.cumsum(drift + np.random.normal(0, 0.45, len(days)))
opens = np.concatenate([[37.8], closes[:-1] + np.random.normal(0, 0.18, len(days) - 1)])
highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 0.35, len(days)))
lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 0.35, len(days)))
volumes = np.random.lognormal(np.log(1.3e6), 0.25, len(days)) * np.where(drift > 0.5, 2.6, 1.0)
df = pd.DataFrame(
    {
        DATE: days,
        OPEN: opens.round(2),
        HIGH: highs.round(2),
        LOW: lows.round(2),
        CLOSE: closes.round(2),
        VOLUME: volumes.round(-3),
    }
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[HIGH, LOW, VOLUME])
price_lo = rows[LOW].min()
price_hi = rows[HIGH].max()
edges = np.linspace(price_lo, price_hi, N_BINS + 1)
bin_height = edges[1] - edges[0]
mids = (edges[:-1] + edges[1:]) / 2

# Spread each day's volume evenly from its low to its high, split over the bins by overlap
profile = np.zeros(N_BINS)
for low, high, vol in zip(rows[LOW], rows[HIGH], rows[VOLUME], strict=True):
    if high > low:
        overlap = np.clip(np.minimum(edges[1:], high) - np.maximum(edges[:-1], low), 0, None)
        profile += vol * overlap / (high - low)
    else:
        profile[min(int((low - price_lo) // bin_height), N_BINS - 1)] += vol

# Point of control: largest bin; ties go to the bin nearest the range middle, then the lower one
range_mid = (price_lo + price_hi) / 2
candidates = np.flatnonzero(profile == profile.max())
poc = min(candidates, key=lambda i: (abs(mids[i] - range_mid), i))

# Value area: grow from the POC by the larger neighbouring bin until ~70 % of the volume is inside
total = profile.sum()
lo_i = hi_i = poc
inside = profile[poc]
while inside < VALUE_AREA_SHARE * total and (lo_i > 0 or hi_i < N_BINS - 1):
    above = profile[hi_i + 1] if hi_i < N_BINS - 1 else -1.0
    below = profile[lo_i - 1] if lo_i > 0 else -1.0
    take_above = above > below or (above == below and (mids[hi_i + 1] - mids[poc]) <= (mids[poc] - mids[lo_i - 1]))
    if take_above:
        hi_i += 1
        inside += above
    else:
        lo_i -= 1
        inside += below
va_share = inside / total
in_va = (np.arange(N_BINS) >= lo_i) & (np.arange(N_BINS) <= hi_i)
shown = np.where(profile > 0, profile, np.nan)  # an empty bin keeps its slot without a bar

fig = make_subplots(rows=1, cols=2, shared_yaxes=True, column_widths=[0.70, 0.30], horizontal_spacing=0.012)

# Two traces so a day that closes at its open takes the up color (plotly draws it as a down day)
is_up = df[CLOSE] >= df[OPEN]
for side, color in [(df[is_up], UP_COLOR), (df[~is_up], DOWN_COLOR)]:
    style = {"line": {"color": color, "width": 1.6}, "fillcolor": color}
    fig.add_trace(
        go.Candlestick(
            x=side[DATE],
            open=side[OPEN],
            high=side[HIGH],
            low=side[LOW],
            close=side[CLOSE],
            increasing=style,
            decreasing=style,
            whiskerwidth=0,
            showlegend=False,
        ),
        row=1,
        col=1,
    )
# Legend entries for up and down days (the candlestick trace has one mixed legend item)
for label, color in [("Up day (close ≥ open)", UP_COLOR), ("Down day", DOWN_COLOR)]:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker={"symbol": "square", "size": 12, "color": color},
            name=label,
            hoverinfo="skip",
        ),
        row=1,
        col=1,
    )

volume_hover = "%{y:.2f} " + PRICE_UNIT + "<br>%{x:,.0f} shares<extra></extra>"
fig.add_trace(
    go.Bar(
        y=mids,
        x=np.where(~in_va, shown, np.nan),
        width=bin_height,
        orientation="h",
        name="Outside value area",
        marker={"color": f"rgba({PROFILE_RGB},0.36)", "line": {"width": 0.8, "color": PAGE_BG}},
        hovertemplate=volume_hover,
    ),
    row=1,
    col=2,
)
fig.add_trace(
    go.Bar(
        y=mids,
        x=np.where(in_va & (np.arange(N_BINS) != poc), shown, np.nan),
        width=bin_height,
        orientation="h",
        name=f"Value area ({va_share * 100:.1f} % of volume)",
        marker={"color": f"rgba({PROFILE_RGB},0.78)", "line": {"width": 0.8, "color": PAGE_BG}},
        hovertemplate=volume_hover,
    ),
    row=1,
    col=2,
)
fig.add_trace(
    go.Bar(
        y=[mids[poc]],
        x=[profile[poc]],
        width=bin_height,
        orientation="h",
        name="Point of control",
        marker={"color": f"rgba({PROFILE_RGB},1.0)", "line": {"width": 2, "color": INK}},
        hovertemplate=volume_hover,
    ),
    row=1,
    col=2,
)

# POC line at the middle of its bin, across the candles and the profile, labeled in the right margin
fig.add_shape(
    type="line",
    xref="paper",
    x0=0,
    x1=1,
    yref="y",
    y0=mids[poc],
    y1=mids[poc],
    line={"color": INK, "width": 1.5, "dash": "dash"},
    layer="above",
)
fig.add_annotation(
    xref="paper",
    x=1.0,
    xanchor="left",
    xshift=6,
    yref="y",
    y=mids[poc],
    text=f"<b>POC {mids[poc]:.2f} {PRICE_UNIT}</b>",
    showarrow=False,
    font={"size": 11, "color": INK},
    align="left",
)

# Style — title fontsize scales with title length (67-char baseline, 16 px default)
title = f"{TICKER} Share · candlestick-volume-profile · python · plotly · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
axis_style = {
    "gridcolor": GRID,
    "linecolor": INK_SOFT,
    "zerolinecolor": INK_SOFT,
    "tickfont": {"size": 10, "color": INK_SOFT},
    "title": {"font": {"size": 12, "color": INK}},
    "showline": True,
    "ticks": "",
}
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 70, "r": 118, "t": 50, "b": 78},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.97},
    barmode="overlay",
    bargap=0,
    showlegend=True,
    legend={
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.15,
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "traceorder": "normal",
    },
    hovermode="closest",
)
fig.update_xaxes(**axis_style)
fig.update_yaxes(**axis_style)
fig.update_xaxes(
    row=1,
    col=1,
    title_text=None,
    rangeslider_visible=False,
    rangebreaks=[{"bounds": ["sat", "mon"]}],
    showgrid=False,
    tickformat="%b %d<br>%Y",
)
fig.update_xaxes(
    row=1,
    col=2,
    title_text="Volume at price (shares)",
    range=[0, np.nanmax(profile) * 1.06],
    tickformat="~s",
    nticks=4,
    showgrid=True,
)
fig.update_yaxes(
    row=1,
    col=1,
    title_text=f"Share price ({PRICE_UNIT})",
    range=[price_lo - bin_height, price_hi + bin_height],
    showgrid=True,
)
fig.update_yaxes(row=1, col=2, showgrid=True, showline=False)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
