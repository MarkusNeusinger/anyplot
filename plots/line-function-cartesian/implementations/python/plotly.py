""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
BRAND = "#009E73"  # Imprint palette position 1 — the curve is a single series

# Constants: the profit model of a home candle workshop, P(q) = price·q − wear·q² − fixed costs;
# from BREAK candles per week on, a second rented melting pot adds EXTRA_COST to the fixed costs
PRICE = 10.0  # selling price per candle ($)
WEAR = 0.12  # rising cost of wax, wicks and time per extra candle ($ per candle²)
FIXED_COST = 80.0  # weekly market stall and tools ($)
EXTRA_COST = 150.0  # weekly rent of the second melting pot ($)
BREAK = 50.0  # candles per week one melting pot can handle
Q_MAX = 80.0  # largest weekly output shown
FORMULAS = {
    1: f"P(q) = {PRICE:g}q − {WEAR:g}q² − {FIXED_COST:g}   for q < {BREAK:g}",
    2: f"P(q) = {PRICE:g}q − {WEAR:g}q² − {FIXED_COST + EXTRA_COST:g}   for q ≥ {BREAK:g}",
}
ROOT, MAXIMUM, MINIMUM, Y_INTERCEPT = "root", "maximum", "minimum", "y-intercept"
OPEN_END, FILLED_END = "open end", "filled end"


def fmt(value):
    """Round to two decimals (two significant digits below 0.01), drop zero decimals, real minus."""
    if not np.isfinite(value):
        return "?"
    rounded = float(f"{value:.2g}") if 0 < abs(value) < 0.01 else round(value, 2)
    text = f"{rounded:g}" if rounded != int(rounded) else f"{int(rounded)}"
    return text.replace("-", "−")


def nice_ticks(lo, hi, avoid):
    """Ticks on a 1-2-5 step, about eight labels, without 0 and without ticks next to points on the axis."""
    raw = (hi - lo) / 8
    step = min((m * 10 ** np.floor(np.log10(raw)) for m in (1, 2, 5, 10)), key=lambda s: abs(s - raw))
    ticks = np.arange(np.ceil(lo / step) * step, hi, step)
    keep = [t for t in ticks if abs(t) > step / 2 and lo + step / 2 < t < hi - step / 2]
    return [t for t in keep if all(abs(t - a) > 0.3 * step for a in avoid)]


def local_slope(xs, ys, x):
    """Slope of a sampled curve at the sample nearest to x, 0 where fewer than two samples exist."""
    if len(xs) < 2:
        return 0.0
    return np.gradient(ys, xs)[np.argmin(np.abs(xs - x))]


# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
CANDLES = "q (candles per week)"  # role: x
PROFIT = "P (profit, $ per week)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("function.csv")
pieces = [(1, 0.0, BREAK, FIXED_COST), (2, BREAK, Q_MAX, FIXED_COST + EXTRA_COST)]
rows = []
for segment, q_start, q_end, fixed in pieces:
    coeffs = [-WEAR, PRICE, -fixed]
    q = np.linspace(q_start, q_end, 400)
    rows.append(pd.DataFrame({SEGMENT: segment, CANDLES: q, PROFIT: np.polyval(coeffs, q), POINT: None}))
    names = {}
    for root in np.roots(coeffs):
        if abs(root.imag) < 1e-9 and q_start <= root.real < q_end:
            names.setdefault(float(root.real), []).append(ROOT)
    vertex = PRICE / (2 * WEAR)
    if q_start <= vertex < q_end:
        names.setdefault(vertex, []).append(MAXIMUM)
    if q_start <= 0 < q_end:
        names.setdefault(0.0, []).append(Y_INTERCEPT)
    if segment == 1:
        names.setdefault(q_end, []).append(OPEN_END)
    else:
        names.setdefault(q_start, []).append(FILLED_END)
    for q_key, labels in names.items():
        profit = 0.0 if ROOT in labels else np.polyval(coeffs, q_key)
        rows.append(
            pd.DataFrame({SEGMENT: [segment], CANDLES: [q_key], PROFIT: [profit], POINT: [" and ".join(labels)]})
        )
df = pd.concat(rows, ignore_index=True).sort_values([SEGMENT, CANDLES], kind="stable", ignore_index=True)


# Plot: reads only df and the constants above
is_key = df[POINT].fillna("").astype(str).str.strip() != ""
curve = df[~is_key]
keys = df[is_key]
x_lo, x_hi = min(0.0, np.nanmin(df[CANDLES])), max(0.0, np.nanmax(df[CANDLES]))
y_lo, y_hi = min(0.0, np.nanmin(df[PROFIT])), max(0.0, np.nanmax(df[PROFIT]))
x_pad, y_span = 0.09 * (x_hi - x_lo), y_hi - y_lo
x_range = [x_lo - x_pad, x_hi + x_pad]
y_range = [y_lo - 0.1 * y_span, y_hi + 0.28 * y_span]

