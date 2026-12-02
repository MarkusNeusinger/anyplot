"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per compound in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "Response SEM (%)"  # role: response_sem
LOG_CONC = "log10 concentration"  # role: extra
LOWER = "Lower"  # role: extra
UPPER = "Upper"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
conc = np.logspace(-9, -4, 8)
rows = []
# 4PL model: response = Bottom + (Top - Bottom) / (1 + (EC50/conc)^Hill)
for name, (bottom, top, ec50, hill), noise, sem_range in [
    ("Compound A", (5.0, 95.0, 1e-7, 1.2), 3.0, (2, 5)),  # high potency, steep slope
    ("Compound B", (8.0, 85.0, 5e-6, 0.9), 3.5, (2.5, 5.5)),  # lower potency, shallower slope
]:
    truth = bottom + (top - bottom) / (1 + (ec50 / conc) ** hill)
    measured = truth + np.random.normal(0, noise, len(conc))
    sem = np.random.uniform(*sem_range, len(conc))
    rows.append(pd.DataFrame({CONCENTRATION: conc, RESPONSE: measured, COMPOUND: name, SEM: sem}))
df = pd.concat(rows, ignore_index=True)


# Plot
def four_pl(c, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / c) ** hill)


compounds = list(df[COMPOUND].unique())
colors = [IMPRINT_PALETTE[i] for i in range(len(compounds))]
log_all = np.log10(df[CONCENTRATION].dropna())
conc_smooth = np.logspace(log_all.min() - 0.5, log_all.max() + 0.5, 200)

# Empty frames keep every layer defined when no compound has enough points to fit
fit_frames = [pd.DataFrame(columns=[LOG_CONC, RESPONSE, COMPOUND, CONCENTRATION])]
ec50_frames = [pd.DataFrame(columns=["x0", "y0", "x1", "y1", COMPOUND])]
asym_frames = [pd.DataFrame(columns=[RESPONSE, COMPOUND])]
label_frames = [pd.DataFrame(columns=[LOG_CONC, RESPONSE, LABEL, COMPOUND])]
band = pd.DataFrame(columns=[LOG_CONC, LOWER, UPPER])
for name in compounds:
    sub = df[df[COMPOUND] == name].dropna(subset=[CONCENTRATION, RESPONSE])
    c, y = sub[CONCENTRATION].to_numpy(), sub[RESPONSE].to_numpy()
    if len(c) < 5:  # a 4-parameter fit needs more points than parameters
        continue
    p0 = [y.min(), y.max(), np.sqrt(c.min() * c.max()), 1.0]
    popt, pcov = curve_fit(four_pl, c, y, p0=p0, maxfev=10000)
    bottom, top, ec50, _ = popt
    half = bottom + (top - bottom) / 2
    fit_frames.append(
        pd.DataFrame(
            {
                LOG_CONC: np.log10(conc_smooth),
                RESPONSE: four_pl(conc_smooth, *popt),
                COMPOUND: name,
                CONCENTRATION: conc_smooth,
            }
        )
    )
    ec50_frames.append(
        pd.DataFrame(
            {
                "x0": [np.log10(conc_smooth[0]), np.log10(ec50)],
                "y0": [half, (df[RESPONSE] - df[SEM]).min()],
                "x1": [np.log10(ec50)] * 2,
                "y1": [half] * 2,
                COMPOUND: name,
            }
        )
    )
    asym_frames.append(pd.DataFrame({RESPONSE: [bottom, top], COMPOUND: name}))
    label_frames.append(
        pd.DataFrame(
            {
                LOG_CONC: [np.log10(ec50)],
                RESPONSE: [half + 0.08 * (top - bottom)],
                LABEL: [f"EC₅₀ = {ec50:.1e} M"],
                COMPOUND: name,
            }
        )
    )
    if band.empty:  # 95% CI for the first fitted compound via parameter covariance propagation
        err = np.sqrt(np.diag(pcov))
        band = pd.DataFrame(
            {
                LOG_CONC: np.log10(conc_smooth),
                LOWER: four_pl(conc_smooth, bottom + err[0], top - err[1], ec50, popt[3]),
                UPPER: four_pl(conc_smooth, bottom - err[0], top + err[1], ec50, popt[3]),
            }
        )

df_fit, df_ec50, df_asym = pd.concat(fit_frames), pd.concat(ec50_frames), pd.concat(asym_frames)
df_labels = pd.concat(label_frames)
df_points = df.copy()
df_points[LOG_CONC] = np.log10(df[CONCENTRATION])
df_points[LOWER] = df[RESPONSE] - df[SEM]
df_points[UPPER] = df[RESPONSE] + df[SEM]
tick_logs = list(range(int(np.floor(log_all.min())), int(np.ceil(log_all.max())) + 1))
title = "curve-dose-response · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # 95% CI band for the first compound
    + geom_ribbon(
        data=band,
        mapping=aes(x=LOG_CONC, ymin=LOWER, ymax=UPPER),
        fill=colors[0],
        alpha=0.12,
        color="transparent",
        size=0,
    )
    # Asymptote lines, dashed
    + geom_hline(
        data=df_asym, mapping=aes(yintercept=RESPONSE, color=COMPOUND), linetype="dashed", size=0.6, alpha=0.35
    )
    # EC50 crosshair reference lines
    + geom_segment(
        data=df_ec50,
        mapping=aes(x="x0", y="y0", xend="x1", yend="y1", color=COMPOUND),
        linetype="dashed",
        size=0.7,
        alpha=0.6,
    )
    # Fitted sigmoid curves with interactive tooltips
    + geom_line(
        data=df_fit,
        mapping=aes(x=LOG_CONC, y=RESPONSE, color=COMPOUND),
        size=2.2,
        tooltips=layer_tooltips()
        .line(f"@{{{COMPOUND}}}")
        .line(f"Conc: @{{{CONCENTRATION}}}")
        .line(f"Response: @{{{RESPONSE}}}"),
    )
    # SEM error bars
    + geom_errorbar(
        data=df_points, mapping=aes(x=LOG_CONC, ymin=LOWER, ymax=UPPER, color=COMPOUND), width=0.08, size=0.7
    )
    # Data points with tooltips
    + geom_point(
        data=df_points,
        mapping=aes(x=LOG_CONC, y=RESPONSE, color=COMPOUND),
        size=5,
        shape=16,
        tooltips=layer_tooltips()
        .line(f"@{{{COMPOUND}}}")
        .line(f"Conc: @{{{CONCENTRATION}}}")
        .line(f"Response: @{{{RESPONSE}}} ± @{{{SEM}}}"),
    )
    # EC50 value annotations, right-aligned at the EC50 so the rising curve stays clear
    + geom_text(
        data=df_labels,
        mapping=aes(x=LOG_CONC, y=RESPONSE, label=LABEL, color=COMPOUND),
        size=5,
        fontface="italic",
        hjust="right",
        nudge_x=-0.04,
        show_legend=False,
    )
    + scale_color_manual(values=colors)
    + scale_x_continuous(breaks=tick_logs, labels=[f"1e{k}" for k in tick_logs])
    + labs(x=CONCENTRATION, y=RESPONSE, title=title, color="")
    + theme(
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, face="bold"),
        legend_text=element_text(size=10, color=INK_SOFT),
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
        plot_margin=[30, 30, 20, 20],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
