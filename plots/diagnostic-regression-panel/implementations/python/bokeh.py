""" anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-05
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.layouts import column, gridplot
from bokeh.models import Label, Range1d, Span
from bokeh.plotting import figure, output_file, save
from scipy.stats import probplot
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from sklearn.linear_model import LinearRegression
from statsmodels.nonparametric.smoothers_lowess import lowess


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("model_diagnostics.csv")
# Drug-response study: standardised predictors give controlled leverage
np.random.seed(42)
n = 200
log_dose = np.random.normal(0, 1, n)
body_mass = np.random.normal(0, 1, n)
age_std = np.random.normal(0, 1, n)

# Two points 2.5-3 SD from the centre of predictor space: high leverage
log_dose[0], body_mass[0], age_std[0] = 3.0, 2.5, -2.0
log_dose[1], body_mass[1], age_std[1] = -2.8, -2.2, 2.5

X = np.column_stack([log_dose, body_mass, age_std])
X_design = np.column_stack([np.ones(n), X])
response = 50 + 8 * log_dose - 5 * body_mass + 3 * age_std + np.random.normal(0, 4.0, n)
response[0] += 14.0  # large residual at high leverage: Cook's D above 0.5
response[1] -= 11.0  # moderate residual at moderate leverage
response[70] += 10.0  # residual outlier at low leverage

fit = LinearRegression().fit(X, response)
resid = response - fit.predict(X)
hat = np.diag(X_design @ np.linalg.inv(X_design.T @ X_design) @ X_design.T)
n_params = X_design.shape[1]
std_resid = resid / np.sqrt(np.sum(resid**2) / (n - n_params) * (1 - hat))
df = pd.DataFrame(
    {
        FITTED: fit.predict(X),
        RESIDUALS: resid,
        STD_RESIDUALS: std_resid,
        LEVERAGE: hat,
        COOKS_D: std_resid**2 * hat / (n_params * (1 - hat)),
    }
)

# Plot: reads only df and the constants above
n_obs = len(df)
n_params = int(round(df[LEVERAGE].sum()))  # the hat values sum to the number of model parameters
sqrt_abs_std = np.sqrt(np.abs(df[STD_RESIDUALS]))
lowess_1 = lowess(df[RESIDUALS], df[FITTED], frac=0.5, return_sorted=True)
lowess_3 = lowess(sqrt_abs_std, df[FITTED], frac=0.5, return_sorted=True)

# Q-Q: theoretical normal quantile of every observation
(theory_sorted, _), _ = probplot(df[STD_RESIDUALS], dist="norm")
theory = np.empty(n_obs)
theory[np.argsort(df[STD_RESIDUALS].to_numpy())] = theory_sorted
qq_ends = np.array([theory.min(), theory.max()])

# Cook's distance contours for the leverage panel, mirrored around zero
lev_lo, lev_hi = df[LEVERAGE].min() * 0.9, df[LEVERAGE].max() * 2.0
lev_grid = np.linspace(lev_lo, lev_hi, 300)
cook_levels = [(0.5, "dashed"), (1.0, "dotted")]
cook_curves = {lvl: np.sqrt(lvl * n_params * (1 - lev_grid) / lev_grid) for lvl, _ in cook_levels}
lev_ylim = max(df[STD_RESIDUALS].abs().max() * 1.15, cook_curves[1.0][-1] * 1.05)

# The few most influential observations get their index as a label in every panel
top3 = df[COOKS_D].nlargest(3).index

# Panels: (title, x values, y values, x label, y label, label offset and alignment)
panels = [
    ("Residuals vs Fitted", df[FITTED], df[RESIDUALS], FITTED, RESIDUALS, (10, 8, "left")),
    ("Normal Q-Q", pd.Series(theory), df[STD_RESIDUALS], "Theoretical quantiles", STD_RESIDUALS, (-10, 8, "right")),
    ("Scale-Location", df[FITTED], sqrt_abs_std, FITTED, f"√|{STD_RESIDUALS}|", (-10, 8, "right")),
    ("Residuals vs Leverage", df[LEVERAGE], df[STD_RESIDUALS], LEVERAGE, STD_RESIDUALS, (10, 8, "left")),
]

W, H = 3200, 1800
HEADER_H = 120
PW, PH = W // 2, (H - HEADER_H) // 2

plots = []
for title, xs, ys, xlabel, ylabel, (label_dx, label_dy, label_align) in panels:
    p = figure(
        width=PW,
        height=PH,
        title=title,
        x_axis_label=xlabel,
        y_axis_label=ylabel,
        background_fill_color=PAGE_BG,
        border_fill_color=PAGE_BG,
        outline_line_color=None,
        toolbar_location=None,
        min_border_left=130,
        min_border_bottom=100,
        min_border_top=20,
        min_border_right=40,
    )
    p.title.text_font_size = "30pt"
    p.title.text_color = INK
    p.title.text_font_style = "bold"
    p.xaxis.axis_label_text_font_size = "24pt"
    p.yaxis.axis_label_text_font_size = "24pt"
    p.xaxis.major_label_text_font_size = "24pt"
    p.yaxis.major_label_text_font_size = "24pt"
    p.xaxis.axis_label_text_font_style = "normal"
    p.yaxis.axis_label_text_font_style = "normal"
    p.xaxis.axis_label_text_color = INK
    p.yaxis.axis_label_text_color = INK
    p.xaxis.major_label_text_color = INK_SOFT
    p.yaxis.major_label_text_color = INK_SOFT
    p.xaxis.axis_line_color = INK_SOFT
    p.yaxis.axis_line_color = INK_SOFT
    p.xaxis.major_tick_line_color = INK_SOFT
    p.yaxis.major_tick_line_color = INK_SOFT
    p.xaxis.minor_tick_line_color = None
    p.yaxis.minor_tick_line_color = None
    p.xgrid.grid_line_color = INK
    p.ygrid.grid_line_color = INK
    p.xgrid.grid_line_alpha = 0.10
    p.ygrid.grid_line_alpha = 0.10

    p.scatter(xs, ys, color=IMPRINT_PALETTE[0], size=11, alpha=0.65, line_color=PAGE_BG, line_width=0.5)
    for idx in top3:
        p.add_layout(
            Label(
                x=float(xs[idx]),
                y=float(ys[idx]),
                text=str(idx),
                text_font_size="24pt",
                text_font_style="bold",
                text_color=INK,
                text_align=label_align,
                x_offset=label_dx,
                y_offset=label_dy,
            )
        )
    plots.append(p)

p_resid, p_qq, p_scale, p_lev = plots

# Reference elements per panel
p_resid.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_dash="dashed", line_width=2))
p_resid.line(lowess_1[:, 0], lowess_1[:, 1], color=IMPRINT_PALETTE[1], line_width=4, legend_label="LOWESS smoother")
p_qq.line(qq_ends, qq_ends, color=IMPRINT_PALETTE[1], line_width=3, line_dash="dashed", legend_label="45° reference")
p_scale.line(lowess_3[:, 0], lowess_3[:, 1], color=IMPRINT_PALETTE[1], line_width=4, legend_label="LOWESS smoother")
p_lev.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_dash="dashed", line_width=2))
p_lev.x_range = Range1d(lev_lo, lev_hi)
p_lev.y_range = Range1d(-lev_ylim, lev_ylim)
for level, dash in cook_levels:
    p_lev.line(
        lev_grid,
        cook_curves[level],
        color=IMPRINT_PALETTE[2],
        line_width=3,
        line_dash=dash,
        legend_label=f"Cook's D = {level}",
    )
    p_lev.line(lev_grid, -cook_curves[level], color=IMPRINT_PALETTE[2], line_width=3, line_dash=dash)

for p in (p_resid, p_qq, p_scale, p_lev):
    p.legend.location = "top_left" if p is p_qq else "bottom_left" if p is p_lev else "bottom_right"
    p.legend.background_fill_color = ELEVATED_BG
    p.legend.background_fill_alpha = 0.9
    p.legend.border_line_color = INK_SOFT
    p.legend.label_text_color = INK_SOFT
    p.legend.label_text_font_size = "24pt"
    p.legend.glyph_width = 50
    p.legend.glyph_height = 30
    p.legend.label_standoff = 12
    p.legend.padding = 12
    p.legend.margin = 14

# Shared figure title: an axis-free figure that holds only the title
header = figure(
    width=W,
    height=HEADER_H,
    title="diagnostic-regression-panel · python · bokeh · anyplot.ai",
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    outline_line_color=None,
    toolbar_location=None,
    min_border=0,
)
header.title.text_font_size = "46pt"
header.title.text_color = INK
header.title.text_font_style = "bold"
header.title.align = "center"
header.xaxis.visible = False
header.yaxis.visible = False
header.xgrid.visible = False
header.ygrid.visible = False

# Save: HTML plus a headless-Chrome screenshot of it
layout = column(header, gridplot([[p_resid, p_qq], [p_scale, p_lev]], toolbar_location=None), margin=0)
output_file(f"plot-{THEME}.html")
save(layout)

opts = Options()
for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", f"--window-size={W},{H}"):
    opts.add_argument(arg)
opts.add_argument("--hide-scrollbars")
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; "
    "document.body.style.background = arguments[0]; document.body.style.margin = '0';",
    PAGE_BG,
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
