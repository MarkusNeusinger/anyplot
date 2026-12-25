""" anyplot.ai
line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
BRAND = "#009E73"  # Imprint palette position 1 — the curve is a single series

# Constants: a machine on springs with a tuned absorber attached, driven at speed r (in units of the tuned speed);
# A(r) = |(1 − r²) / ((MACHINE − r²)(1 − r²) − COUPLING)| is its amplitude in units of the static deflection
MACHINE = 1.2  # squared natural frequency of the machine alone, relative to the tuned speed squared
COUPLING = 0.2  # mass ratio of absorber to machine
R_MAX = 2.0  # largest speed shown
A_MAX = 6.4  # largest amplitude shown; the curve is cut off here next to each resonance
EPS = 1e-5  # distance from a resonance at which a piece of the curve ends (far outside the shown range of A)
FORMULA = f"A(r) = |(1 − r²) /<br>(({MACHINE:g} − r²)(1 − r²) − {COUPLING:g})|"
ROOT, MINIMUM, Y_INTERCEPT = "root", "local minimum", "y-intercept"
JOIN = " and "  # joins the names of a point that is several things at once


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


# Columns: set these to your table's column names
SEGMENT = "Segment"  # role: segment
SPEED = "Speed r (× tuned speed)"  # role: x
AMPLITUDE = "Amplitude A (× static deflection)"  # role: y
POINT = "Point"  # role: point

# Data: replace this block with your own table, for example df = pd.read_csv("function.csv")
numerator = np.poly1d([-1, 0, 1])
denominator = np.poly1d(np.polysub(np.polymul([-1, 0, MACHINE], [-1, 0, 1]), [COUPLING]))
resonances = sorted(float(z.real) for z in denominator.roots if abs(z.imag) < 1e-9 and 0 < z.real < R_MAX)
edges = [0.0, *resonances, R_MAX]
rows = []
for segment, (lo, hi) in enumerate(zip(edges[:-1], edges[1:], strict=True), start=1):
    lo_end = lo + EPS if segment > 1 else lo
    hi_end = hi - EPS if segment < len(edges) - 1 else hi
    r = lo_end + (hi_end - lo_end) * (0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, 500)))  # dense next to resonances
    amplitude = np.abs(numerator(r) / denominator(r))
    rows.append(pd.DataFrame({SEGMENT: segment, SPEED: r, AMPLITUDE: amplitude, POINT: None}))
    names = {}
    for root in numerator.roots:
        if abs(root.imag) < 1e-9 and lo <= root.real < hi and root.real > 0:
            names.setdefault(float(root.real), []).append(ROOT)
    low = int(np.argmin(amplitude))
    if 0 < low < len(r) - 1:  # a dip inside the piece: snap it to the root that causes it
        near = [k for k in names if abs(k - r[low]) < 0.01]
        names.setdefault(near[0] if near else float(r[low]), []).append(MINIMUM)
    if lo <= 0 < hi:
        names.setdefault(0.0, []).append(Y_INTERCEPT)
    for r_key, labels in names.items():
        value = 0.0 if ROOT in labels else abs(numerator(r_key) / denominator(r_key))
        rows.append(pd.DataFrame({SEGMENT: [segment], SPEED: [r_key], AMPLITUDE: [value], POINT: [JOIN.join(labels)]}))
df = pd.concat(rows, ignore_index=True).sort_values([SEGMENT, SPEED], kind="stable", ignore_index=True)


# Plot: reads only df and the constants above
is_key = df[POINT].fillna("").astype(str).str.strip() != ""
keys = df[is_key]
x_lo, x_hi = min(0.0, np.nanmin(df[SPEED])), max(0.0, np.nanmax(df[SPEED]))
x_pad = 0.12 * (x_hi - x_lo)
x_range = [x_lo - x_pad, x_hi + x_pad]
y_range = [-0.3 * A_MAX, A_MAX]
# The arrow symbol has its tip at the marker position, so each axis line ends exactly at its tip
x_tip = x_range[1] - 0.012 * (x_range[1] - x_range[0])
y_tip = y_range[1] - 0.02 * (y_range[1] - y_range[0])
# The resonances lie between the pieces of the curve
pieces = [piece for _, piece in df.groupby(SEGMENT, sort=True)]
asymptotes = [(a[SPEED].max() + b[SPEED].min()) / 2 for a, b in zip(pieces[:-1], pieces[1:], strict=True)]

fig = go.Figure()
# Axis lines first, so that markers and curve lie whole on top; arrowheads on the positive side
for xs, ys in [([x_range[0], x_tip], [0, 0]), ([0, 0], [y_range[0], y_tip])]:
    fig.add_trace(
        go.Scatter(x=xs, y=ys, mode="lines", line={"color": INK, "width": 2}, hoverinfo="skip", cliponaxis=False)
    )
fig.add_trace(
    go.Scatter(
        x=[x_tip, 0],
        y=[0, y_tip],
        mode="markers",
        marker={"symbol": "arrow", "size": 17, "angle": [90, 0], "color": INK},
        hoverinfo="skip",
        cliponaxis=False,
    )
)
for asymptote in asymptotes:
    fig.add_shape(
        type="line",
        x0=asymptote,
        x1=asymptote,
        y0=y_range[0],
        y1=y_range[1],
        layer="below",
        line={"color": INK_SOFT, "width": 2, "dash": "dash"},
        opacity=0.65,
    )
    fig.add_annotation(
        x=asymptote,
        y=0.5,
        text=f"r ≈ {asymptote:.2f}",
        showarrow=False,
        xanchor="right" if asymptote == asymptotes[0] else "left",
        xshift=-6 if asymptote == asymptotes[0] else 6,
        font={"size": 13, "color": INK_SOFT},
    )

for _, piece in df.groupby(SEGMENT, sort=True):
    fig.add_trace(
        go.Scatter(
            x=piece[SPEED],
            y=piece[AMPLITUDE],
            mode="lines",
            line={"color": BRAND, "width": 4.5, "simplify": False},
            hovertemplate=f"{SPEED}: %{{x:.2f}}<br>{AMPLITUDE}: %{{y:.2f}}<extra></extra>",
        )
    )
fig.add_trace(
    go.Scatter(
        x=keys[SPEED],
        y=keys[AMPLITUDE],
        mode="markers",
        marker={"size": 15, "color": BRAND, "line": {"color": PAGE_BG, "width": 2}},
        customdata=keys[POINT],
        hovertemplate="%{customdata}<br>(%{x:.2f}, %{y:.2f})<extra></extra>",
    )
)

# Labels: name and coordinates of each key point; the root sits on the axis, so its label goes below it
for _, point in keys.iterrows():
    text = f"{point[POINT]} ({fmt(point[SPEED])}, {fmt(point[AMPLITUDE])})"
    if JOIN in point[POINT]:
        # One name per line, so that the label fits between two asymptotes
        names = point[POINT].replace(JOIN, f"{JOIN.rstrip()}<br>")
        text = f"{names}<br>({fmt(point[SPEED])}, {fmt(point[AMPLITUDE])})"
    ax, ay = (0, 62) if point[AMPLITUDE] == 0 else (95, -48)
    fig.add_annotation(
        x=point[SPEED],
        y=point[AMPLITUDE],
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

# Axis names beside the arrowheads: the speed right of the horizontal tip, the amplitude right of the vertical one;
# the horizontal axis itself is the line A = 0
fig.add_annotation(
    x=x_tip,
    y=0,
    text=SPEED.replace(" (", "<br>("),
    showarrow=False,
    xanchor="left",
    yanchor="middle",
    align="left",
    xshift=10,
    font={"size": 15, "color": INK},
)
fig.add_annotation(
    x=0,
    y=y_tip,
    text=AMPLITUDE.replace(" (", "<br>("),
    showarrow=False,
    xanchor="left",
    yanchor="top",
    xshift=14,
    font={"size": 15, "color": INK},
)
fig.add_annotation(
    x=0,
    y=0,
    text="A = 0",
    showarrow=False,
    xanchor="right",
    yanchor="bottom",
    xshift=-8,
    yshift=3,
    font={"size": 13, "color": INK_SOFT},
)
# Formula in the free upper right, away from the curve and the axes
fig.add_annotation(
    x=x_hi,
    y=0.86 * A_MAX,
    text=FORMULA,
    showarrow=False,
    xanchor="right",
    yanchor="middle",
    align="left",
    font={"size": 13, "color": INK},
)

# Style
title = "Vibration with a Tuned Absorber · line-function-cartesian · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 30, "r": 140, "t": 60, "b": 30},  # the right margin holds the speed name
    title={"text": title, "font": {"size": round(16 * 67 / len(title)), "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    xaxis={
        "range": x_range,
        "anchor": "free",
        "position": (0 - y_range[0]) / (y_range[1] - y_range[0]),
        "tickvals": nice_ticks(x_lo, x_range[1], avoid=[*keys.loc[keys[AMPLITUDE] == 0, SPEED], *asymptotes]),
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
        "tickvals": nice_ticks(0.0, y_range[1], avoid=keys.loc[keys[SPEED] == 0, AMPLITUDE]),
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
