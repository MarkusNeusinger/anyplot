""" anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os
import site
import sys


# 'python plotnine.py' adds this file's directory to sys.path[0], shadowing
# the installed plotnine library. Insert site-packages at the front so the
# library is found before this file. ruff recognises sys.path.insert() as a
# valid pre-import path setup and does not raise E402 for subsequent imports.
sys.path.insert(0, site.getsitepackages()[0])

import numpy as np
import pandas as pd
import statsmodels.api as sm
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    theme,
)
from scipy.stats import probplot
from statsmodels.nonparametric.smoothers_lowess import lowess


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PANELS = ["Residuals vs Fitted", "Normal Q-Q", "Scale-Location", "Residuals vs Leverage"]
RESID_FIT, QQ, SCALE_LOC, RESID_LEV = PANELS
TOP_ROW = (RESID_FIT, QQ)  # these panels get room above them for the figure title
X_TITLES = ["Fitted values", "Theoretical quantiles", "Fitted values", "Leverage"]
Y_TITLES = ["Residuals", "Standardized residuals", "√|Standardized residuals|", "Standardized residuals"]
COOK_LEVELS = [0.5, 1.0]  # Cook's distance contours drawn in the leverage panel
TITLE_ROOM = 0.05  # fraction of the figure height kept free above the top row for the figure title
N_LABELED = 3  # most influential observations labeled with their index in every panel

# Columns: set these to your table's column names
FITTED = "Fitted values"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESID = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("diagnostics.csv")
# Materials testing: tensile strength vs temperature and load, fitted by OLS.
# Three high-temperature runs are high-leverage points, two runs are response outliers.
np.random.seed(42)
temperature = np.concatenate([np.random.uniform(20, 80, 97), [180.0, 195.0, 210.0]])
load = np.random.normal(50, 10, 100)
strength = 120 - 0.3 * temperature + 0.8 * load + np.random.normal(0, 2 + 0.04 * temperature, 100)
strength[20] += 25.0
strength[55] -= 28.0

design = np.column_stack([np.ones(len(strength)), temperature, load])
fit = sm.OLS(strength, design).fit()
influence = fit.get_influence()

df = pd.DataFrame(
    {
        FITTED: fit.fittedvalues,
        RESIDUALS: fit.resid,
        STD_RESID: influence.resid_studentized_internal,
        LEVERAGE: influence.hat_matrix_diag,
        COOKS_D: influence.cooks_distance[0],
    }
)

# Plot: reads only df and the constants above
n = len(df)
n_params = int(round(df[LEVERAGE].sum()))  # trace of the hat matrix = number of fitted parameters
influential = set(df[COOKS_D].nlargest(N_LABELED).index)

# Normal Q-Q: each observation gets the theoretical quantile of its rank
theoretical = np.empty(n)
order = np.argsort(df[STD_RESID].to_numpy(), kind="stable")
(sorted_quantiles, _), (qq_slope, qq_intercept, _) = probplot(df[STD_RESID], dist="norm")
theoretical[order] = sorted_quantiles

sqrt_abs_std = np.sqrt(np.abs(df[STD_RESID]))
panel_xy = [
    (df[FITTED], df[RESIDUALS]),
    (pd.Series(theoretical, index=df.index), df[STD_RESID]),
    (df[FITTED], sqrt_abs_std),
    (df[LEVERAGE], df[STD_RESID]),
]

# Cook's distance contours: |standardized residual| = sqrt(D * p * (1 - h) / h), mirrored around zero
h_grid = np.linspace(1e-4, min(df[LEVERAGE].max() * 1.3, 0.995), 500)
y_limit = max(df[STD_RESID].abs().max() * 1.1, 3.5)
contours, contour_labels = [], []
for gid, (level, sign) in enumerate([(lv, sg) for lv in COOK_LEVELS for sg in (1, -1)]):
    sr = sign * np.sqrt(level * n_params * (1 - h_grid) / h_grid)
    keep = np.abs(sr) <= y_limit
    if keep.sum() > 1:
        contours.append(pd.DataFrame({"x_val": h_grid[keep], "y_val": sr[keep], "cook_group": gid}))
        if sign > 0:  # one label per level, just past the high-leverage end of the upper contour
            contour_labels.append(
                {
                    "x_val": h_grid[keep][-1] + 0.004,
                    "y_val": sr[keep][-1],
                    "label": f"D = {level:g}",
                    "va": "bottom" if level == max(COOK_LEVELS) else "top",
                }
            )
df_cook = pd.concat(contours, ignore_index=True)
df_cook_labels = pd.DataFrame(contour_labels)

# LOWESS smoothers: residuals vs fitted and scale-location
smooth = {
    i: lowess(panel_xy[i][1], panel_xy[i][0], frac=0.55)
    for i, name in enumerate(PANELS)
    if name in (RESID_FIT, SCALE_LOC)
}

# Theme shared by the four panels
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_blank(),
    panel_border=element_rect(color=INK_SOFT, fill=None),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    plot_title=element_text(color=INK, size=10),
    legend_position="none",
)

panels = []
for i, (name, (x, y)) in enumerate(zip(PANELS, panel_xy, strict=True)):
    points = pd.DataFrame(
        {
            "x_val": x,
            "y_val": y,
            "obs_id": df.index,
            "influence": pd.Categorical(
                ["high" if k in influential else "normal" for k in df.index], categories=["normal", "high"]
            ),
        }
    )
    labeled = points[points["obs_id"].isin(influential)].assign(label=lambda d: d["obs_id"].astype(str))
    labeled = labeled.assign(ha="left", va="bottom")
    if name == RESID_FIT:  # below-right for the leftmost point: the smoother runs above it
        labeled.loc[labeled["x_val"].idxmin(), "va"] = "top"
    if name == RESID_LEV:  # below-right for the highest point: the Cook's contour runs above it
        labeled.loc[labeled["y_val"].idxmax(), "va"] = "top"
    if name == QQ:  # above-left for the point nearest zero: the Q-Q band climbs to the right of it
        middle = labeled["y_val"].abs().idxmin()
        labeled.loc[middle, ["ha", "va"]] = ["right", "bottom"]
        labeled.loc[middle, "y_val"] += 0.25  # label only, not the mark
    panel = ggplot(points, aes(x="x_val", y="y_val"))
    if name in (RESID_FIT, RESID_LEV):
        panel += geom_hline(yintercept=0.0, color=INK_SOFT, linetype="dashed", size=0.5)
    if i in smooth:
        lw = pd.DataFrame({"x_val": smooth[i][:, 0], "y_val": smooth[i][:, 1]})
        panel += geom_line(data=lw, mapping=aes(x="x_val", y="y_val"), color=IMPRINT_PALETTE[1], size=0.8)
    if name == QQ:
        qq_ends = np.array([sorted_quantiles.min(), sorted_quantiles.max()])
        df_qq_ref = pd.DataFrame({"x_val": qq_ends, "y_val": qq_slope * qq_ends + qq_intercept})
        panel += geom_line(
            data=df_qq_ref, mapping=aes(x="x_val", y="y_val"), color=INK_SOFT, size=0.6, linetype="dashed"
        )
    if name == RESID_LEV:
        panel += geom_line(
            data=df_cook,
            mapping=aes(x="x_val", y="y_val", group="cook_group"),
            color=INK_SOFT,
            size=0.5,
            linetype="dotted",
        )
        for va, group in df_cook_labels.groupby("va"):
            panel += geom_text(data=group, mapping=aes(label="label"), color=INK_SOFT, size=8, ha="left", va=va)
        panel += scale_x_continuous(expand=(0.03, 0, 0.2, 0))
    panel += geom_point(aes(color="influence"), size=1.6, alpha=0.75, stroke=0.2)
    panel += scale_color_manual(values={"normal": IMPRINT_PALETTE[0], "high": IMPRINT_PALETTE[1]})
    for (ha, va), group in labeled.groupby(["ha", "va"]):
        panel += geom_text(data=group, mapping=aes(label="label"), ha=ha, va=va, size=8, color=INK, fontweight="bold")
    panel = panel + labs(title=name, x=X_TITLES[i], y=Y_TITLES[i]) + anyplot_theme
    if name in TOP_ROW:
        panel += theme(plot_margin_top=TITLE_ROOM)
    panels.append(panel)

composition = (panels[0] | panels[1]) / (panels[2] | panels[3])
figure = composition.draw()
figure.set_size_inches(8, 4.5)
figure.text(
    0.5,
    0.985,
    "diagnostic-regression-panel · python · plotnine · anyplot.ai",
    color=INK,
    fontsize=12,
    ha="center",
    va="top",
)

# Save
figure.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
