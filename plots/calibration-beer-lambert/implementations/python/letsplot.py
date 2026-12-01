""" anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave
from scipy import stats


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 = calibration standards and fit; position 5 = unknown sample
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
FOCAL = IMPRINT_PALETTE[4]

# Constants
CONFIDENCE = 0.95  # coverage of the prediction interval
UNKNOWN_SHARE = 0.63  # the unknown sample reads at this share of the highest standard's absorbance

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Data: replace this block with your own table, for example df = pd.read_csv("standards.csv")
# Calibration standards for UV-Vis spectrophotometry (Cu2+ at 810 nm), blank included
rng = np.random.default_rng(42)
conc = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
absorb = 0.045 * conc + rng.normal(0, 0.008, len(conc))
absorb[0] = max(0.002, absorb[0])
df = pd.DataFrame({CONCENTRATION: conc, ABSORBANCE: absorb})

# Plot: reads only df and the constants above
x = df[CONCENTRATION].to_numpy()
y = df[ABSORBANCE].to_numpy()
n = len(df)

fit = stats.linregress(x, y)
slope, intercept, r_squared = fit.slope, fit.intercept, fit.rvalue**2

# Prediction interval around the fit, over the standards' range plus a little
x_span = x.max() - x.min()
y_span = y.max() - y.min()
x_fit = np.linspace(x.min(), x.max() + 0.04 * x_span, 200)
y_fit = slope * x_fit + intercept
resid_se = np.sqrt(np.sum((y - (slope * x + intercept)) ** 2) / (n - 2))
t_val = stats.t.ppf(0.5 + CONFIDENCE / 2, n - 2)
pi = t_val * resid_se * np.sqrt(1 + 1 / n + (x_fit - x.mean()) ** 2 / np.sum((x - x.mean()) ** 2))
df_fit = pd.DataFrame({CONCENTRATION: x_fit, ABSORBANCE: y_fit, "upper": y_fit + pi, "lower": y_fit - pi})

# Unknown sample: concentration read back from its absorbance through the fit
unknown_abs = UNKNOWN_SHARE * y.max()
unknown_conc = (unknown_abs - intercept) / slope
df_unknown = pd.DataFrame({CONCENTRATION: [unknown_conc], ABSORBANCE: [unknown_abs]})
df_segments = pd.DataFrame(
    {"x": [x.min(), unknown_conc], "y": [unknown_abs, y.min()], "xend": [unknown_conc] * 2, "yend": [unknown_abs] * 2}
)

# Annotations: positions in data units derived from the data's extent
df_eq = pd.DataFrame(
    {
        "x": [x.min() + 0.03 * x_span],
        "y": [y.max() + 0.05 * y_span],
        "label": [f"y = {slope:.4f}x + {intercept:.4f}\nR² = {r_squared:.5f}"],
    }
)
df_unknown_label = pd.DataFrame(
    {
        "x": [unknown_conc + 0.05 * x_span],
        "y": [unknown_abs - 0.12 * y_span],
        "label": [f"Unknown\n({unknown_conc:.1f} mg/L, A = {unknown_abs:.2f})"],
    }
)

df_band_label = pd.DataFrame(
    {"x": [x_fit[-1]], "y": [(y_fit + pi)[-1] + 0.05 * y_span], "label": [f"{CONFIDENCE:.0%} prediction interval"]}
)

x_lim = [x.min() - 0.04 * x_span, x.max() + 0.12 * x_span]
y_lim = [y.min() - 0.04 * y_span, y.max() + 0.16 * y_span]

# layer_tooltips() is a lets-plot feature for the interactive HTML output
plot = (
    ggplot()
    + geom_ribbon(
        aes(x=CONCENTRATION, ymin="lower", ymax="upper"), data=df_fit, fill=BRAND, color=BRAND, size=0.3, alpha=0.12
    )
    + geom_line(aes(x=CONCENTRATION, y=ABSORBANCE), data=df_fit, color=BRAND, size=1.0)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=df_segments, color=FOCAL, size=0.7, linetype="dashed"
    )
    + geom_point(
        aes(x=CONCENTRATION, y=ABSORBANCE),
        data=df,
        fill=BRAND,
        color="white",
        size=3.5,
        alpha=0.9,
        shape=21,
        stroke=1.0,
        tooltips=layer_tooltips()
        .title("Calibration Standard")
        .line(f"Concentration: @{{{CONCENTRATION}}} mg/L")
        .line(f"Absorbance: @{{{ABSORBANCE}}}"),
    )
    + geom_point(
        aes(x=CONCENTRATION, y=ABSORBANCE),
        data=df_unknown,
        fill=FOCAL,
        color="white",
        size=3.0,
        shape=23,
        stroke=1.0,
        tooltips=layer_tooltips()
        .title("Unknown Sample")
        .line(f"Concentration: @{{{CONCENTRATION}}} mg/L")
        .line(f"Absorbance: @{{{ABSORBANCE}}}"),
    )
    + geom_text(aes(x="x", y="y", label="label"), data=df_eq, size=6, color=INK, family="monospace", hjust=0)
    + geom_text(
        aes(x="x", y="y", label="label"), data=df_unknown_label, size=5.5, color=FOCAL, hjust=0, fontface="italic"
    )
    + geom_text(aes(x="x", y="y", label="label"), data=df_band_label, size=5, color=INK_SOFT, hjust=1)
    + labs(x=CONCENTRATION, y=ABSORBANCE, title="calibration-beer-lambert · python · letsplot · anyplot.ai")
    + coord_cartesian(xlim=x_lim, ylim=y_lim)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=16, color=INK, face="bold"),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_ticks=element_blank(),
        axis_ticks_length=0,
        plot_margin=[30, 40, 20, 20],
    )
)

# Save theme-suffixed PNG (3200×1800 via ggsize(800,450) × scale=4) and interactive HTML
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
