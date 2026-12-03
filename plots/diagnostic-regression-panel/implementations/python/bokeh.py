"""anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: bokeh 3.9.0 | Python 3.13.13
Quality: pending | Created: 2026-05-13
"""

import os
import sys
import time
from pathlib import Path


# Remove the script's own directory from sys.path so "bokeh" resolves to the
# installed package, not this file.
_this_dir = str(Path(__file__).parent.resolve())
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir and p != ""]

import numpy as np
import pandas as pd
from bokeh.layouts import column, gridplot
from bokeh.models import ColumnDataSource, Div, LabelSet, Range1d, Span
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

# Constants
COOK_LEVELS = [(0.5, "dashed"), (1.0, "dotted")]  # Cook's distance contours the spec names
N_LABELED = 3  # most influential observations labeled in every panel

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("model_diagnostics.csv")
# Drug-response study: a linear model of response on log-dose, body-mass index and age
np.random.seed(42)
n = 200
log_dose = np.random.normal(0, 1, n)
body_mass = np.random.normal(0, 1, n)
age = np.random.normal(0, 1, n)
# Two observations far out in predictor space give high leverage
log_dose[:2] = [3.0, -2.8]
body_mass[:2] = [2.5, -2.2]
age[:2] = [-2.0, 2.5]
predictors = np.column_stack([log_dose, body_mass, age])
response = 50 + 8 * log_dose - 5 * body_mass + 3 * age + np.random.normal(0, 4.0, n)
response[0] += 14.0  # large residual at high leverage: the influential point
response[1] -= 11.0  # moderate residual at moderate leverage
response[70] += 10.0  # residual outlier at low leverage

model = LinearRegression().fit(predictors, response)
design = np.column_stack([np.ones(n), predictors])
hat = np.diag(design @ np.linalg.inv(design.T @ design) @ design.T)
resid = response - model.predict(predictors)
n_params = predictors.shape[1] + 1
studentized = resid / np.sqrt(np.sum(resid**2) / (n - n_params) * (1 - hat))
df = pd.DataFrame(
    {
        FITTED: model.predict(predictors),
        RESIDUALS: resid,
        STD_RESIDUALS: studentized,
        LEVERAGE: hat,
        COOKS_D: studentized**2 * hat / (n_params * (1 - hat)),
    }
)

# Plot: reads only df and the constants above
n_params = int(round(df[LEVERAGE].sum()))  # the hat matrix has trace equal to the parameter count
SQRT_ABS = f"√|{STD_RESIDUALS}|"
THEORETICAL = "Theoretical quantiles"
OBS = "Observation"

(theoretical, _), (qq_slope, qq_intercept, _) = probplot(df[STD_RESIDUALS], dist="norm")
quantile_of_row = np.empty(len(df))
quantile_of_row[np.argsort(df[STD_RESIDUALS].to_numpy())] = theoretical

diag = df.copy()
diag[SQRT_ABS] = np.sqrt(df[STD_RESIDUALS].abs())
diag[THEORETICAL] = quantile_of_row
diag[OBS] = diag.index.astype(str)
source = ColumnDataSource(diag)
top = ColumnDataSource(diag.nlargest(N_LABELED, COOKS_D))

smooth_resid = lowess(df[RESIDUALS], df[FITTED], frac=0.5)
smooth_scale = lowess(diag[SQRT_ABS], df[FITTED], frac=0.5)

W, H = 3200, 1800
TITLE_H = 110
PANEL_W, PANEL_H = W // 2, (H - TITLE_H) // 2

