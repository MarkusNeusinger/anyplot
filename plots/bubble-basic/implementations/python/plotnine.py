""" anyplot.ai
bubble-basic: Basic Bubble Chart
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
    geom_point,
    ggplot,
    guide_legend,
    labs,
    scale_fill_manual,
    scale_size_area,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
GDP = "GDP per capita (USD thousands)"  # role: x
LIFE_EXPECTANCY = "Life expectancy (years)"  # role: y
POPULATION = "Population (M)"  # role: size
REGION = "Region (invented)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("countries.csv")
np.random.seed(42)

region_params = {
    "Ostrenia": {"n": 18, "gdp_mean": 25, "gdp_std": 18, "le_base": 72, "pop_mean": 3.6},
    "Nordalia": {"n": 18, "gdp_mean": 45, "gdp_std": 15, "le_base": 75, "pop_mean": 2.6},
    "Vesperia": {"n": 18, "gdp_mean": 30, "gdp_std": 20, "le_base": 70, "pop_mean": 3.2},
    "Sudmarra": {"n": 18, "gdp_mean": 12, "gdp_std": 10, "le_base": 62, "pop_mean": 3.0},
}

rows = []
for region, p in region_params.items():
    gdp = np.abs(np.random.normal(p["gdp_mean"], p["gdp_std"], p["n"]))
    gdp = np.clip(gdp, 3, 85)
    le = p["le_base"] + 0.15 * gdp + np.random.normal(0, 2.5, p["n"])
    le = np.clip(le, 52, 85)
    pop = np.random.lognormal(mean=p["pop_mean"], sigma=0.55, size=p["n"])
    pop = np.clip(pop, 4, 100)
    for i in range(p["n"]):
        rows.append({GDP: gdp[i], LIFE_EXPECTANCY: le[i], POPULATION: pop[i], REGION: region})

df = pd.DataFrame(rows)

# Plot
groups = df[REGION].unique().tolist()
size_max = df[POPULATION].max()
plot = (
    ggplot(df, aes(x=GDP, y=LIFE_EXPECTANCY, size=POPULATION, fill=REGION))
    # Page-colored outline separates overlapping translucent bubbles
    + geom_point(color=PAGE_BG, alpha=0.6, stroke=0.5)
    # limits start at 0 so bubble area (not radius) is proportional to the value;
    # override_aes draws the legend bubbles like the data marks in a neutral ink fill
    + scale_size_area(
        max_size=15,
        limits=(0, size_max),
        breaks=[b for b in (10, 50, 100) if b <= size_max],
        name=POPULATION,
        guide=guide_legend(override_aes={"fill": INK_SOFT, "color": PAGE_BG, "alpha": 0.6}),
    )
    # override_aes enlarges the Region keys from small dots to bubble-sized markers
    + scale_fill_manual(
        values=IMPRINT_PALETTE, limits=groups, name=REGION, guide=guide_legend(override_aes={"size": 5, "alpha": 0.6})
    )
    + labs(title="bubble-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_margin_right=0.025,
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=14, color=INK),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_size=14,
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
