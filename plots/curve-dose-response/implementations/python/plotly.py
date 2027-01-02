"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Constants
CI_Z = 1.96  # two-sided 95 % interval

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
concentrations = np.logspace(-9, -4, 8)
compounds = {
    # name: (EC50, Hill slope, top plateau, bottom plateau) of the simulated assay
    "Agonist 1": (1e-7, 1.2, 100, 5),
    "Agonist 2": (5e-7, 0.9, 95, 10),
}
rows = []
for name, (ec50_sim, hill_sim, top_sim, bottom_sim) in compounds.items():
    for conc in concentrations:
        expected = bottom_sim + (top_sim - bottom_sim) / (1 + (ec50_sim / conc) ** hill_sim)
        replicates = expected + np.random.normal(0, 3, 3)
        rows.append(
            {
                CONCENTRATION: conc,
                RESPONSE: np.mean(replicates),
                COMPOUND: name,
                SEM: np.std(replicates, ddof=1) / np.sqrt(3),
            }
        )
df = pd.DataFrame(rows)


# Plot: reads only df and the constants above
def logistic_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


log_lo = np.log10(df[CONCENTRATION].min()) - 0.5
log_hi = np.log10(df[CONCENTRATION].max()) + 0.2
conc_fine = np.logspace(log_lo, log_hi, 300)
y_floor = df[RESPONSE].min() - 15
y_ceiling = df[RESPONSE].max() + 20

fig = go.Figure()

for i, (name, rows_i) in enumerate(df.groupby(COMPOUND, sort=False)):
    color = IMPRINT_PALETTE[i]
    x_obs = rows_i[CONCENTRATION].to_numpy()
    y_obs = rows_i[RESPONSE].to_numpy()
    seen = ~(np.isnan(x_obs) | np.isnan(y_obs))  # a missing value is skipped, not filled
    start = [np.nanmin(y_obs), np.nanmax(y_obs), np.sqrt(np.nanmin(x_obs) * np.nanmax(x_obs)), 1.0]
    if seen.sum() > len(start):
        popt, pcov = curve_fit(logistic_4pl, x_obs[seen], y_obs[seen], p0=start, maxfev=10000)
    else:  # too few points to fit four parameters: draw the starting curve without a band
        popt, pcov = np.array(start), np.zeros((len(start), len(start)))
    bottom, top, ec50, hill = popt
    fitted_curve = logistic_4pl(conc_fine, *popt)
    half_response = bottom + (top - bottom) / 2

    # 95 % confidence band of the fit from the full covariance (delta method)
    if i == 0:
        grad = np.empty((len(conc_fine), len(popt)))
        for k in range(len(popt)):
            step = 1e-6 * max(abs(popt[k]), 1e-12)
            shifted = popt.copy()
            shifted[k] += step
            grad[:, k] = (logistic_4pl(conc_fine, *shifted) - fitted_curve) / step
        fit_se = np.sqrt(np.einsum("ij,jk,ik->i", grad, pcov, grad))
        r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
        fill_alpha = 0.22 if THEME == "light" else 0.3

        fig.add_trace(
            go.Scatter(
                x=conc_fine,
                y=fitted_curve + CI_Z * fit_se,
                mode="lines",
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
                legendgroup=name,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=conc_fine,
                y=fitted_curve - CI_Z * fit_se,
                mode="lines",
                line={"width": 0},
                fill="tonexty",
                fillcolor=f"rgba({r},{g},{b},{fill_alpha})",
                name=f"{name} 95% CI",
                hoverinfo="skip",
                legendgroup=name,
            )
        )
        # Top and bottom asymptotes at this curve's fitted plateaus, as traces of the compound
        for level, label, x_text, position in (
            (top, "Top asymptote", ec50, "top center"),
            (bottom, "Bottom asymptote", conc_fine[-1], "bottom left"),
        ):
            fig.add_trace(
                go.Scatter(
                    x=[conc_fine[0], conc_fine[-1]],
                    y=[level, level],
                    mode="lines",
                    line={"color": INK_MUTED, "width": 1.5, "dash": "dash"},
                    showlegend=False,
                    hoverinfo="skip",
                    legendgroup=name,
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=[x_text],
                    y=[level],
                    mode="text",
                    text=[f"{label} ({name})"],
                    textposition=position,
                    textfont={"size": 10, "color": INK_MUTED},
                    showlegend=False,
                    hoverinfo="skip",
                    legendgroup=name,
                )
            )

    # Fitted sigmoid curve
    fig.add_trace(
        go.Scatter(
            x=conc_fine,
            y=fitted_curve,
            mode="lines",
            name=f"{name} (EC₅₀ = {ec50:.2e} M)",
            line={"color": color, "width": 3},
            legendgroup=name,
            hovertemplate=f"<b>{name}</b><br>Conc: %{{x:.2e}} M<br>Response: %{{y:.1f}}%<extra></extra>",
        )
    )

    # Data points with SEM error bars
    fig.add_trace(
        go.Scatter(
            x=x_obs,
            y=y_obs,
            mode="markers",
            name=f"{name} data",
            marker={"size": 7, "color": color, "line": {"color": PAGE_BG, "width": 1.5}},
            error_y={"type": "data", "array": rows_i[SEM].to_numpy(), "visible": True, "color": color, "thickness": 2},
            showlegend=False,
            legendgroup=name,
            hovertemplate=(
                f"<b>{name}</b><br>Conc: %{{x:.2e}} M<br>Response: %{{y:.1f}} ± %{{error_y.array:.1f}}%<extra></extra>"
            ),
        )
    )

    # EC50 dashed crosshair, meeting the curve at its half-maximal response (one trace, so it hides with its compound)
    fig.add_trace(
        go.Scatter(
            x=[ec50, ec50, conc_fine[0]],
            y=[y_floor, half_response, half_response],
            mode="lines",
            line={"color": color, "width": 1.5, "dash": "dash"},
            showlegend=False,
            hoverinfo="skip",
            legendgroup=name,
        )
    )

    # EC50 label beside the foot of its vertical line, clear of curves and points
    fig.add_trace(
        go.Scatter(
            x=[ec50],
            y=[y_floor],
            mode="text",
            text=[f"<b>EC₅₀ = {ec50:.2e} M</b>"],
            textposition="top left" if i == 0 else "top right",
            textfont={"size": 10, "color": INK},
            showlegend=False,
            hoverinfo="skip",
            legendgroup=name,
        )
    )

# Dropdown filter: one button per compound plus "all"; every trace belongs to a compound through its legend group
owner = [trace.legendgroup for trace in fig.data]
names = list(dict.fromkeys(owner))
buttons = [{"label": "All compounds", "method": "update", "args": [{"visible": [True] * len(owner)}]}]
for name in names:
    buttons.append(
        {
            "label": f"{name} only",
            "method": "update",
            "args": [{"visible": [trace_owner == name for trace_owner in owner]}],
        }
    )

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
        "range": [y_floor, y_ceiling],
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
            "x": 1.0,
            "xanchor": "right",
            "y": 1.02,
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
