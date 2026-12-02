"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.optimize import curve_fit
from scipy.stats import t as t_dist


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def logistic_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
concentrations = np.logspace(-9, -4, 10)
compound_params = {
    "Atorvastatin": {"bottom": 5, "top": 95, "ec50": 1e-7, "hill": 1.2},
    "Simvastatin": {"bottom": 8, "top": 88, "ec50": 3e-6, "hill": 1.8},
}
rows = []
for name, params in compound_params.items():
    true_response = logistic_4pl(concentrations, params["bottom"], params["top"], params["ec50"], params["hill"])
    replicates = true_response + np.random.normal(0, 3, size=(5, len(concentrations)))
    sems = replicates.std(axis=0, ddof=1) / np.sqrt(5)
    for c, m, s in zip(concentrations, replicates.mean(axis=0), sems, strict=True):
        rows.append({CONCENTRATION: c, RESPONSE: m, COMPOUND: name, SEM: s})
df = pd.DataFrame(rows)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LOG_CONC = f"log₁₀ {CONCENTRATION}"
df[LOG_CONC] = np.log10(df[CONCENTRATION])
df["lower"] = df[RESPONSE] - df[SEM]
df["upper"] = df[RESPONSE] + df[SEM]
compounds = list(df[COMPOUND].unique())

# Fit a 4PL curve per compound; 95% CI by the delta method
x_lo, x_hi = df[LOG_CONC].min() - 0.5, df[LOG_CONC].max() + 0.5
x_smooth = np.logspace(x_lo, x_hi, 200)
fit_rows, ci_rows, ref_rows = [], [], []
for name in compounds:
    group = df[df[COMPOUND] == name].dropna(subset=[CONCENTRATION, RESPONSE])
    xdata = group[CONCENTRATION].values
    ydata = group[RESPONSE].values
    mid = np.argmin(np.abs(ydata - (ydata.min() + ydata.max()) / 2))
    p0 = [ydata.min(), ydata.max(), xdata[mid], 1.0]
    popt, pcov = curve_fit(logistic_4pl, xdata, ydata, p0=p0, bounds=([-np.inf, -np.inf, 0, 0], np.inf), maxfev=10000)
    bottom_fit, top_fit, ec50_fit, hill_fit = popt
    y_smooth = logistic_4pl(x_smooth, *popt)

    t_val = t_dist.ppf(0.975, max(len(xdata) - len(popt), 1))
    ratio = (ec50_fit / x_smooth) ** hill_fit
    denom = 1 + ratio
    jacobian = np.column_stack(
        [
            1 - 1 / denom,
            1 / denom,
            -(top_fit - bottom_fit) * hill_fit * ratio / (ec50_fit * denom**2),
            -(top_fit - bottom_fit) * ratio * np.log(ec50_fit / x_smooth) / denom**2,
        ]
    )
    pred_se = np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", jacobian, pcov, jacobian), 0))
    for xs, ys, se in zip(x_smooth, y_smooth, pred_se, strict=True):
        fit_rows.append({LOG_CONC: np.log10(xs), RESPONSE: ys, COMPOUND: name})
        ci_rows.append({LOG_CONC: np.log10(xs), "lower": ys - t_val * se, "upper": ys + t_val * se, COMPOUND: name})

    ref_rows.append(
        {
            COMPOUND: name,
            LOG_CONC: np.log10(ec50_fit),
            "half": (bottom_fit + top_fit) / 2,
            "bottom": bottom_fit,
            "top": top_fit,
            "label": f"EC₅₀ = {ec50_fit:.1e} M",
            "x_left": x_lo,
            "y_floor": 0.0,
        }
    )

df_fit = pd.DataFrame(fit_rows)
df_ci = pd.DataFrame(ci_rows)
df_ref = pd.DataFrame(ref_rows)

y_top = max(df["upper"].max(), df_ci["upper"].max()) * 1.08
field_x = LOG_CONC.translate(ESCAPE)
field_y = RESPONSE.translate(ESCAPE)
field_c = COMPOUND.translate(ESCAPE)

# One explicit color scale shared by every layer
color_scale = alt.Scale(domain=compounds, range=IMPRINT_PALETTE)
color_no_legend = alt.Color(field_c, type="nominal", scale=color_scale, legend=None)
color_with_legend = alt.Color(field_c, type="nominal", scale=color_scale, legend=alt.Legend(title=COMPOUND))

# Nearest-point hover selection
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[field_x], empty=False)

