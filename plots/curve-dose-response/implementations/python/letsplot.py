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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def four_pl(conc, bottom, top, ec50, hill):
    """4PL model: response = Bottom + (Top - Bottom) / (1 + (EC50/conc)^Hill)."""
    return bottom + (top - bottom) / (1 + (ec50 / conc) ** hill)


CI_Z = 1.96  # 95 % band

# Columns: set these to your table's column names
COMPOUND = "Compound"  # role: compound
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
SEM = "SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("assay.csv")
# Synthetic dose-response for two compounds: A is potent and steep, B is weaker and shallower
np.random.seed(42)
concentrations = np.logspace(-9, -4, 8)
truth = {"Compound A": (5.0, 95.0, 1e-7, 1.2, 3.0, (2, 5)), "Compound B": (8.0, 85.0, 5e-6, 0.9, 3.5, (2.5, 5.5))}
parts = []
for name, (bottom, top, ec50, hill, noise, sem_range) in truth.items():
    response = four_pl(concentrations, bottom, top, ec50, hill) + np.random.normal(0, noise, len(concentrations))
    sem = np.random.uniform(*sem_range, len(concentrations))
    parts.append(pd.DataFrame({COMPOUND: name, CONCENTRATION: concentrations, RESPONSE: response, SEM: sem}))
df = pd.concat(parts, ignore_index=True)

# Plot
LOG_CONC = "log_conc"
points = df.dropna(subset=[CONCENTRATION, RESPONSE]).copy()
points[LOG_CONC] = np.log10(points[CONCENTRATION])
points["ymin"] = points[RESPONSE] - points[SEM]
points["ymax"] = points[RESPONSE] + points[SEM]
compounds = list(points[COMPOUND].unique())
grid_conc = np.logspace(points[LOG_CONC].min() - 0.5, points[LOG_CONC].max() + 0.5, 200)
x_span = np.log10(grid_conc[-1]) - np.log10(grid_conc[0])
y_span = (points["ymax"].max() - points["ymin"].min()) or 1.0

fit_rows, ref_rows, cross_rows, label_rows = [], [], [], []
for name in compounds:
    sub = points[points[COMPOUND] == name]
    conc, resp = sub[CONCENTRATION].to_numpy(), sub[RESPONSE].to_numpy()
    if len(sub) <= 4:  # a 4PL needs more points than parameters
        continue
    p0 = [resp.min(), resp.max(), np.sqrt(conc.min() * conc.max()), 1.0]
    popt, pcov = curve_fit(four_pl, conc, resp, p0=p0, maxfev=10000)
    bottom, top, ec50, _ = popt
    half = (bottom + top) / 2
    fitted = four_pl(grid_conc, *popt)
    # 95 % band by the delta method: the full parameter covariance, not just Bottom and Top
    steps = 1e-6 * np.abs(popt)
    jac = np.column_stack(
        [(four_pl(grid_conc, *(popt + np.eye(4)[k] * steps[k])) - fitted) / steps[k] for k in range(4)]
    )
    half_width = CI_Z * np.sqrt(np.einsum("ij,jk,ik->i", jac, pcov, jac))
    fit_rows.append(
        pd.DataFrame(
            {
                COMPOUND: name,
                LOG_CONC: np.log10(grid_conc),
                CONCENTRATION: grid_conc,
                RESPONSE: fitted,
                "lower": fitted - half_width,
                "upper": fitted + half_width,
            }
        )
    )
    ref_rows += [(name, top), (name, bottom)]
    log_ec50 = np.log10(ec50)
    cross_rows += [
        (name, np.log10(grid_conc[0]), half, log_ec50, half),
        (name, log_ec50, points["ymin"].min(), log_ec50, half),
    ]
    label_rows.append((name, log_ec50 - 0.02 * x_span, half + 0.05 * y_span, f"EC₅₀ = {ec50:.1e} M"))

fits = (
    pd.concat(fit_rows, ignore_index=True)
    if fit_rows
    else pd.DataFrame(columns=[COMPOUND, LOG_CONC, RESPONSE, "lower", "upper"])
)
band = fits[fits[COMPOUND] == compounds[0]]
refs = pd.DataFrame(ref_rows, columns=[COMPOUND, "level"])
cross = pd.DataFrame(cross_rows, columns=[COMPOUND, "x", "y", "xend", "yend"])
labels = pd.DataFrame(label_rows, columns=[COMPOUND, "x", "y", "label"])

title = "curve-dose-response · python · letsplot · anyplot.ai"
tick_range = range(int(np.ceil(points[LOG_CONC].min())), int(np.floor(points[LOG_CONC].max())) + 1)
point_tooltips = (
    layer_tooltips().line("@" + COMPOUND).line(f"Conc: @{{{CONCENTRATION}}}").line(f"Response: @{{{RESPONSE}}}")
)
curve_tooltips = (
    layer_tooltips().line("@" + COMPOUND).line(f"Conc: @{{{CONCENTRATION}}}").line(f"Response: @{{{RESPONSE}}}")
)

plot = (
    ggplot()
    # 95 % CI band for the first compound, without an outline
    + geom_ribbon(
        data=band,
        mapping=aes(x=LOG_CONC, ymin="lower", ymax="upper"),
        fill=IMPRINT_PALETTE[0],
        color="transparent",
        size=0,
        alpha=0.15,
    )
    # Top and bottom asymptotes, dashed and faint
    + geom_hline(
        data=refs,
        mapping=aes(yintercept="level", color=COMPOUND),
        linetype="dashed",
        size=0.6,
        alpha=0.35,
        show_legend=False,
    )
    # EC50 crosshairs meeting the curve at the half-maximal response
    + geom_segment(
        data=cross,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", color=COMPOUND),
        linetype="dashed",
        size=0.7,
        alpha=0.6,
        show_legend=False,
    )
    # Fitted sigmoid curves
    + geom_line(data=fits, mapping=aes(x=LOG_CONC, y=RESPONSE, color=COMPOUND), size=2.2, tooltips=curve_tooltips)
    # SEM error bars
    + geom_errorbar(
        data=points, mapping=aes(x=LOG_CONC, ymin="ymin", ymax="ymax", color=COMPOUND), width=0.08, size=0.7
    )
    # Measured points
    + geom_point(
        data=points,
        mapping=aes(x=LOG_CONC, y=RESPONSE, color=COMPOUND, fill=COMPOUND),
        size=5,
        shape=21,
        stroke=1.5,
        tooltips=point_tooltips,
    )
    # EC50 values, right-aligned to the left of the crosshair and clear of the curve
    + geom_text(
        data=labels,
        mapping=aes(x="x", y="y", label="label", color=COMPOUND),
        size=5,
        fontface="italic",
        hjust=1,
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=list(tick_range), labels=[f"1e{k}" for k in tick_range])
    + labs(x=CONCENTRATION, y=RESPONSE, title=title, color="", fill="")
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