panels = [
    ("Residuals vs Fitted", FITTED, RESIDUALS, FITTED, RESIDUALS),
    ("Normal Q-Q", THEORETICAL, STD_RESIDUALS, THEORETICAL, STD_RESIDUALS),
    ("Scale-Location", FITTED, SQRT_ABS, FITTED, SQRT_ABS),
    ("Residuals vs Leverage", LEVERAGE, STD_RESIDUALS, LEVERAGE, STD_RESIDUALS),
]
figs = []
for name, x_col, y_col, x_label, y_label in panels:
    p = figure(
        width=PANEL_W,
        height=PANEL_H,
        title=name,
        x_axis_label=x_label,
        y_axis_label=y_label,
        background_fill_color=PAGE_BG,
        border_fill_color=PAGE_BG,
        outline_line_color=None,
        toolbar_location=None,
        min_border_left=140,
        min_border_bottom=110,
        min_border_top=20,
        min_border_right=40,
    )
    p.title.text_font_size = "32pt"
    p.title.text_color = INK
    p.title.text_font_style = "bold"
    for axis in (p.xaxis, p.yaxis):
        axis.axis_label_text_font_size = "26pt"
        axis.axis_label_text_color = INK
        axis.axis_label_text_font_style = "normal"
        axis.major_label_text_font_size = "22pt"
        axis.major_label_text_color = INK_SOFT
        axis.axis_line_color = INK_SOFT
        axis.major_tick_line_color = INK_SOFT
        axis.minor_tick_line_color = None
    for grid in (p.xgrid, p.ygrid):
        grid.grid_line_color = INK
        grid.grid_line_alpha = 0.10
    p.scatter(
        x_col, y_col, source=source, color=IMPRINT_PALETTE[0], size=11, alpha=0.7, line_color=PAGE_BG, line_width=1
    )
    p.add_layout(
        LabelSet(
            x=x_col,
            y=y_col,
            text=OBS,
            source=top,
            x_offset=12,
            y_offset=10,
            text_font_size="22pt",
            text_font_style="bold",
            text_color=INK,
        )
    )
    figs.append(p)
p_fit, p_qq, p_scale, p_lev = figs

# Zero lines and smoothers
for p in (p_fit, p_lev):
    p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_dash="dashed", line_width=3))
p_fit.line(smooth_resid[:, 0], smooth_resid[:, 1], color=IMPRINT_PALETTE[1], line_width=5)
p_scale.line(smooth_scale[:, 0], smooth_scale[:, 1], color=IMPRINT_PALETTE[1], line_width=5)

# Q-Q reference line
qq_x = np.array([theoretical.min(), theoretical.max()])
p_qq.line(qq_x, qq_slope * qq_x + qq_intercept, color=IMPRINT_PALETTE[1], line_width=4, line_dash="dashed")

# Cook's distance contours, mirrored above and below zero
y_lim = df[STD_RESIDUALS].abs().max() * 1.5
# Extend the leverage axis until the highest contour has risen to 85 % of the residual range
inner = COOK_LEVELS[-1][0] * n_params
lev_max = max(df[LEVERAGE].max() * 1.15, inner / ((0.85 * y_lim) ** 2 + inner))
p_lev.x_range = Range1d(0, lev_max)
p_lev.y_range = Range1d(-y_lim, y_lim)
lev_grid = np.linspace(lev_max / 1000, lev_max, 500)
for level, dash in COOK_LEVELS:
    contour = np.sqrt(level * n_params * (1 - lev_grid) / lev_grid)
    p_lev.line(
        lev_grid, contour, color=IMPRINT_PALETTE[2], line_width=4, line_dash=dash, legend_label=f"Cook's D = {level}"
    )
    p_lev.line(lev_grid, -contour, color=IMPRINT_PALETTE[2], line_width=4, line_dash=dash)
p_lev.legend.location = "center_right"
p_lev.legend.background_fill_color = ELEVATED_BG
p_lev.legend.border_line_color = INK_SOFT
p_lev.legend.label_text_color = INK
p_lev.legend.label_text_font_size = "22pt"
p_lev.legend.glyph_width = 60
p_lev.legend.glyph_height = 30
p_lev.legend.label_standoff = 14
p_lev.legend.spacing = 8
p_lev.legend.padding = 16

# Layout: one shared title above the 2x2 grid
grid = gridplot([[p_fit, p_qq], [p_scale, p_lev]], toolbar_location=None)
title_div = Div(
    text=(
        f'<div style="font-family: sans-serif; font-size: 44pt; font-weight: 600; color: {INK};'
        f' background-color: {PAGE_BG}; padding: 24px 40px 0 40px; margin: 0; height: {TITLE_H - 24}px;">'
        f"diagnostic-regression-panel · python · bokeh · anyplot.ai</div>"
    ),
    width=W,
    height=TITLE_H,
)

# Save
output_file(f"plot-{THEME}.html")
save(column(title_div, grid, spacing=0))

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0];"
    "document.body.style.background = arguments[0]; document.body.style.margin = '0';",
    PAGE_BG,
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
