"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
import sys


# Prevent this file from shadowing the plotnine library when run by name
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

import numpy as np
import pandas as pd
from mizani.transforms import trans_new
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_log10,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
# Spectral types take the closest Imprint members in the conventional order (semantic exception):
# blue for O, cyan for B, a pale lavender for A (white), amber for F, ochre for G, rose for K, matte red for M.
SPECTRAL_COLORS = {
    "O": "#4467A3",  # blue (> 30 000 K)
    "B": "#2ABCCD",  # cyan (10 000 – 30 000 K)
    "A": "#C475FD",  # lavender, the pale tone for white (7 500 – 10 000 K)
    "F": "#DDCC77",  # amber anchor (6 000 – 7 500 K)
    "G": "#BD8233",  # ochre (5 200 – 6 000 K)
    "K": "#954477",  # rose, between ochre and red (3 700 – 5 200 K)
    "M": "#AE3030",  # matte red (< 3 700 K)
}
TEMPERATURE_BINS = [0, 3700, 5200, 6000, 7500, 10000, 30000, np.inf]  # kelvin, M → O

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star name"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Main sequence: steep mass-luminosity relation (O dwarfs reach ~1e5 L☉), with scatter
n_main = 250
main_log_temp = np.random.uniform(np.log10(2800), np.log10(38000), n_main)
main_temp = 10**main_log_temp
# Piecewise log-log relation through ~1e5 L☉ at 35 000 K, 40 at 10 000 K, 1 at 5 772 K, 0.003 at 3 000 K
main_knots_t = np.log10([2800, 3000, 5772, 10000, 35000, 38000])
main_knots_l = [-2.8, -2.52, 0.0, 1.6, 5.0, 5.2]
main_log_lum = np.interp(main_log_temp, main_knots_t, main_knots_l) + np.random.normal(0, 0.15, n_main)
main_lum = 10**main_log_lum

# Red giants (cool but luminous)
n_giants = 60
giant_temp = np.random.uniform(3200, 5200, n_giants)
giant_lum = 10 ** np.random.uniform(1.0, 3.0, n_giants)

# Supergiants (very luminous, broad temp range)
n_super = 25
super_temp = np.random.uniform(3500, 28000, n_super)
super_lum = 10 ** np.random.uniform(3.5, 5.5, n_super)

# White dwarfs (hot but very dim)
n_wd = 40
wd_temp = np.random.uniform(5000, 30000, n_wd)
# a narrow sloping band: ~0.02 L☉ at 20 000 K and ~0.0015 L☉ at 10 000 K
wd_lum = 10 ** (-2.82 + 3.72 * (np.log10(wd_temp) - 4.0) + np.random.normal(0, 0.15, n_wd))

# The Sun closes the table as a named reference star on the main sequence
temperatures = np.concatenate([main_temp, giant_temp, super_temp, wd_temp, [5778]])
luminosities = np.concatenate([main_lum, giant_lum, super_lum, wd_lum, [1.0]])
regions = (
    ["Main Sequence"] * n_main
    + ["Red Giants"] * n_giants
    + ["Supergiants"] * n_super
    + ["White Dwarfs"] * n_wd
    + ["Main Sequence"]
)
star_names = [None] * (len(temperatures) - 1) + ["Sun"]
spectral = pd.cut(temperatures, bins=TEMPERATURE_BINS, labels=["M", "K", "G", "F", "A", "B", "O"], ordered=False)

df = pd.DataFrame(
    {
        TEMPERATURE: temperatures,
        LUMINOSITY: luminosities,
        SPECTRAL_TYPE: pd.Categorical(spectral, categories=["O", "B", "A", "F", "G", "K", "M"]),
        STAR_NAME: star_names,
        REGION: regions,
    }
)

# Plot: reads only df and the constants above
# The most populous region is the main sequence; the others are labelled beside their own stars
main_region = df[REGION].value_counts().idxmax()
main_seq = df[df[REGION] == main_region]
named = df[df[STAR_NAME].notna()]

# Main-sequence fit in log-log space, drawn from its coolest to its hottest star
fit_rows = main_seq[[TEMPERATURE, LUMINOSITY]].dropna()
slope, intercept = np.polyfit(np.log10(fit_rows[TEMPERATURE]), np.log10(fit_rows[LUMINOSITY]), 1)
fit_temp = np.geomspace(fit_rows[TEMPERATURE].min(), fit_rows[TEMPERATURE].max(), 50)
fit = pd.DataFrame({TEMPERATURE: fit_temp, LUMINOSITY: 10 ** (slope * np.log10(fit_temp) + intercept)})
fit_label = "Log-log fit, main sequence"

# Log temperature axis, hot on the left; breaks stay readable whatever range a table covers
TEMPERATURE_BREAKS = [30000, 10000, 5000, 3000]
hot_left_log = trans_new("hot_left_log", lambda x: -np.log10(x), lambda x: 10.0 ** (-np.asarray(x)))


# Labels stand beside their own stars, in the empty space off the band
def band_at(temp):
    return 10 ** (slope * np.log10(temp) + intercept)


label_rows = [(row[STAR_NAME], row[TEMPERATURE], row[LUMINOSITY] * 0.2, INK) for _, row in named.iterrows()]
# Above the band where the giants do not reach, and below it toward the hot end
main_x = fit_rows[TEMPERATURE].quantile(0.28) * 1.3
label_rows.append((main_region, main_x, band_at(main_x) * 40, INK_MUTED))
fit_right = fit_rows[TEMPERATURE].quantile(0.45)
label_rows.append((fit_label, fit_right * 1.9, band_at(fit_right) * 0.2, INK_SOFT))
for region, stars in df[df[REGION] != main_region].groupby(REGION, sort=False):
    above_band = stars[LUMINOSITY].median() > main_seq[LUMINOSITY].median()
    label_rows.append(
        (region, stars[TEMPERATURE].median(), stars[LUMINOSITY].max() * (2.2 if above_band else 3), INK_MUTED)
    )

plot = (
    ggplot(df, aes(x=TEMPERATURE, y=LUMINOSITY, color=SPECTRAL_TYPE))
    + geom_point(size=2.5, alpha=0.65, stroke=0.3)
    + geom_line(data=fit, mapping=aes(x=TEMPERATURE, y=LUMINOSITY), color=INK_SOFT, size=0.7, inherit_aes=False)
    + geom_point(
        data=named,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY),
        color=INK,
        fill="#DDCC77",
        size=3.6,
        shape="D",
        stroke=1.0,
        inherit_aes=False,
    )
    + scale_x_continuous(trans=hot_left_log, breaks=TEMPERATURE_BREAKS, labels=lambda b: [f"{v:,.0f}" for v in b])
    + scale_y_log10()
    + scale_color_manual(values=SPECTRAL_COLORS, limits=list(SPECTRAL_COLORS), name=SPECTRAL_TYPE)
    + labs(title="scatter-hr-diagram · python · plotnine · anyplot.ai")
    + guides(color=guide_legend(override_aes={"size": 4, "alpha": 1}))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 8}),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_minor=element_blank(),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_margin=0.04,
    )
)
for text, x, y, ink in label_rows:
    plot += annotate("text", x=x, y=y, label=text, color=ink, size=9, fontstyle="italic", fontweight="bold", alpha=0.95)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
