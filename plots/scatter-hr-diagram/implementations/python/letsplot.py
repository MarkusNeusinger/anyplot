"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_text,
    ggplot,
    ggsize,
    guides,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_log10,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SPECTRAL_CLASSES = ["O", "B", "A", "F", "G", "K", "M"]  # hot to cool, the HR-diagram convention
SPECTRAL_FLOORS = [30000, 10000, 7500, 6000, 5200, 3700, 0]  # lower temperature bound (K) of each class
# Semantic colors: Imprint members nearest to the astrophysical colour of each class
SPECTRAL_COLORS = {
    "O": "#C475FD",  # lavender, hot violet O-type
    "B": "#4467A3",  # blue
    "A": "#2ABCCD",  # cyan, blue-white A-type
    "F": "#BD8233",  # ochre, yellow-white F-type
    "G": "#99B314",  # lime, solar-yellow G-type
    "K": "#954477",  # rose, orange K-type
    "M": "#AE3030",  # matte red, cool M-type
}
SUN_NAME = "Sun"

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Main sequence (diagonal band from hot/bright to cool/dim)
n_main = 200
main_temp = 10 ** np.random.uniform(np.log10(3000), np.log10(35000), n_main)
main_log_lum = 4.0 * (np.log10(main_temp) - np.log10(5778))
main_log_lum += np.random.normal(0, 0.25, n_main)
main_luminosity = 10**main_log_lum

# Red giants (cool but bright)
n_giants = 40
giant_temp = np.random.uniform(3200, 5500, n_giants)
giant_luminosity = 10 ** np.random.uniform(1.0, 3.5, n_giants)

# Supergiants (very bright, wide temp range)
n_super = 25
super_temp = np.random.uniform(3500, 30000, n_super)
super_luminosity = 10 ** np.random.uniform(3.5, 5.5, n_super)

# White dwarfs (hot but very dim)
n_dwarfs = 30
dwarf_temp = np.random.uniform(5000, 30000, n_dwarfs)
dwarf_luminosity = 10 ** np.random.uniform(-4, -1.5, n_dwarfs)

# The Sun closes the table as a named reference star
temperature = np.concatenate([main_temp, giant_temp, super_temp, dwarf_temp, [5778]])
luminosity = np.concatenate([main_luminosity, giant_luminosity, super_luminosity, dwarf_luminosity, [1.0]])
region = (
    ["Main Sequence"] * n_main
    + ["Red Giants"] * n_giants
    + ["Supergiants"] * n_super
    + ["White Dwarfs"] * n_dwarfs
    + ["Main Sequence"]
)
star_name = [""] * (len(temperature) - 1) + [SUN_NAME]

spectral_type = np.select(
    [temperature >= floor for floor in SPECTRAL_FLOORS[:-1]], SPECTRAL_CLASSES[:-1], default=SPECTRAL_CLASSES[-1]
)

df = pd.DataFrame(
    {
        TEMPERATURE: temperature,
        LUMINOSITY: luminosity,
        SPECTRAL_TYPE: spectral_type,
        STAR_NAME: star_name,
        REGION: region,
    }
)

# Plot
stars = df[df[STAR_NAME] != SUN_NAME]
sun = df[df[STAR_NAME] == SUN_NAME]
sun_label = sun.assign(label="☉ " + sun[STAR_NAME])
sun_label[TEMPERATURE] *= 1.35  # the label sits right of the marker on the reversed axis
sun_label[LUMINOSITY] *= 4

# Region labels: temperature quantile of the population, luminosity as a statistic of it times a factor
LABEL_ANCHORS = {
    "Main Sequence": (0.85, "median", 0.006),
    "Red Giants": (0.5, "max", 2.5),
    "Supergiants": (0.45, "median", 0.3),
    "White Dwarfs": (0.5, "min", 5),
}
label_rows = []
for name, (t_quantile, lum_stat, factor) in LABEL_ANCHORS.items():
    members = stars[stars[REGION] == name]
    label_rows.append((members[TEMPERATURE].quantile(t_quantile), members[LUMINOSITY].agg(lum_stat) * factor, name))
region_labels = pd.DataFrame(label_rows, columns=[TEMPERATURE, LUMINOSITY, "label"])

# Spectral class letters along the top: at each class's temperature range, staggered to avoid bunching
upper = [stars[TEMPERATURE].max() * 1.15] + SPECTRAL_FLOORS[:-1]
lower = SPECTRAL_FLOORS[:-1] + [stars[TEMPERATURE].min()]
class_x = np.sqrt(np.array(upper) * np.array(lower))
top_lum = stars[LUMINOSITY].max()
spectral_axis_labels = pd.DataFrame(
    {
        TEMPERATURE: class_x,
        LUMINOSITY: [top_lum * (1.6 if i % 2 == 0 else 0.6) for i in range(len(class_x))],
        "label": SPECTRAL_CLASSES,
    }
)

TITLE = "scatter-hr-diagram · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(TITLE)) if len(TITLE) > 67 else 16

plot = (
    ggplot(stars, aes(x=TEMPERATURE, y=LUMINOSITY))
    + geom_point(
        size=4.5,
        alpha=0.75,
        shape=21,
        stroke=1.0,
        mapping=aes(fill=SPECTRAL_TYPE),
        color=INK_MUTED,
        tooltips=layer_tooltips()
        .line(f"@{{{REGION}}}")
        .line(f"Temperature|@{{{TEMPERATURE}}} K")
        .line(f"Luminosity|@{{{LUMINOSITY}}} L☉")
        .line(f"Spectral Type|@{{{SPECTRAL_TYPE}}}"),
    )
    + geom_text(
        data=region_labels,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY, label="label"),
        size=4,
        color=INK_MUTED,
        fontface="bold_italic",
        inherit_aes=False,
    )
    + geom_text(
        data=spectral_axis_labels,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY, label="label"),
        size=4.5,
        color=INK_SOFT,
        fontface="bold",
        inherit_aes=False,
    )
    + scale_x_continuous(trans="reverse", expand=[0.04, 0], format=",d")
    + scale_y_log10(limits=[stars[LUMINOSITY].min() / 3, top_lum * 6])
    + scale_fill_manual(
        values=[SPECTRAL_COLORS.get(k, IMPRINT_PALETTE[i]) for i, k in enumerate(SPECTRAL_CLASSES)],
        limits=SPECTRAL_CLASSES,
    )
    + guides(color="none")
    + labs(title=TITLE)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=title_size, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major=element_line(color=INK_MUTED, size=0.2),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_line(color=INK_SOFT, size=0.3),
        plot_margin=[30, 40, 20, 20],
    )
)

# The Sun is drawn only when the table holds it
if not sun.empty:
    plot = (
        plot
        + geom_point(
            data=sun,
            mapping=aes(x=TEMPERATURE, y=LUMINOSITY),
            color="#FFD700",
            fill="#FFD700",
            size=9,
            shape=21,
            stroke=2.0,
            inherit_aes=False,
        )
        + geom_text(
            data=sun_label,
            mapping=aes(x=TEMPERATURE, y=LUMINOSITY, label="label"),
            size=5,
            color="#FFD700",
            fontface="bold",
            inherit_aes=False,
        )
    )

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
