"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from scipy.optimize import curve_fit


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: all eight positions, one per compound in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CI_Z = 1.96  # two-sided 95 % normal quantile for the confidence band


def four_pl(conc, bottom, top, ec50, hill):
    """4PL model: response = Bottom + (Top - Bottom) / (1 + (EC50 / conc) ^ Hill)."""
    return bottom + (top - bottom) / (1 + (ec50 / conc) ** hill)


# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
RESPONSE_SEM = "SEM (%)"  # role: response_sem
COMPOUND = "Compound"  # role: compound
LOG_CONC = "log10 concentration"  # role: extra
FIT = "Fitted response (%)"  # role: extra
LOWER = "Lower 95% bound"  # role: extra
UPPER = "Upper 95% bound"  # role: extra
CONC_TEXT = "Concentration text"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("assay.csv")
np.random.seed(42)
concentrations = np.logspace(-9, -4, 8)
# (Bottom, Top, EC50, Hill, noise sd, SEM range) per compound
assay = {
    "Compound A": (5.0, 95.0, 1e-7, 1.2, 3.0, (2.0, 5.0)),  # high potency, steep slope
    "Compound B": (8.0, 85.0, 5e-6, 0.9, 3.5, (2.5, 5.5)),  # lower potency, shallower slope
}
tables = []
for name, (bottom, top, ec50, hill, noise_sd, sem_range) in assay.items():
    noisy = four_pl(concentrations, bottom, top, ec50, hill) + np.random.normal(0, noise_sd, len(concentrations))
    sem = np.random.uniform(*sem_range, len(concentrations))
    tables.append(pd.DataFrame({COMPOUND: name, CONCENTRATION: concentrations, RESPONSE: noisy, RESPONSE_SEM: sem}))
df = pd.concat(tables, ignore_index=True)

# Plot: reads only df and the constants above
df[LOG_CONC] = np.log10(df[CONCENTRATION])
df["lo"] = df[RESPONSE] - df[RESPONSE_SEM]
df["hi"] = df[RESPONSE] + df[RESPONSE_SEM]

# Fit a 4PL curve per compound and evaluate it on a smooth grid
conc_smooth = np.logspace(df[LOG_CONC].min() - 0.5, df[LOG_CONC].max() + 0.5, 200)
fit_rows, ec50_rows, asym_rows = [], [], []
band = None
for name, group in df.groupby(COMPOUND, sort=False):
    valid = group.dropna(subset=[CONCENTRATION, RESPONSE])
    conc, resp = valid[CONCENTRATION].to_numpy(), valid[RESPONSE].to_numpy()
    p0 = [resp.min(), resp.max(), np.sqrt(conc.min() * conc.max()), 1.0]
    popt, pcov = curve_fit(four_pl, conc, resp, p0=p0, bounds=([-np.inf, -np.inf, 0, 0], np.inf), maxfev=10000)
    fitted = four_pl(conc_smooth, *popt)
    fit_rows.append(
        pd.DataFrame({COMPOUND: name, CONCENTRATION: conc_smooth, LOG_CONC: np.log10(conc_smooth), FIT: fitted})
    )
    ec50_rows.append(
        {COMPOUND: name, LOG_CONC: np.log10(popt[2]), FIT: popt[0] + (popt[1] - popt[0]) / 2, "ec50": popt[2]}
    )
    asym_rows += [{COMPOUND: name, FIT: popt[0]}, {COMPOUND: name, FIT: popt[1]}]
    if band is None:
        # 95 % band by the delta method: gradient of the model w.r.t. all four parameters, full covariance
        step = 1e-6 * np.abs(popt)
        jac = np.column_stack(
            [(four_pl(conc_smooth, *(popt + np.eye(4)[k] * step[k])) - fitted) / step[k] for k in range(4)]
        )
        se = np.sqrt(np.einsum("ij,jk,ik->i", jac, pcov, jac))
        band = pd.DataFrame({LOG_CONC: np.log10(conc_smooth), LOWER: fitted - CI_Z * se, UPPER: fitted + CI_Z * se})

df_fit = pd.concat(fit_rows, ignore_index=True)

