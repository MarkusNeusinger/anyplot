"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.optimize import curve_fit


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per compound in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
RESPONSE_SEM = "Response SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
rng = np.random.default_rng(42)
concentrations = np.logspace(-9, -4, 8)
true_params = {  # bottom, top, EC50, Hill slope
    "Compound A": (5, 100, 1e-7, 1.2),
    "Compound B": (10, 95, 5e-7, 0.9),
}
rows = []
for name, (bottom_t, top_t, ec50_t, hill_t) in true_params.items():
    for conc in concentrations:
        expected = bottom_t + (top_t - bottom_t) / (1 + (ec50_t / conc) ** hill_t)
        replicates = expected + rng.normal(0, 3, 3)
        rows.append(
            {
                CONCENTRATION: conc,
                RESPONSE: replicates.mean(),
                COMPOUND: name,
                RESPONSE_SEM: replicates.std(ddof=1) / np.sqrt(len(replicates)),
            }
        )
df = pd.DataFrame(rows)


# Plot: reads only df and the constants above
def logistic_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


compounds = list(df[COMPOUND].unique())
log_lo = np.log10(df[CONCENTRATION].min()) - 0.5
log_hi = np.log10(df[CONCENTRATION].max()) + 0.2
conc_fine = np.logspace(log_lo, log_hi, 300)

fits = {}
for name in compounds:
    sub = df[df[COMPOUND] == name].dropna(subset=[CONCENTRATION, RESPONSE])
    guess = [sub[RESPONSE].min(), sub[RESPONSE].max(), sub[CONCENTRATION].median(), 1.0]
    bounds = ([-np.inf, -np.inf, 0, 0], np.inf)  # positive EC50 and Hill slope; trf also fits a few rows
    popt, pcov = curve_fit(logistic_4pl, sub[CONCENTRATION], sub[RESPONSE], p0=guess, bounds=bounds, maxfev=10000)
    fits[name] = (popt, np.sqrt(np.diag(pcov)))

y_lo = min(p[0] for p, _ in fits.values()) - 10
y_hi = max(p[1] for p, _ in fits.values()) + 15

fig = go.Figure()
trace_owner = []  # which compound each trace belongs to, for the dropdown
for i, name in enumerate(compounds):
    sub = df[df[COMPOUND] == name]
    (bottom, top, ec50, hill), perr = fits[name]
    color = IMPRINT_PALETTE[i]
    half_response = bottom + (top - bottom) / 2

    # 95% CI band on the first compound
    if i == 0:
        upper = logistic_4pl(conc_fine, bottom - perr[0], top + perr[1], ec50, hill)
        lower = logistic_4pl(conc_fine, bottom + perr[0], top - perr[1], ec50, hill)
        r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
        fill_alpha = 0.18 if THEME == "light" else 0.25
        fig.add_trace(
            go.Scatter(x=conc_fine, y=upper, mode="lines", line={"width": 0}, showlegend=False, hoverinfo="skip")
        )
        fig.add_trace(
            go.Scatter(
                x=conc_fine,
                y=lower,
                mode="lines",
                line={"width": 0},
                fill="tonexty",
                fillcolor=f"rgba({r},{g},{b},{fill_alpha})",
                showlegend=False,
                hoverinfo="skip",
            )
        )
        trace_owner += [name, name]

    # Fitted sigmoid curve
    fig.add_trace(
        go.Scatter(
            x=conc_fine,
            y=logistic_4pl(conc_fine, bottom, top, ec50, hill),
            mode="lines",
            name=f"{name} (EC₅₀ = {ec50:.2e} M)",
            line={"color": color, "width": 3},
            hovertemplate=f"<b>{name}</b><br>Conc: %{{x:.2e}} M<br>Response: %{{y:.1f}}%<extra></extra>",
        )
    )

    # Data points with SEM error bars
    fig.add_trace(
        go.Scatter(
            x=sub[CONCENTRATION],
            y=sub[RESPONSE],
            mode="markers",
            name=f"{name} data",
            marker={"size": 10, "color": color, "line": {"color": PAGE_BG, "width": 2}},
            error_y={"type": "data", "array": sub[RESPONSE_SEM], "visible": True, "color": color, "thickness": 2},
            showlegend=False,
            hovertemplate=(
                f"<b>{name}</b><br>Conc: %{{x:.2e}} M<br>Response: %{{y:.1f}} ± %{{error_y.array:.1f}}%<extra></extra>"
            ),
        )
    )
    trace_owner += [name, name]

    # EC50 dashed crosshair reference lines
    fig.add_shape(
        type="line", x0=ec50, x1=ec50, y0=y_lo, y1=half_response, line={"color": color, "width": 1.5, "dash": "dash"}
    )
    fig.add_shape(
        type="line",
        x0=10**log_lo,
        x1=ec50,
        y0=half_response,
        y1=half_response,
        line={"color": color, "width": 1.5, "dash": "dash"},
    )

    # EC50 annotation with arrow
    fig.add_annotation(
        x=np.log10(ec50),
        y=half_response + 5 + i * 8,
        text=f"<b>EC₅₀ = {ec50:.2e} M</b>",
        showarrow=True,
        arrowhead=2,
        arrowsize=1,
        arrowwidth=1.5,
        arrowcolor=color,
        ax=40 + i * 30,
        ay=-30 - i * 10,
        font={"size": 11, "color": color},
        bordercolor=color,
        borderwidth=1.5,
        borderpad=4,
        bgcolor=ELEVATED_BG,
    )

# Top and bottom asymptotes of the first compound's fit, dotted
first_bottom, first_top = fits[compounds[0]][0][:2]
for level, label, shift, x_off in [(first_top, "Top asymptote", 10, 3.5), (first_bottom, "Bottom asymptote", -12, 2.0)]:
    fig.add_shape(
        type="line",
        x0=10**log_lo,
        x1=10**log_hi,
        y0=level,
        y1=level,
        line={"color": INK_MUTED, "width": 1, "dash": "dot"},
    )
    fig.add_annotation(
        x=log_lo + x_off, y=level, text=label, showarrow=False, font={"size": 11, "color": INK_MUTED}, yshift=shift
    )

# Compound filter dropdown
buttons = [{"label": "Both Compounds", "method": "update", "args": [{"visible": [True] * len(trace_owner)}]}]
for name in compounds:
    buttons.append(
        {"label": f"{name} only", "method": "update", "args": [{"visible": [owner == name for owner in trace_owner]}]}
    )

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    title={
        "text": "<b>curve-dose-response · python · plotly · anyplot.ai</b>",
        "font": {"size": 16, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": CONCENTRATION, "font": {"size": 12, "color": INK}},
        "type": "log",
        "dtick": 1,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": False,
        "range": [log_lo, log_hi],
    },
    yaxis={
        "title": {"text": RESPONSE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 0.5,
        "range": [y_lo, y_hi],
        "zeroline": False,
        "showline": False,
    },
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "traceorder": "normal",
    },
    updatemenus=[
        {
            "type": "dropdown",
            "direction": "down",
            "showactive": True,
            "x": 0.99,
            "xanchor": "right",
            "y": 0.01,
            "yanchor": "bottom",
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "font": {"color": INK_SOFT, "size": 10},
            "buttons": buttons,
        }
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
