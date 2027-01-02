"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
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
AMBER = "#DDCC77"  # Imprint warning anchor, used for the Sun

# Constants
# Spectral classes, hot to cool, with the lower temperature bound of each class (K)
SPECTRAL_CLASSES = {"O": 30000, "B": 10000, "A": 7500, "F": 6000, "G": 5200, "K": 3700, "M": 0}
# Semantic exception: conventional star colors mapped to the nearest Imprint members
SPECTRAL_COLORS = {
    "O": IMPRINT_PALETTE[1],  # lavender: hot violet O-type
    "B": IMPRINT_PALETTE[2],  # blue
    "A": IMPRINT_PALETTE[5],  # cyan: blue-white A-type
    "F": "#F2EBC8",  # pale amber: yellow-white F-type
    "G": AMBER,  # amber: solar-yellow G-type
    "K": IMPRINT_PALETTE[3],  # ochre: orange K-type
    "M": IMPRINT_PALETTE[4],  # matte red: cool red M-type
}
# Label offsets (x, y factors) from each region's median position, so a label sits beside its population
LABEL_SHIFT = {
    "Main Sequence": (2.1, 3.3),
    "Red Giants": (1.4, 0.3),
    "Supergiants": (0.6, 4),
    "White Dwarfs": (1.6, 75),
}
SUN_TEMPERATURE = 5778  # K
SUN_LUMINOSITY = 1.0  # L☉
LABEL = "annotation"  # annotation text column of the label layers' own frames, not a column of df

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral Type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Main sequence: diagonal band from hot and bright to cool and dim, steeper on the hot side
n_main = 200
main_temp = 10 ** np.random.uniform(np.log10(3000), np.log10(35000), n_main)
log_ratio = np.log10(main_temp / SUN_TEMPERATURE)
main_log_lum = np.where(log_ratio > 0, 6.0, 8.8) * log_ratio + np.random.normal(0, 0.25, n_main)

# Red giants: cool but bright
n_giants = 40
giant_temp = np.random.uniform(3200, 5500, n_giants)
giant_log_lum = np.random.uniform(1.0, 3.5, n_giants)

# Supergiants: very bright, wide temperature range
n_super = 25
super_temp = np.random.uniform(3500, 30000, n_super)
super_log_lum = np.random.uniform(3.5, 5.5, n_super)

# White dwarfs: hot but very dim
n_dwarfs = 30
dwarf_temp = np.random.uniform(5000, 30000, n_dwarfs)
dwarf_log_lum = np.random.uniform(-4, -1.5, n_dwarfs)

temperature = np.concatenate([main_temp, giant_temp, super_temp, dwarf_temp, [SUN_TEMPERATURE]])
luminosity = np.concatenate(
    [10**main_log_lum, 10**giant_log_lum, 10**super_log_lum, 10**dwarf_log_lum, [SUN_LUMINOSITY]]
)
region = (
    ["Main Sequence"] * n_main
    + ["Red Giants"] * n_giants
    + ["Supergiants"] * n_super
    + ["White Dwarfs"] * n_dwarfs
    + ["Main Sequence"]
)
star_name = [""] * (len(temperature) - 1) + ["Sun"]

df = pd.DataFrame(
    {
        TEMPERATURE: temperature,
        LUMINOSITY: luminosity,
        SPECTRAL_TYPE: pd.cut(
            temperature,
            bins=[-np.inf] + sorted(v for v in SPECTRAL_CLASSES.values() if v) + [np.inf],
            labels=list(SPECTRAL_CLASSES)[::-1],
            right=False,
        ).astype(str),
        STAR_NAME: star_name,
        REGION: region,
    }
)

# Plot
TITLE = "scatter-hr-diagram · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(TITLE)) if len(TITLE) > 67 else 16

