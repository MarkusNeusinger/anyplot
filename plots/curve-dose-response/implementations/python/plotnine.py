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

_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sci_exp(value):
    return str(int(np.floor(np.log10(value)))).translate(_SUP)


def logistic_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


# Constants
CONCENTRATION = "concentration"  # role: concentration
RESPONSE = "response"  # role: response
COMPOUND = "compound"  # role: compound
RESPONSE_SEM = "response_sem"  # role: response_sem
CI_LOWER = "ci_lower"
CI_UPPER = "ci_upper"
EC50 = "ec50"
HALF_RESPONSE = "half_response"
BOTTOM = "bottom"
TOP = "top"
X_START = "x_start"
LABEL = "label"
RESPONSE_LO = "response_lo"
RESPONSE_HI = "response_hi"

# Data
np.random.seed(42)

concentrations = np.logspace(-9, -4, 8)


true_params = {
    "Erlotinib": {"bottom": 5, "top": 95, "ec50": 1e-7, "hill": 1.2},
    "Gefitinib": {"bottom": 10, "top": 85, "ec50": 5e-7, "hill": 0.9},
}

rows = []
for conc in concentrations:
    resp_a = logistic_4pl(conc, **true_params["Erlotinib"]) + np.random.normal(0, 3)
    resp_b = logistic_4pl(conc, **true_params["Gefitinib"]) + np.random.normal(0, 3.5)
    rows.append(
        {CONCENTRATION: conc, RESPONSE: resp_a, RESPONSE_SEM: np.random.uniform(1.5, 4.0), COMPOUND: "Erlotinib"}
    )
    rows.append(
        {CONCENTRATION: conc, RESPONSE: resp_b, RESPONSE_SEM: np.random.uniform(2.0, 4.5), COMPOUND: "Gefitinib"}
    )

df = pd.DataFrame(rows)

# Plot
# Derived from df: fits, confidence band, EC50 reference data
compounds = df[COMPOUND].unique().tolist()
colors = dict(zip(compounds, IMPRINT_PALETTE, strict=False))
df[RESPONSE_LO] = df[RESPONSE] - df[RESPONSE_SEM]
df[RESPONSE_HI] = df[RESPONSE] + df[RESPONSE_SEM]

conc_smooth = np.logspace(np.log10(df[CONCENTRATION].min()) - 0.5, np.log10(df[CONCENTRATION].max()) + 0.5, 200)
fit_frames = []
ec50_rows = []
for compound in compounds:
    subset = df[df[COMPOUND] == compound].dropna(subset=[CONCENTRATION, RESPONSE])
    x_obs, y_obs = subset[CONCENTRATION].values, subset[RESPONSE].values
    popt, pcov = curve_fit(
        logistic_4pl, x_obs, y_obs, p0=[y_obs.min(), y_obs.max(), np.median(x_obs), 1.0], method="trf", max_nfev=10000
    )
    fitted = logistic_4pl(conc_smooth, *popt)
    # 95% CI via the delta method (central-difference Jacobian)
    jacobian = np.zeros((len(conc_smooth), len(popt)))
    for i in range(len(popt)):
        step = 1e-6 * max(abs(popt[i]), 1e-12)
        popt_up, popt_dn = popt.copy(), popt.copy()
        popt_up[i] += step
        popt_dn[i] -= step
        jacobian[:, i] = (logistic_4pl(conc_smooth, *popt_up) - logistic_4pl(conc_smooth, *popt_dn)) / (2 * step)
    se = np.sqrt(np.maximum(np.sum(jacobian @ pcov * jacobian, axis=1), 0))
    fit_frames.append(
        pd.DataFrame(
            {
                CONCENTRATION: conc_smooth,
                RESPONSE: fitted,
                CI_LOWER: fitted - 1.96 * se,
                CI_UPPER: fitted + 1.96 * se,
                COMPOUND: compound,
            }
        )
    )
    bottom, top, ec50, _hill = popt
    ec50_rows.append(
        {
            COMPOUND: compound,
            EC50: ec50,
            HALF_RESPONSE: bottom + (top - bottom) / 2,
            BOTTOM: bottom,
            TOP: top,
            X_START: df[CONCENTRATION].min() / 10,
        }
    )
df_fit = pd.concat(fit_frames, ignore_index=True)
df_ec50 = pd.DataFrame(ec50_rows)

# EC50 value labels, staggered left/right of the reference line and above/below the midpoint
span = df_ec50[TOP].max() - df_ec50[BOTTOM].min()
label_rows = []
for i, row in df_ec50.iterrows():
    mantissa = row[EC50] / 10 ** np.floor(np.log10(row[EC50]))
    left = i % 2 == 0
    label_rows.append(
        {
            CONCENTRATION: row[EC50] * (0.05 if left else 2.5),
            RESPONSE: row[HALF_RESPONSE] + span * (0.11 if left else -0.13),
            LABEL: f"EC₅₀={mantissa:.1f}×10{sci_exp(row[EC50])} M",
            COMPOUND: row[COMPOUND],
        }
    )
df_labels = pd.DataFrame(label_rows)

plot = (
    ggplot()
    + geom_ribbon(aes(x=CONCENTRATION, ymin=CI_LOWER, ymax=CI_UPPER, fill=COMPOUND), data=df_fit, alpha=0.18)
    + geom_line(aes(x=CONCENTRATION, y=RESPONSE, color=COMPOUND), data=df_fit, size=1.0)
    + geom_errorbar(
        aes(x=CONCENTRATION, ymin=RESPONSE_LO, ymax=RESPONSE_HI, color=COMPOUND), data=df, width=0.08, size=0.4
    )
    + geom_point(aes(x=CONCENTRATION, y=RESPONSE, color=COMPOUND), data=df, size=2.5, fill="white", stroke=0.8)
)

# EC50 reference lines
for _, row in df_ec50.iterrows():
    col = colors[row[COMPOUND]]
    rd = pd.DataFrame([row])
    plot = (
        plot
        + geom_segment(
            aes(x=EC50, xend=EC50, y=0, yend=HALF_RESPONSE), data=rd, linetype="dashed", color=col, size=0.5, alpha=0.5
        )
        + geom_segment(
            aes(x=X_START, xend=EC50, y=HALF_RESPONSE, yend=HALF_RESPONSE),
            data=rd,
            linetype="dashed",
            color=col,
            size=0.5,
            alpha=0.5,
        )
    )

# EC50 value annotations
plot = plot + geom_text(
    aes(x=CONCENTRATION, y=RESPONSE, label=LABEL, color=COMPOUND),
    data=df_labels,
    size=8.5,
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
y_low = min(df[RESPONSE_LO].min(), df_ec50[BOTTOM].min())
y_high = max(df[RESPONSE_HI].max(), df_ec50[TOP].max())
y_pad = 0.06 * (y_high - y_low)
y_low, y_high = y_low - y_pad, y_high + y_pad
plot = (
    plot
    + scale_x_log10(
        labels=lambda vals: [f"10{str(int(round(np.log10(v)))).translate(_SUP)}" if v > 0 else "" for v in vals]
    )
    + scale_y_continuous(limits=(y_low, y_high))
    + scale_color_manual(values=IMPRINT_PALETTE, limits=compounds)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=compounds)
    + labs(
        x="Concentration (M)",
        y="Response (%)",
        title="curve-dose-response · python · plotnine · anyplot.ai",
        color="Compound",
        fill="Compound",
    )
    + guides(color=guide_legend(override_aes={"size": 3}), fill=guide_legend(title="Compound"))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.1, 0.8),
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
