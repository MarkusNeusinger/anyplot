""" anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_errorbar,
    geom_hline,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_log10,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.optimize import curve_fit
from scipy.stats import t as t_dist


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

_SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

# Constants
RESPONSE_AXIS = (0, 100)  # a percent response, the fixed domain of the y axis


def logistic_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "SEM (%)"  # role: response_sem

# Columns derived below the Data block
FITTED = "Fitted (%)"  # role: extra
CI_LOWER = "CI lower (%)"  # role: extra
CI_UPPER = "CI upper (%)"  # role: extra
EC50 = "EC50 (M)"  # role: extra
HALF = "Half-maximal response (%)"  # role: extra
BOTTOM = "Bottom (%)"  # role: extra
TOP = "Top (%)"  # role: extra
X_START = "Reference start (M)"  # role: extra
BAR_LOWER = "Response minus SEM (%)"  # role: extra
BAR_UPPER = "Response plus SEM (%)"  # role: extra
FLOOR = "Axis floor (%)"  # role: extra
LABEL = "Label"  # role: extra
LABEL_X = "Label x (M)"  # role: extra
LABEL_Y = "Label y (%)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)

concentrations = np.logspace(-9, -4, 8)
true_params = {
    "Inhibitor 1": {"bottom": 5, "top": 95, "ec50": 1e-7, "hill": 1.2},
    "Inhibitor 2": {"bottom": 10, "top": 85, "ec50": 5e-7, "hill": 0.9},
}

rows = []
for conc in concentrations:
    resp_a = logistic_4pl(conc, **true_params["Inhibitor 1"]) + np.random.normal(0, 3)
    resp_b = logistic_4pl(conc, **true_params["Inhibitor 2"]) + np.random.normal(0, 3.5)
    rows.append({CONCENTRATION: conc, RESPONSE: resp_a, SEM: np.random.uniform(1.5, 4.0), COMPOUND: "Inhibitor 1"})
    rows.append({CONCENTRATION: conc, RESPONSE: resp_b, SEM: np.random.uniform(2.0, 4.5), COMPOUND: "Inhibitor 2"})

df = pd.DataFrame(rows)

# Plot
df[BAR_LOWER] = df[RESPONSE] - df[SEM]
df[BAR_UPPER] = df[RESPONSE] + df[SEM]
compounds = df[COMPOUND].unique().tolist()
colors = {compound: IMPRINT_PALETTE[i] for i, compound in enumerate(compounds)}

# Fit a 4PL curve per compound
fit_params = {}
for compound in compounds:
    subset = df[df[COMPOUND] == compound].dropna(subset=[CONCENTRATION, RESPONSE])
    if len(subset) <= 4:  # a 4PL fit needs more points than parameters
        continue
    popt, pcov = curve_fit(
        logistic_4pl,
        subset[CONCENTRATION].values,
        subset[RESPONSE].values,
        p0=[
            subset[RESPONSE].min(),
            subset[RESPONSE].max(),
            subset[CONCENTRATION].iloc[(subset[RESPONSE] - subset[RESPONSE].mean()).abs().argmin()],
            1.0,
        ],
        maxfev=10000,
    )
    fit_params[compound] = {"popt": popt, "pcov": pcov}

# Smooth fitted curves with a 95% CI via the delta method
log_lo, log_hi = np.log10(df[CONCENTRATION].min()), np.log10(df[CONCENTRATION].max())
conc_smooth = np.logspace(log_lo - 0.5, log_hi + 0.5, 200)
fit_rows = []
for compound, params in fit_params.items():
    popt = params["popt"]
    pcov = params["pcov"]
    fitted = logistic_4pl(conc_smooth, *popt)
    jacobian = np.zeros((len(conc_smooth), len(popt)))
    eps = 1e-8
    for i in range(len(popt)):
        popt_up, popt_dn = popt.copy(), popt.copy()
        popt_up[i] += eps
        popt_dn[i] -= eps
        jacobian[:, i] = (logistic_4pl(conc_smooth, *popt_up) - logistic_4pl(conc_smooth, *popt_dn)) / (2 * eps)
    se = np.sqrt(np.maximum(np.sum(jacobian @ pcov * jacobian, axis=1), 0))
    n_points = int(df[COMPOUND].eq(compound).sum())
    t_crit = t_dist.ppf(0.975, n_points - len(popt))  # Student t for the fit's degrees of freedom
    for j, c in enumerate(conc_smooth):
        fit_rows.append(
            {
                CONCENTRATION: c,
                FITTED: fitted[j],
                CI_LOWER: fitted[j] - t_crit * se[j],
                CI_UPPER: fitted[j] + t_crit * se[j],
                COMPOUND: compound,
            }
        )
df_fit = pd.DataFrame(fit_rows, columns=[CONCENTRATION, FITTED, CI_LOWER, CI_UPPER, COMPOUND])

# EC50 reference data and value labels, staggered to prevent crowding
ec50_rows = []
for i, (compound, params) in enumerate(fit_params.items()):
    bottom, top, ec50, hill = params["popt"]
    half = bottom + (top - bottom) / 2
    exp = int(np.floor(np.log10(ec50)))
    mantissa = ec50 / 10**exp
    exp_str = str(abs(exp)).translate(_SUP)
    # First compound: left of its EC50, above the midpoint; the others: right of it, below
    ec50_rows.append(
        {
            COMPOUND: compound,
            EC50: ec50,
            HALF: half,
            BOTTOM: bottom,
            TOP: top,
            X_START: df[CONCENTRATION].min() / 10,
            FLOOR: RESPONSE_AXIS[0],
            LABEL: f"EC₅₀={mantissa:.1f}×10⁻{exp_str} M",
            LABEL_X: ec50 * 0.12 if i == 0 else ec50 * 6,
            LABEL_Y: half + 10 if i == 0 else half - 12,
        }
    )
df_ec50 = pd.DataFrame(ec50_rows, columns=[COMPOUND, EC50, HALF, BOTTOM, TOP, X_START, FLOOR, LABEL, LABEL_X, LABEL_Y])

plot = (
    ggplot()
    + geom_ribbon(aes(x=CONCENTRATION, ymin=CI_LOWER, ymax=CI_UPPER, fill=COMPOUND), data=df_fit, alpha=0.18)
    + geom_line(aes(x=CONCENTRATION, y=FITTED, color=COMPOUND), data=df_fit, size=1.0)
    + geom_errorbar(aes(x=CONCENTRATION, ymin=BAR_LOWER, ymax=BAR_UPPER, color=COMPOUND), data=df, width=0.08, size=0.4)
    + geom_point(aes(x=CONCENTRATION, y=RESPONSE, color=COMPOUND), data=df, size=2.5, fill="white", stroke=0.8)
)

# EC50 reference lines, one pair per compound
for _, row in df_ec50.iterrows():
    col = colors[row[COMPOUND]]
    rd = pd.DataFrame([row])
    plot = (
        plot
        + geom_segment(
            aes(x=EC50, xend=EC50, y=FLOOR, yend=HALF), data=rd, linetype="dashed", color=col, size=0.5, alpha=0.5
        )
        + geom_segment(
            aes(x=X_START, xend=EC50, y=HALF, yend=HALF), data=rd, linetype="dashed", color=col, size=0.5, alpha=0.5
        )
    )

# EC50 value annotations (kept out of the legend)
plot = plot + geom_text(
    aes(x=LABEL_X, y=LABEL_Y, label=LABEL, color=COMPOUND),
    data=df_ec50,
    size=8,
    ha="left",
    fontweight="bold",
    show_legend=False,
)

# Top/bottom asymptote reference lines
for _, row in df_ec50.iterrows():
    col = colors[row[COMPOUND]]
    plot = (
        plot
        + geom_hline(yintercept=row[TOP], linetype="dashed", color=col, size=0.4, alpha=0.3)
        + geom_hline(yintercept=row[BOTTOM], linetype="dashed", color=col, size=0.4, alpha=0.3)
    )

# Scales and style
plot = (
    plot
    + scale_x_log10(
        labels=lambda vals: [f"10⁻{str(abs(int(round(np.log10(v))))).translate(_SUP)}" if v > 0 else "" for v in vals]
    )
    + scale_y_continuous(
        breaks=range(RESPONSE_AXIS[0], RESPONSE_AXIS[1] + 1, 20), limits=(RESPONSE_AXIS[0] - 5, RESPONSE_AXIS[1] + 10)
    )
    + scale_color_manual(values=colors, limits=compounds)
    + scale_fill_manual(values=colors, limits=compounds)
    + labs(
        x=CONCENTRATION,
        y=RESPONSE,
        title="curve-dose-response · python · plotnine · anyplot.ai",
        subtitle="Shaded bands: 95% confidence interval of the fit",
        color=COMPOUND,
        fill=COMPOUND,
    )
    + guides(color=guide_legend(override_aes={"size": 3}), fill=guide_legend(title=COMPOUND))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        plot_subtitle=element_text(size=9, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.82, 0.22),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key_size=12,
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.2, alpha=0.15),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
