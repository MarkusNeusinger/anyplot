""" anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: plotly 7.1.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per curve in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKER_SYMBOLS = ["circle", "diamond", "square", "triangle-up", "cross", "x", "star", "hexagon"]

# Columns: set these to your table's column names
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
CURVE = "Curve date"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
maturity_labels = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
maturity_years = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curves = {
    "Jan 2022 (Normal)": [0.08, 0.21, 0.44, 0.78, 1.18, 1.42, 1.72, 1.90, 1.98, 2.32, 2.27],
    "Feb 2006 (Flat)": [4.45, 4.50, 4.55, 4.50, 4.45, 4.40, 4.38, 4.40, 4.42, 4.55, 4.50],
    "Oct 2023 (Inverted)": [5.54, 5.55, 5.56, 5.46, 5.05, 4.80, 4.62, 4.65, 4.62, 4.98, 4.81],
}
df = pd.DataFrame(
    {
        MATURITY: maturity_labels * len(curves),
        MATURITY_YEARS: maturity_years * len(curves),
        YIELD: [value for values in curves.values() for value in values],
        CURVE: [name for name in curves for _ in maturity_labels],
    }
)

# Plot: reads only df and the constants above
ticks = df.drop_duplicates(MATURITY_YEARS).sort_values(MATURITY_YEARS)
fig = go.Figure()
for i, (curve, rows) in enumerate(df.groupby(CURVE, sort=False)):
    rows = rows.sort_values(MATURITY_YEARS)
    fig.add_trace(
        go.Scatter(
            x=rows[MATURITY_YEARS],
            y=rows[YIELD],
            name=str(curve),
            mode="lines+markers",
            line={"color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "width": 2.5, "shape": "linear"},
            marker={
                "size": 10,
                "symbol": MARKER_SYMBOLS[i % len(MARKER_SYMBOLS)],
                "line": {"width": 1.5, "color": ELEVATED_BG},
            },
            hovertemplate="%{text}<br>Yield: %{y:.2f}%<extra>" + str(curve) + "</extra>",
            text=rows[MATURITY],
        )
    )

# Inversion: the curve with the largest drop from its peak to the lowest yield beyond it
inv_name, inv_peak, inv_peak_years, inv_trough, inv_trough_years, inv_drop = None, 0.0, 0.0, 0.0, 0.0, -np.inf
for curve, rows in df.groupby(CURVE, sort=False):
    rows = rows.sort_values(MATURITY_YEARS)
    ys = rows[YIELD].to_numpy()
    peak = int(np.nanargmax(ys))
    if peak == len(ys) - 1:
        continue
    trough = peak + 1 + int(np.nanargmin(ys[peak + 1 :]))
    if ys[peak] - ys[trough] > inv_drop:
        inv_name, inv_drop = curve, ys[peak] - ys[trough]
        inv_peak, inv_peak_years = ys[peak], rows[MATURITY_YEARS].iloc[peak]
        inv_trough, inv_trough_years = ys[trough], rows[MATURITY_YEARS].iloc[trough]
if inv_name is not None and inv_drop > 0:
    inv_color = IMPRINT_PALETTE[list(df[CURVE].unique()).index(inv_name) % len(IMPRINT_PALETTE)]
    fig.add_hrect(y0=inv_trough, y1=inv_peak, fillcolor=inv_color, opacity=0.1, line_width=0)

    # Callout: inversion zone (log axis: annotation x is log10 of the data value)
    fig.add_annotation(
        x=np.log10(inv_peak_years),
        y=inv_peak,
        xref="x",
        yref="y",
        text="<b>Inversion Zone</b><br><i>Short-term yields exceed<br>long-term yields</i>",
        showarrow=True,
        arrowhead=2,
        arrowsize=1.3,
        arrowwidth=1.5,
        arrowcolor=inv_color,
        ax=85,
        ay=-55,
        font={"size": 11, "color": INK_SOFT},
        align="left",
        bordercolor=inv_color,
        borderwidth=1,
        borderpad=5,
        bgcolor=ELEVATED_BG,
    )

    # Spread between the inverted curve and the lowest curve at the maturity of its trough
    at_trough = df[np.isclose(df[MATURITY_YEARS], inv_trough_years)]
    low_yield = at_trough[YIELD].min()
    spread_bps = int(round((inv_trough - low_yield) * 100))
    fig.add_annotation(
        x=np.log10(inv_trough_years),
        y=(inv_trough + low_yield) / 2,
        xref="x",
        yref="y",
        text=f"<b>+{spread_bps} bps</b><br>at {at_trough[MATURITY].iloc[0]}",
        showarrow=False,
        font={"size": 10, "color": IMPRINT_PALETTE[0]},
        bgcolor=ELEVATED_BG,
        borderpad=4,
    )

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": (
            "<b>U.S. Treasury Yield Curves</b>"
            f"<br><span style='font-size:10px;color:{INK_MUTED}'>"
            "line-yield-curve · python · plotly · anyplot.ai</span>"
        ),
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": MATURITY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": ticks[MATURITY_YEARS],
        "ticktext": ticks[MATURITY],
        "type": "log",
        "showgrid": False,
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": INK_MUTED,
        "spikedash": "dot",
    },
    yaxis={
        "title": {"text": YIELD, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "ticksuffix": "%",
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": INK_MUTED,
        "spikedash": "dot",
    },
    legend={
        "title": {"text": CURVE, "font": {"size": 10, "color": INK_SOFT}},
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.99,
        "y": 0.02,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    margin={"l": 80, "r": 40, "t": 58, "b": 60},
    hovermode="x unified",
    hoverlabel={"font_size": 10, "namelength": -1},
    spikedistance=-1,
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
