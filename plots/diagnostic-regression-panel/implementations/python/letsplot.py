"""anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import statsmodels.api as sm
from lets_plot import *
from scipy import stats
from statsmodels.nonparametric.smoothers_lowess import lowess


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: positions 1 to 4 carry points, smoothers, Q-Q reference and Cook's contours
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CONTOUR_LEVELS = [0.5, 1.0]  # Cook's distance levels the spec names
N_LABELED = 3  # most influential observations labelled in every panel

# Columns: set these to your table's column names
FITTED = "Fitted log(Salary)"  # role: fitted
RESIDUALS = "Residuals"  # role: residuals
STD_RESIDUALS = "Standardized residuals"  # role: std_residuals
LEVERAGE = "Leverage (hat value)"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d

# Data: replace this block with your own table, for example df = pd.read_csv("diagnostics.csv")
rng = np.random.default_rng(42)
n_obs = 150
experience = rng.normal(0, 1, n_obs)
education = rng.uniform(-2, 2, n_obs)
log_salary = 11.0 + 0.20 * experience - 0.10 * education + rng.normal(0, 0.10 + 0.06 * np.abs(experience), n_obs)
# Three influential observations: extreme experience / education combinations with off-trend salaries
experience[[0, 1, 2]] = [5.5, -4.8, 6.0]
education[[0, 1, 2]] = [-3.5, 3.4, -3.2]
log_salary[[0, 1, 2]] += [1.1, -0.9, 1.3]

influence = sm.OLS(log_salary, sm.add_constant(np.column_stack([experience, education]))).fit().get_influence()
df = pd.DataFrame(
    {
        FITTED: log_salary - influence.resid,
        RESIDUALS: influence.resid,
        STD_RESIDUALS: influence.resid_studentized_internal,
        LEVERAGE: influence.hat_matrix_diag,
        COOKS_D: influence.cooks_distance[0],
    }
)

# Plot
n_params = int(round(df[LEVERAGE].sum()))  # the hat values sum to the number of model parameters
top = df[COOKS_D].nlargest(N_LABELED).index
df["label"] = df.index.astype(str)

SQRT_ABS = "√|Standardized residuals|"
THEORETICAL = "Theoretical quantiles"
df[SQRT_ABS] = np.sqrt(df[STD_RESIDUALS].abs())
df[THEORETICAL] = stats.norm.ppf((df[STD_RESIDUALS].rank() - 0.5) / len(df))
labeled = df.loc[top]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID_COLOR, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=11),
    axis_text=element_text(color=INK_SOFT, size=9),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=12, face="bold"),
)
point_layer = geom_point(color=IMPRINT_PALETTE[0], size=1.8, alpha=0.65)
CLOSE_X = 0.05  # x distance (share of the span) below which neighbouring numbers lean apart
LABEL_GAP = 0.055  # share of a panel's y span between a point and its index number (about 8 px)


def label_frame(x_col, y_col, sides):
    """Index-number positions: side +1 puts each above its point, -1 below; close neighbours lean apart."""
    x = labeled[x_col].to_numpy()
    close = (np.abs(x[:, None] - x[None, :]) < CLOSE_X * (df[x_col].max() - df[x_col].min())) & ~np.eye(
        len(x), dtype=bool
    )
    near_mean = (close * x[None, :]).sum(axis=1) / np.maximum(close.sum(axis=1), 1)
    lean = np.where(close.any(axis=1), np.where(x >= near_mean, 1, -1), 0)
    gap = LABEL_GAP * (df[y_col].max() - df[y_col].min())
    return pd.DataFrame(
        {
            x_col: x + lean * 0.008 * (df[x_col].max() - df[x_col].min()),
            y_col: labeled[y_col].to_numpy() + sides * gap,
            "label": labeled["label"].to_numpy(),
            "hj": (1 - lean) / 2,
            "vj": (1 - sides) / 2,
        }
    )


def index_labels(x_col, y_col, sides):
    return geom_text(
        data=label_frame(x_col, y_col, sides),
        mapping=aes(label="label", hjust="hj", vjust="vj"),
        color=INK,
        size=5,
        fontface="bold",
    )


y_room = scale_y_continuous(expand=[0.14, 0])

# Panel 1: residuals vs fitted
smooth_1 = lowess(df[RESIDUALS], df[FITTED], frac=0.4)
p1 = (
    ggplot(df, aes(x=FITTED, y=RESIDUALS))
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.6, linetype="dashed")
    + point_layer
    + geom_line(data=pd.DataFrame(smooth_1, columns=[FITTED, RESIDUALS]), color=IMPRINT_PALETTE[1], size=1.2)
    + y_room
    + labs(title="Residuals vs Fitted")
    + anyplot_theme
)
p1 = p1 + index_labels(FITTED, RESIDUALS, np.ones(N_LABELED, dtype=int))

# Panel 2: normal Q-Q with the line through the quartiles
q_data = np.percentile(df[STD_RESIDUALS], [25, 75])
q_norm = stats.norm.ppf([0.25, 0.75])
slope = np.diff(q_data)[0] / np.diff(q_norm)[0]
intercept = q_data[0] - slope * q_norm[0]
span = np.array([df[THEORETICAL].min(), df[THEORETICAL].max()]) * 1.05
qq_line = pd.DataFrame({THEORETICAL: span, STD_RESIDUALS: intercept + slope * span})
p2 = (
    ggplot(df, aes(x=THEORETICAL, y=STD_RESIDUALS))
    + geom_line(data=qq_line, color=IMPRINT_PALETTE[2], size=1.0)
    + point_layer
    + y_room
    + labs(title="Normal Q-Q")
    + anyplot_theme
)
p2 = p2 + index_labels(THEORETICAL, STD_RESIDUALS, -np.ones(N_LABELED, dtype=int))

# Panel 3: scale-location
smooth_3 = lowess(df[SQRT_ABS], df[FITTED], frac=0.4)
p3 = (
    ggplot(df, aes(x=FITTED, y=SQRT_ABS))
    + point_layer
    + geom_line(data=pd.DataFrame(smooth_3, columns=[FITTED, SQRT_ABS]), color=IMPRINT_PALETTE[1], size=1.2)
    + y_room
    + labs(title="Scale-Location")
    + anyplot_theme
)
p3 = p3 + index_labels(FITTED, SQRT_ABS, np.ones(N_LABELED, dtype=int))

# Panel 4: residuals vs leverage with Cook's distance contours, mirrored around zero
h = np.linspace(df[LEVERAGE].min() * 0.5, df[LEVERAGE].max() * 1.1, 400)
h_max = df[LEVERAGE].max()
r_top_level = np.sqrt(max(CONTOUR_LEVELS) * n_params * (1 - h_max) / h_max)  # highest level at the largest leverage
r_limit = max(df[STD_RESIDUALS].abs().max(), r_top_level) * 1.1
contours = []
for level in CONTOUR_LEVELS:
    r = np.sqrt(level * n_params * (1 - h) / h)
    keep = r <= r_limit
    for sign in (1, -1):
        contours.append(
            pd.DataFrame(
                {LEVERAGE: h[keep], STD_RESIDUALS: sign * r[keep], "grp": f"{level}{sign}", "level": f"D = {level}"}
            )
        )
contours = pd.concat(contours, ignore_index=True)
contour_tags = contours.loc[contours.groupby("grp")[LEVERAGE].idxmin()]
contour_tags = contour_tags[contour_tags[STD_RESIDUALS] > 0]
p4 = ggplot(df, aes(x=LEVERAGE, y=STD_RESIDUALS)) + geom_hline(
    yintercept=0, color=INK_SOFT, size=0.6, linetype="dashed"
)
if len(contour_tags):  # no contour falls inside the residual range otherwise
    p4 = (
        p4
        + geom_line(data=contours, mapping=aes(group="grp"), color=IMPRINT_PALETTE[3], size=0.8, linetype="dashed")
        + geom_text(
            data=contour_tags,
            mapping=aes(label="level"),
            color=IMPRINT_PALETTE[3],
            size=4.5,
            hjust="left",
            vjust="bottom",
            nudge_y=r_limit / 25,
        )
    )
p4 = p4 + point_layer + scale_y_continuous(expand=[0.1, 0]) + labs(title="Residuals vs Leverage") + anyplot_theme
p4 = p4 + index_labels(LEVERAGE, STD_RESIDUALS, np.where(labeled[STD_RESIDUALS] > 0, -1, 1))  # toward the zero line

title = "diagnostic-regression-panel · python · letsplot · anyplot.ai"
plot = (
    gggrid([p1, p2, p3, p4], ncol=2)
    + ggsize(800, 450)
    + ggtitle(title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=14, face="bold"),
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
