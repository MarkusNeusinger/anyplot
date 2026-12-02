"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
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


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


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
true_params = {
    "Erlotinib": {"bottom": 5, "top": 95, "ec50": 1e-7, "hill": 1.2},
    "Gefitinib": {"bottom": 10, "top": 85, "ec50": 5e-7, "hill": 0.9},
}
noise_sd = {"Erlotinib": 3.0, "Gefitinib": 3.5}
sem_range = {"Erlotinib": (1.5, 4.0), "Gefitinib": (2.0, 4.5)}
rows = []
for conc in np.logspace(-9, -4, 8):
    noise = {name: np.random.normal(0, noise_sd[name]) for name in true_params}
    for name, params in true_params.items():
        rows.append(
            {
                CONCENTRATION: conc,
                RESPONSE: logistic_4pl(conc, **params) + noise[name],
                COMPOUND: name,
                SEM: np.random.uniform(*sem_range[name]),
            }
        )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
FITTED, CI_LOWER, CI_UPPER = "Fitted", "CI lower", "CI upper"
EC50, HALF, BOTTOM, TOP, X_START = "EC50", "Half response", "Bottom", "Top", "Start"
Y_START = "Axis bottom"
LABEL, ERR_LOW, ERR_HIGH = "Label", "Response - SEM", "Response + SEM"

compounds = df[COMPOUND].unique().tolist()
colors = {name: IMPRINT_PALETTE[i] for i, name in enumerate(compounds)}
df[ERR_LOW] = df[RESPONSE] - df[SEM]
df[ERR_HIGH] = df[RESPONSE] + df[SEM]

# Fit a 4PL curve per compound and its 95% CI via the delta method
log_conc = np.log10(df[CONCENTRATION])
conc_smooth = np.logspace(log_conc.min() - 0.5, log_conc.max() + 0.5, 200)
fit_rows, ec50_rows = [], []
for compound in compounds:
    subset = df[df[COMPOUND] == compound].dropna(subset=[CONCENTRATION, RESPONSE])
    low, high = subset[RESPONSE].min(), subset[RESPONSE].max()
    mid_conc = subset[CONCENTRATION].iloc[(subset[RESPONSE] - (low + high) / 2).abs().argmin()]
    popt, pcov = curve_fit(
        logistic_4pl,
        subset[CONCENTRATION].values,
        subset[RESPONSE].values,
        p0=[low, high, mid_conc, 1.0],
        bounds=(-np.inf, np.inf),
        method="trf",
        max_nfev=10000,
    )
    fitted = logistic_4pl(conc_smooth, *popt)
    jacobian = np.zeros((len(conc_smooth), len(popt)))
    eps = 1e-8
    for i in range(len(popt)):
        popt_up, popt_dn = popt.copy(), popt.copy()
        popt_up[i] += eps
        popt_dn[i] -= eps
        jacobian[:, i] = (logistic_4pl(conc_smooth, *popt_up) - logistic_4pl(conc_smooth, *popt_dn)) / (2 * eps)
    se = np.sqrt(np.maximum(np.sum(jacobian @ pcov * jacobian, axis=1), 0))
    fit_rows.append(
        pd.DataFrame(
            {
                CONCENTRATION: conc_smooth,
                FITTED: fitted,
                CI_LOWER: fitted - 1.96 * se,
                CI_UPPER: fitted + 1.96 * se,
                COMPOUND: compound,
            }
        )
    )
    bottom, top, ec50, _ = popt
    ec50_rows.append(
        {
            COMPOUND: compound,
            EC50: ec50,
            HALF: bottom + (top - bottom) / 2,
            BOTTOM: bottom,
            TOP: top,
            X_START: df[CONCENTRATION].min() / 10,
        }
    )
df_fit = pd.concat(fit_rows, ignore_index=True)
df_ec50 = pd.DataFrame(ec50_rows)

# EC50 value labels, staggered: first compound above the midpoint on the left, others below on the right
label_rows = []
for i, row in df_ec50.iterrows():
    exponent = int(np.floor(np.log10(row[EC50])))
    mantissa = row[EC50] / 10**exponent
    text = f"EC₅₀={mantissa:.1f}×10⁻{str(abs(exponent)).translate(SUPERSCRIPT)} M"
    label_rows.append(
        {
            CONCENTRATION: row[EC50] * (0.12 if i == 0 else 6),
            RESPONSE: row[HALF] + (10 if i == 0 else -12),
            LABEL: text,
            COMPOUND: row[COMPOUND],
        }
    )
df_labels = pd.DataFrame(label_rows)

# Response axis: a little beyond the lowest and highest drawn value
y_low = min(df_ec50[BOTTOM].min(), df[ERR_LOW].min(), df_fit[CI_LOWER].min())
y_high = max(df_ec50[TOP].max(), df[ERR_HIGH].max(), df_fit[CI_UPPER].max())
y_pad = 0.05 * (y_high - y_low)
df_ec50[Y_START] = y_low - y_pad

plot = (
    ggplot()
    + geom_ribbon(aes(x=CONCENTRATION, ymin=CI_LOWER, ymax=CI_UPPER, fill=COMPOUND), data=df_fit, alpha=0.25)
    + geom_line(aes(x=CONCENTRATION, y=FITTED, color=COMPOUND), data=df_fit, size=1.0)
    + geom_errorbar(aes(x=CONCENTRATION, ymin=ERR_LOW, ymax=ERR_HIGH, color=COMPOUND), data=df, width=0.08, size=0.4)
    + geom_point(aes(x=CONCENTRATION, y=RESPONSE, color=COMPOUND), data=df, size=2.5, fill="white", stroke=0.8)
)

# EC50 reference lines (dashed) and top/bottom asymptotes (dotted), in each compound's color
for _, row in df_ec50.iterrows():
    col = colors[row[COMPOUND]]
    rd = pd.DataFrame([row])
    plot = (
        plot
        + geom_segment(
            aes(x=EC50, xend=EC50, y=Y_START, yend=HALF), data=rd, linetype="dashed", color=col, size=0.5, alpha=0.5
        )
        + geom_segment(
            aes(x=X_START, xend=EC50, y=HALF, yend=HALF), data=rd, linetype="dashed", color=col, size=0.5, alpha=0.5
        )
        + geom_hline(yintercept=row[TOP], linetype="dotted", color=col, size=0.4, alpha=0.3)
        + geom_hline(yintercept=row[BOTTOM], linetype="dotted", color=col, size=0.4, alpha=0.3)
    )

plot = (
    plot
    + geom_text(
        aes(x=CONCENTRATION, y=RESPONSE, label=LABEL, color=COMPOUND),
        data=df_labels,
        size=6,
        ha="left",
        fontweight="bold",
    )
    + scale_x_log10(
        labels=lambda vals: [
            f"10⁻{str(abs(int(round(np.log10(v))))).translate(SUPERSCRIPT)}" if v > 0 else "" for v in vals
        ]
    )
    + scale_y_continuous(breaks=range(0, 101, 20), limits=(y_low - y_pad, y_high + 3 * y_pad))
    + scale_color_manual(values=colors, limits=compounds)
    + scale_fill_manual(values=colors, limits=compounds)
    + labs(
        x=CONCENTRATION,
        y=RESPONSE,
        title="curve-dose-response · python · plotnine · anyplot.ai",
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
        legend_title=element_text(size=6, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.17, 0.85),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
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