base_x = alt.X(
    field_x,
    type="quantitative",
    title=LOG_CONC,
    scale=alt.Scale(domain=[x_lo, x_hi]),
    axis=alt.Axis(values=list(range(int(np.ceil(x_lo)), int(np.floor(x_hi)) + 1))),
)
base_y = alt.Y(field_y, type="quantitative", title=RESPONSE, scale=alt.Scale(domain=[0, y_top]))

# 95% CI shaded bands
ci_band = (
    alt.Chart(df_ci)
    .mark_area(opacity=0.22)
    .encode(x=alt.X(field_x, type="quantitative"), y=alt.Y("lower:Q"), y2="upper:Q", color=color_no_legend)
)

# Fitted 4PL curves, which also carry the legend
fitted_lines = (
    alt.Chart(df_fit)
    .mark_line(strokeWidth=2.5)
    .encode(x=alt.X(field_x, type="quantitative"), y=base_y, color=color_with_legend)
)

# SEM error bars
error_bars = (
    alt.Chart(df)
    .mark_rule(strokeWidth=1.5)
    .encode(x=alt.X(field_x, type="quantitative"), y=alt.Y("lower:Q"), y2="upper:Q", color=color_no_legend)
)

# Invisible hover capture layer
select_layer = (
    alt.Chart(df)
    .mark_point(size=200, opacity=0)
    .encode(x=alt.X(field_x, type="quantitative"), y=alt.Y(field_y, type="quantitative"))
    .add_params(nearest)
)

# Hover crosshair
hover_rule = (
    alt.Chart(df)
    .mark_rule(strokeWidth=1, color=INK_MUTED, strokeDash=[3, 3])
    .encode(x=alt.X(field_x, type="quantitative"))
    .transform_filter(nearest)
)

# Data points with hover-size interaction and tooltips
data_points = (
    alt.Chart(df)
    .mark_point(filled=True, stroke=PAGE_BG, strokeWidth=1)
    .encode(
        x=base_x,
        y=base_y,
        color=color_no_legend,
        size=alt.condition(nearest, alt.value(160), alt.value(90)),
        tooltip=[
            alt.Tooltip(field_c, type="nominal", title=COMPOUND),
            alt.Tooltip(field_x, type="quantitative", title=LOG_CONC, format=".2f"),
            alt.Tooltip(field_y, type="quantitative", title=RESPONSE, format=".1f"),
            alt.Tooltip(SEM.translate(ESCAPE), type="quantitative", title=SEM, format=".2f"),
        ],
    )
)

# EC50 reference lines as an "L": left edge to the EC50, and the EC50 down to the axis
ec50_hlines = (
    alt.Chart(df_ref)
    .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, opacity=0.5)
    .encode(x=alt.X("x_left:Q"), x2=field_x, y=alt.Y("half:Q"), color=color_no_legend)
)
ec50_vlines = (
    alt.Chart(df_ref)
    .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, opacity=0.5)
    .encode(x=alt.X(field_x, type="quantitative"), y=alt.Y("y_floor:Q"), y2="half:Q", color=color_no_legend)
)

# Top and bottom asymptote guides
asymptote_top = (
    alt.Chart(df_ref)
    .mark_rule(strokeDash=[3, 3], strokeWidth=1, opacity=0.4)
    .encode(y=alt.Y("top:Q"), color=color_no_legend)
)
asymptote_bottom = (
    alt.Chart(df_ref)
    .mark_rule(strokeDash=[3, 3], strokeWidth=1, opacity=0.4)
    .encode(y=alt.Y("bottom:Q"), color=color_no_legend)
)

# EC50 value labels, offset above the intersection
ec50_labels = (
    alt.Chart(df_ref)
    .mark_text(fontSize=12, fontWeight="bold", align="left", dx=14, dy=-12)
    .encode(x=alt.X(field_x, type="quantitative"), y=alt.Y("half:Q"), text=alt.Text("label:N"), color=color_no_legend)
)

# Layers span four DataFrames, so each keeps its own color scale; the explicit range keeps them identical
chart = (
    (
        ci_band
        + asymptote_top
        + asymptote_bottom
        + ec50_hlines
        + ec50_vlines
        + fitted_lines
        + error_bars
        + data_points
        + ec50_labels
        + select_layer
        + hover_rule
    )
    .resolve_scale(color="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "curve-dose-response · python · altair · anyplot.ai",
            subtitle="4-Parameter Logistic Fit with 95% Confidence Intervals",
            fontSize=16,
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            color=INK,
            anchor="start",
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        gridColor=INK,
        gridOpacity=0.12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
    )
    .configure_legend(
        titleFontSize=10,
        labelFontSize=10,
        symbolSize=80,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Keep the canvas exact: scale an overshoot down, centre a shortfall on the page color (never crop)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