fig = go.Figure()
for segment, piece in curve.groupby(SEGMENT, sort=False):
    fig.add_trace(
        go.Scatter(
            x=piece[CANDLES],
            y=piece[PROFIT],
            mode="lines",
            line={"color": BRAND, "width": 4.5, "simplify": False},
            name=f"{SEGMENT} {segment}",
            hovertemplate=f"{CANDLES}: %{{x:.1f}}<br>{PROFIT}: %{{y:.1f}}<extra></extra>",
        )
    )
    # Formula of each piece below its middle, running downhill-free: rightwards on a rising piece, leftwards on a falling one
    mid = piece.iloc[len(piece) // 2]
    slope = local_slope(piece[CANDLES].to_numpy(float), piece[PROFIT].to_numpy(float), mid[CANDLES])
    if segment in FORMULAS:
        fig.add_annotation(
            x=mid[CANDLES],
            y=mid[PROFIT],
            text=FORMULAS[segment],
            showarrow=False,
            xanchor="left" if slope > 0 else "right",
            yanchor="top",
            yshift=-26,
            font={"size": 13, "color": INK},
        )

is_open = keys[POINT].str.contains(OPEN_END, regex=False)
for hollow, group in keys.groupby(is_open):
    fig.add_trace(
        go.Scatter(
            x=group[CANDLES],
            y=group[PROFIT],
            mode="markers",
            marker={
                "size": 15,
                "color": PAGE_BG if hollow else BRAND,
                "line": {"color": BRAND if hollow else PAGE_BG, "width": 3.5 if hollow else 2},
            },
            customdata=group[POINT],
            hovertemplate="%{customdata}<br>(%{x:.2f}, %{y:.2f})<extra></extra>",
        )
    )

# Labels: names and coordinates of each key point, set off the curve by the curve's own slope
for _, point in keys.iterrows():
    piece = curve[curve[SEGMENT] == point[SEGMENT]].dropna(subset=[CANDLES, PROFIT])
    coords = f"({fmt(point[CANDLES])}, {fmt(point[PROFIT])})"
    is_end = OPEN_END in point[POINT] or FILLED_END in point[POINT]
    text = coords if is_end else f"{point[POINT]} {coords}"
    if MAXIMUM in point[POINT]:
        ax, ay = 0, -45
    elif MINIMUM in point[POINT]:
        ax, ay = 0, 60
    elif is_end:
        ends_piece = piece.empty or point[CANDLES] >= piece[CANDLES].max()
        ax, ay = (75, 0) if ends_piece else (-75, 0)
    else:
        slope = local_slope(piece[CANDLES].to_numpy(float), piece[PROFIT].to_numpy(float), point[CANDLES])
        ax, ay = (85, 55) if slope >= 0 else (85, -55)
    fig.add_annotation(
        x=point[CANDLES],
        y=point[PROFIT],
        text=text,
        ax=ax,
        ay=ay,
        showarrow=True,
        arrowhead=0,
        arrowwidth=1,
        arrowcolor=INK_SOFT,
        standoff=9,
        font={"size": 13, "color": INK},
        bgcolor=PAGE_BG,
        borderpad=3,
    )

# Axes: lines through the origin across the whole plot area, arrowheads on the positive side
for x0, y0, x1, y1 in [(x_range[0], 0, x_range[1], 0), (0, y_range[0], 0, y_range[1])]:
    fig.add_annotation(
        x=x1,
        y=y1,
        ax=x0,
        ay=y0,
        xref="x",
        yref="y",
        axref="x",
        ayref="y",
        text="",
        showarrow=True,
        arrowhead=2,
        arrowsize=1.4,
        arrowwidth=2,
        arrowcolor=INK,
    )
fig.add_annotation(
    x=x_range[1],
    y=0,
    text=CANDLES,
    showarrow=False,
    xanchor="right",
    yanchor="bottom",
    yshift=10,
    font={"size": 15, "color": INK},
)
fig.add_annotation(
    x=0,
    y=y_range[1],
    text=PROFIT,
    showarrow=False,
    xanchor="left",
    yanchor="top",
    xshift=14,
    font={"size": 15, "color": INK},
)

# Style
title = "Candle Workshop Profit · line-function-cartesian · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 30, "r": 30, "t": 60, "b": 30},
    title={"text": title, "font": {"size": round(16 * 67 / len(title)), "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    xaxis={
        "range": x_range,
        "anchor": "free",
        "position": (0 - y_range[0]) / (y_range[1] - y_range[0]),
        "tickvals": nice_ticks(*x_range, avoid=keys.loc[keys[PROFIT] == 0, CANDLES]),
        "tickfont": {"size": 11, "color": INK_SOFT},
        "ticks": "",
        "showline": False,
        "zeroline": False,
        "gridcolor": GRID,
    },
    yaxis={
        "range": y_range,
        "anchor": "free",
        "position": (0 - x_range[0]) / (x_range[1] - x_range[0]),
        "tickvals": nice_ticks(*y_range, avoid=keys.loc[keys[CANDLES] == 0, PROFIT]),
        "tickfont": {"size": 11, "color": INK_SOFT},
        "ticklabelstandoff": 6,
        "ticks": "",
        "showline": False,
        "zeroline": False,
        "gridcolor": GRID,
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