present = set(df[SPECTRAL_TYPE])
classes = [c for c in SPECTRAL_CLASSES if c in present] + sorted(present - set(SPECTRAL_CLASSES))
class_colors = [SPECTRAL_COLORS.get(c, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, c in enumerate(classes)]
lum_min, lum_max = df[LUMINOSITY].min(), df[LUMINOSITY].max()
temp_min, temp_max = df[TEMPERATURE].min(), df[TEMPERATURE].max()

# The Sun is the star closest to its known temperature and luminosity
sun_gap = np.hypot(np.log10(df[TEMPERATURE] / SUN_TEMPERATURE), np.log10(df[LUMINOSITY] / SUN_LUMINOSITY))
sun = df.loc[[sun_gap.idxmin()]]
sun_label = sun.copy()
sun_label[TEMPERATURE] = sun[TEMPERATURE] * 1.3
sun_label[LUMINOSITY] = sun[LUMINOSITY] * 0.2
sun_label[LABEL] = "☉ Sun"

# Region labels sit beside their population: the group's median position, shifted by LABEL_SHIFT
region_stats = df.groupby(REGION).agg({TEMPERATURE: "median", LUMINOSITY: lambda lum: 10 ** np.log10(lum).median()})
shift = [LABEL_SHIFT.get(name, (1, 1)) for name in region_stats.index]
region_labels = pd.DataFrame(
    {
        TEMPERATURE: region_stats[TEMPERATURE].to_numpy() * [sx for sx, _ in shift],
        LUMINOSITY: region_stats[LUMINOSITY].to_numpy() * [sy for _, sy in shift],
        LABEL: region_stats.index,
    }
)

# Spectral class letters along the top: each at the geometric center of its class's temperature range
lows = list(SPECTRAL_CLASSES.values())
highs = [temp_max] + lows[:-1]
class_letters = pd.DataFrame(
    {
        TEMPERATURE: [np.sqrt(max(lo, temp_min) * min(hi, temp_max)) for lo, hi in zip(lows, highs, strict=True)],
        LUMINOSITY: [lum_max * (5, 11, 2.2)[i % 3] for i in range(len(lows))],
        LABEL: list(SPECTRAL_CLASSES),
    }
)
class_letters = class_letters[[lo < temp_max and hi > temp_min for lo, hi in zip(lows, highs, strict=True)]]

plot = (
    ggplot(df, aes(x=TEMPERATURE, y=LUMINOSITY))
    + geom_point(
        size=4.5,
        alpha=0.75,
        shape=21,
        stroke=1.0,
        mapping=aes(fill=SPECTRAL_TYPE),
        color=INK_MUTED,
        tooltips=layer_tooltips()
        .line(f"@{{{REGION}}}")
        .line(f"{TEMPERATURE}|@{{{TEMPERATURE}}} K")
        .line(f"{LUMINOSITY}|@{{{LUMINOSITY}}}")
        .line(f"{SPECTRAL_TYPE}|@{{{SPECTRAL_TYPE}}}"),
    )
    + geom_point(
        data=sun,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY),
        color=INK,
        fill=AMBER,
        size=6,
        shape=21,
        stroke=1.5,
        inherit_aes=False,
    )
    + geom_text(
        data=sun_label,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY, label=LABEL),
        size=5,
        color=INK,
        hjust=1,
        fontface="bold",
        inherit_aes=False,
    )
    + geom_text(
        data=region_labels,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY, label=LABEL),
        size=5,
        color=INK_SOFT,
        hjust=1,
        fontface="bold_italic",
        inherit_aes=False,
    )
    + geom_text(
        data=class_letters,
        mapping=aes(x=TEMPERATURE, y=LUMINOSITY, label=LABEL),
        size=4.5,
        color=INK_SOFT,
        fontface="bold",
        inherit_aes=False,
    )
    + scale_x_continuous(trans="reverse", format=",d")
    + scale_y_log10(limits=[lum_min / 3, lum_max * 20])
    + scale_fill_manual(values=class_colors, limits=classes)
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

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
