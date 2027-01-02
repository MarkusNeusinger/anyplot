""" anyplot.ai
diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from PIL import Image
from scipy.stats import probplot
from statsmodels.nonparametric.smoothers_lowess import lowess


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the points, position 2 for the smoothers
BRAND = "#009E73"
ACCENT = "#C475FD"

# Constants
N_LABELED = 3  # most influential observations named in every panel

# Column names
OBS = "Observation"
FITTED = "Fitted price ($)"  # role: fitted
RESIDUAL = "Residual ($)"  # role: residuals
STD_RESID = "Standardized residual"  # role: std_residuals
SQRT_ABS = "√|Standardized residual|"
LEVERAGE = "Leverage"  # role: leverage
COOKS_D = "Cook's distance"  # role: cooks_d
LABEL = "Label"

# Data: housing prices fitted by OLS on size, bedrooms and age, with three planted outliers
np.random.seed(42)
n = 150
sqft = np.random.uniform(800, 3500, n)
bedrooms = np.random.randint(1, 6, n).astype(float)
age_yr = np.random.uniform(0, 50, n)
X = sm.add_constant(np.column_stack([sqft, bedrooms, age_yr]))
price = X @ np.array([50000.0, 120.0, 8000.0, -800.0]) + np.random.normal(0, 25000, n)
price[[12, 47, 88]] += [180000, -150000, 120000]

influence = sm.OLS(price, X).fit().get_influence()
df = pd.DataFrame(
    {
        FITTED: np.asarray(influence.results.fittedvalues),
        RESIDUAL: np.asarray(influence.resid),
        STD_RESID: np.asarray(influence.resid_studentized_internal),
        LEVERAGE: np.asarray(influence.hat_matrix_diag),
        COOKS_D: np.asarray(influence.cooks_distance[0]),
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})


def field(column):
    return column.translate(ESCAPE)


df[SQRT_ABS] = np.sqrt(df[STD_RESID].abs())
df[LABEL] = np.where(df[COOKS_D].rank(ascending=False) <= N_LABELED, df.index.astype(str), "")
df[OBS] = df.index

# Derived layers: Q-Q quantiles, LOWESS curves, Cook's distance contours
ordered = df.sort_values(STD_RESID)
(theoretical, sample), (slope, intercept, _) = probplot(ordered[STD_RESID], fit=True)
THEORETICAL = "Theoretical quantile"
qq = pd.DataFrame(
    {THEORETICAL: theoretical, STD_RESID: sample, LABEL: ordered[LABEL].to_numpy(), OBS: ordered[OBS].to_numpy()}
)
qq_line = pd.DataFrame({THEORETICAL: theoretical[[0, -1]], STD_RESID: intercept + slope * theoretical[[0, -1]]})

smooth_resid = lowess(df[RESIDUAL], df[FITTED], frac=0.4)
smooth_scale = lowess(df[SQRT_ABS], df[FITTED], frac=0.4)
loess_resid = pd.DataFrame({FITTED: smooth_resid[:, 0], RESIDUAL: smooth_resid[:, 1]})
loess_scale = pd.DataFrame({FITTED: smooth_scale[:, 0], SQRT_ABS: smooth_scale[:, 1]})

n_params = round(df[LEVERAGE].sum())  # the hat values sum to the number of model parameters
lev_max = df[LEVERAGE].max() * 2.1
resid_max = df[STD_RESID].abs().max() * 1.3
h = np.linspace(lev_max / 500, lev_max, 500)
contours = []
for level in (0.5, 1.0):
    curve = np.sqrt(level * n_params * (1 - h) / h)
    for sign in (1, -1):
        part = pd.DataFrame({LEVERAGE: h, STD_RESID: sign * curve, "Branch": f"{level}{sign}", "Level": f"D = {level}"})
        contours.append(part[part[STD_RESID].abs() <= resid_max])
contours = pd.concat(contours)
contour_labels = contours[contours[STD_RESID] > 0].groupby("Level").tail(1)

W, H = 340, 150
POINTS = {"color": BRAND, "opacity": 0.65, "size": 22}
TEXT = {"color": INK, "fontSize": 10, "fontWeight": "bold", "dx": 5, "dy": -6}
labeled = df[df[LABEL] != ""]
fit_axis = alt.Axis(format="$~s", tickCount=5)


def padded(values, frac):
    # Axis domain widened on both sides so the marks and labels at the extremes stay whole inside the frame
    low, high = float(np.min(values)), float(np.max(values))
    return alt.Scale(domain=[low - (high - low) * frac, high + (high - low) * frac], nice=False)


fit_scale = padded(df[FITTED], 0.08)
resid_scale_fit = padded(df[RESIDUAL], 0.14)
scale_scale_y = padded(df[SQRT_ABS], 0.14)
qq_x_scale = padded(qq[THEORETICAL], 0.08)
qq_y_scale = padded(qq[STD_RESID], 0.14)
NO_TIP = alt.value(None)  # only the points answer a hover


def panel_title(text):
    return alt.TitleParams(text=text, fontSize=12, color=INK, anchor="start")


def labels(data, x, y):
    return (
        alt.Chart(data)
        .mark_text(**TEXT)
        .encode(
            x=alt.X(field(x), type="quantitative"),
            y=alt.Y(field(y), type="quantitative"),
            text=alt.Text(field(LABEL), type="nominal"),
            tooltip=NO_TIP,
        )
    )


def smoother(data, y):
    return (
        alt.Chart(data)
        .mark_line(color=ACCENT, strokeWidth=1.6)
        .encode(x=alt.X(field(FITTED), type="quantitative"), y=alt.Y(field(y), type="quantitative"), tooltip=NO_TIP)
    )


def points(data, x, y, x_axis=alt.Axis(), x_scale=alt.Undefined, y_scale=alt.Undefined):
    return (
        alt.Chart(data)
        .mark_circle(**POINTS)
        .encode(
            x=alt.X(field(x), type="quantitative", title=x, axis=x_axis, scale=x_scale),
            y=alt.Y(field(y), type="quantitative", title=y, scale=y_scale),
            tooltip=[
                alt.Tooltip(field(OBS), type="quantitative"),
                alt.Tooltip(field(x), type="quantitative", format=".4~g"),
                alt.Tooltip(field(y), type="quantitative", format=".4~g"),
            ],
        )
    )


def guide(data, y):
    return (
        alt.Chart(data)
        .mark_rule(color=INK_SOFT, strokeDash=[5, 3], strokeWidth=1)
        .encode(y=alt.Y(field(y), type="quantitative"), tooltip=NO_TIP)
    )


zero = pd.DataFrame({RESIDUAL: [0.0], STD_RESID: [0.0]})

chart_resid = (
    points(df, FITTED, RESIDUAL, fit_axis, fit_scale, resid_scale_fit)
    + guide(zero, RESIDUAL)
    + smoother(loess_resid, RESIDUAL)
    + labels(labeled, FITTED, RESIDUAL)
).properties(width=W, height=H, title=panel_title("Residuals vs Fitted"))

chart_qq = (
    points(qq, THEORETICAL, STD_RESID, x_scale=qq_x_scale, y_scale=qq_y_scale)
    + alt.Chart(qq_line)
    .mark_line(color=INK_SOFT, strokeDash=[5, 3], strokeWidth=1)
    .encode(
        x=alt.X(field(THEORETICAL), type="quantitative"), y=alt.Y(field(STD_RESID), type="quantitative"), tooltip=NO_TIP
    )
    + labels(qq[qq[LABEL] != ""], THEORETICAL, STD_RESID)
).properties(width=W, height=H, title=panel_title("Normal Q–Q"))

chart_scale = (
    points(df, FITTED, SQRT_ABS, fit_axis, fit_scale, scale_scale_y)
    + smoother(loess_scale, SQRT_ABS)
    + labels(labeled, FITTED, SQRT_ABS)
).properties(width=W, height=H, title=panel_title("Scale–Location"))

lev_scale = alt.Scale(domain=[0, lev_max], nice=False)
resid_scale = alt.Scale(domain=[-resid_max, resid_max], nice=False)
contour_lines = (
    alt.Chart(contours)
    .mark_line(color=INK_SOFT, strokeWidth=1, opacity=0.9)
    .encode(
        x=alt.X(field(LEVERAGE), type="quantitative"),
        y=alt.Y(field(STD_RESID), type="quantitative"),
        detail=alt.Detail("Branch", type="nominal"),
        tooltip=NO_TIP,
        strokeDash=alt.StrokeDash("Level", type="nominal", legend=None, scale=alt.Scale(range=[[5, 3], [1, 2]])),
    )
)
contour_text = (
    alt.Chart(contour_labels)
    .mark_text(color=INK_SOFT, fontSize=9, align="right", dx=-4, dy=10)
    .encode(
        x=alt.X(field(LEVERAGE), type="quantitative"),
        y=alt.Y(field(STD_RESID), type="quantitative"),
        text=alt.Text("Level", type="nominal"),
        tooltip=NO_TIP,
    )
)
chart_leverage = (
    points(df, LEVERAGE, STD_RESID, alt.Axis(format=".2f", tickCount=6), lev_scale, resid_scale)
    + guide(zero, STD_RESID)
    + contour_lines
    + contour_text
    + labels(labeled, LEVERAGE, STD_RESID)
).properties(width=W, height=H, title=panel_title("Residuals vs Leverage"))

panel = (
    alt.concat(chart_resid, chart_qq, chart_scale, chart_leverage, columns=2)
    .properties(
        title=alt.TitleParams(
            text="diagnostic-regression-panel · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            anchor="middle",
            offset=8,
        ),
        background=PAGE_BG,
        padding=10,
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0.5)
    .configure_concat(spacing=22)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=11,
    )
)

# Save
panel.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    # A compound chart ignores autosize: scale an overshoot down as a whole, centre on the target canvas
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
panel.save(f"plot-{THEME}.html")