# Tooltip texts: concentration as "1.4e-7", response values with one decimal
for frame in (df, df_fit):
    frame[CONC_TEXT] = [f"{v:.1e}".replace("e-0", "e-").replace("e+0", "e") for v in frame[CONCENTRATION]]
df["resp_text"] = [f"{v:.1f}" for v in df[RESPONSE]]
df["sem_text"] = [f"{v:.1f}" for v in df[RESPONSE_SEM]]
df_fit["fit_text"] = [f"{v:.1f}" for v in df_fit[FIT]]
df_ec50 = pd.DataFrame(ec50_rows)
df_asym = pd.DataFrame(asym_rows)
df_ec50["x_left"] = df_fit[LOG_CONC].min()
df_ec50["y_floor"] = df["lo"].min()
df_ec50["label"] = [f"EC₅₀ = {v:.1e} M" for v in df_ec50["ec50"]]

# Axis ticks: whole powers of ten covering the data
decades = list(range(int(np.floor(df[LOG_CONC].min())), int(np.ceil(df[LOG_CONC].max())) + 1))

title = "curve-dose-response · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # 95 % band around the first compound's fit, no outline
    + geom_ribbon(
        data=band,
        mapping=aes(x=LOG_CONC, ymin=LOWER, ymax=UPPER),
        fill=IMPRINT_PALETTE[0],
        color="transparent",
        size=0,
        alpha=0.15,
        tooltips="none",
    )
    # Top and bottom asymptotes
    + geom_hline(
        data=df_asym,
        mapping=aes(yintercept=FIT, color=COMPOUND),
        linetype="dashed",
        size=0.6,
        alpha=0.35,
        show_legend=False,
        tooltips="none",
    )
    # EC50 crosshair: horizontal to the curve and vertical down to the axis
    + geom_segment(
        data=df_ec50,
        mapping=aes(x="x_left", xend=LOG_CONC, y=FIT, yend=FIT, color=COMPOUND),
        linetype="dashed",
        size=0.7,
        alpha=0.6,
        show_legend=False,
    )
    + geom_segment(
        data=df_ec50,
        mapping=aes(x=LOG_CONC, xend=LOG_CONC, y="y_floor", yend=FIT, color=COMPOUND),
        linetype="dashed",
        size=0.7,
        alpha=0.6,
        show_legend=False,
    )
    # Fitted sigmoid curves
    + geom_line(
        data=df_fit,
        mapping=aes(x=LOG_CONC, y=FIT, color=COMPOUND),
        size=2.2,
        tooltips=layer_tooltips()
        .line(f"@{{{COMPOUND}}}")
        .line(f"Conc: @{{{CONC_TEXT}}} M")
        .line("Response: @fit_text %"),
    )
    # SEM error bars and measured points
    + geom_errorbar(
        data=df, mapping=aes(x=LOG_CONC, ymin="lo", ymax="hi", color=COMPOUND), width=0.08, size=0.7, tooltips="none"
    )
    + geom_point(
        data=df,
        mapping=aes(x=LOG_CONC, y=RESPONSE, color=COMPOUND, fill=COMPOUND),
        size=5,
        shape=21,
        stroke=1.5,
        tooltips=layer_tooltips()
        .line(f"@{{{COMPOUND}}}")
        .line(f"Conc: @{{{CONC_TEXT}}} M")
        .line("Response: @resp_text % ± @sem_text"),
    )
    # EC50 values, right-aligned just left of each crosshair and above its half-maximal line
    + geom_text(
        data=df_ec50,
        mapping=aes(x=LOG_CONC, y=FIT, label="label"),
        color=INK,
        size=5,
        fontface="italic",
        hjust=1,
        vjust=0,
        nudge_x=-0.06,
        nudge_y=1.5,
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=decades, labels=[f"1e{d}" for d in decades])
    + labs(x=CONCENTRATION, y=RESPONSE, title=title, color=COMPOUND, fill=COMPOUND)
    + theme(
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, face="bold"),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor_y=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        axis_line_x=element_line(color=INK_SOFT, size=0.8),
        axis_line_y=element_line(color=INK_SOFT, size=0.8),
        axis_ticks=element_line(color=INK_SOFT, size=0.5),
        legend_position=[0.18, 0.88],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0),
        axis_tooltip=element_blank(),
        plot_margin=[30, 30, 20, 20],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
