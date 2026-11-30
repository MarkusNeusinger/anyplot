"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint positions for the spectral classes, hot to cool: green, cyan, lavender, ochre, red
SPECTRAL_COLOR_IDX = [0, 5, 1, 3, 4, 2, 6, 7]
SPECTRAL_BOUNDS = [  # (class, lower temperature bound in K), hot to cool
    ("O/B Stars", 10000),
    ("A Stars", 7500),
    ("F/G Stars", 5200),
    ("K Stars", 3700),
    ("M Stars", 0),
]
SUN_NAME = "The Sun"

# Columns: set these to your table's column names
TEMPERATURE = "Surface Temperature (K)"  # role: temperature
LUMINOSITY = "log₁₀ Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral class"  # role: spectral_type
STAR_NAME = "Star name"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Main sequence stars (diagonal band: hot/bright to cool/dim)
main_temp = np.random.uniform(3000, 35000, 200)
main_lum = np.interp(main_temp, [3000, 5000, 8000, 15000, 35000], [-2, -0.5, 1.5, 3.5, 5.5])
main_lum += np.random.normal(0, 0.3, 200)
# Red giants (cool but luminous), supergiants (very luminous), white dwarfs (hot but dim)
giant_temp, giant_lum = np.random.uniform(3200, 5500, 40), np.random.uniform(1.5, 3.2, 40)
super_temp, super_lum = np.random.uniform(3500, 25000, 15), np.random.uniform(4.0, 5.8, 15)
wd_temp, wd_lum = np.random.uniform(5000, 30000, 30), np.random.uniform(-4, -1.5, 30)

df = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([main_temp, giant_temp, super_temp, wd_temp, [5778.0]]),
        LUMINOSITY: np.concatenate([main_lum, giant_lum, super_lum, wd_lum, [0.0]]),
        REGION: ["main sequence"] * 200
        + ["red giants"] * 40
        + ["supergiants"] * 15
        + ["white dwarfs"] * 30
        + ["main sequence"],
        STAR_NAME: [""] * 285 + [SUN_NAME],
    }
)
df[SPECTRAL_TYPE] = np.select(
    [df[TEMPERATURE] >= lo for _, lo in SPECTRAL_BOUNDS], [name for name, _ in SPECTRAL_BOUNDS], default=""
)
df = df.sort_values(TEMPERATURE, ascending=False, kind="stable").reset_index(drop=True)

# Plot: reads only df and the constants above
sun = df[df[STAR_NAME] == SUN_NAME]
stars = df[df[STAR_NAME] != SUN_NAME]
spectral_groups = stars.groupby(SPECTRAL_TYPE, sort=False)
series_colors = [
    IMPRINT_PALETTE[SPECTRAL_COLOR_IDX[i % len(SPECTRAL_COLOR_IDX)]] for i in range(spectral_groups.ngroups)
]

font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    font_family=font,
    title_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    stroke_width=2.5,
    tooltip_font_size=28,
    tooltip_font_family=font,
    opacity=0.70,
    opacity_hover=0.95,
)

# Axis x is -log10(T): hotter stars sit on the left, the astrophysical convention
x_label_temps = [40000, 25000, 10000, 7500, 5000, 3500, 2500]
x_labels = [{"value": -np.log10(t), "label": f"{t:,} K"} for t in x_label_temps]
x_all = -np.log10(df[TEMPERATURE])
y_all = df[LUMINOSITY]

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="scatter-hr-diagram · python · pygal · anyplot.ai",
    x_title="Hot  ←  Surface Temperature (K)  →  Cool",
    y_title=LUMINOSITY,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=6,
    legend_box_size=22,
    stroke=False,
    dots_size=8,
    show_x_guides=True,
    show_y_guides=True,
    x_labels=x_labels,
    x_label_rotation=-30,
    xrange=(x_all.min() - 0.05, x_all.max() + 0.05),
    range=(np.floor(y_all.min()) - 1, np.ceil(y_all.max()) + 1.7),
    x_value_formatter=lambda x: f"{10 ** abs(x):,.0f} K",
    value_formatter=lambda y: f"{y:.1f}",
    margin_bottom=120,
    margin_left=90,
    margin_right=60,
    margin_top=60,
    truncate_legend=-1,
    print_labels=True,
    print_values=False,
    css=[
        "file://style.css",
        "file://graph.css",
        (
            f"inline:"
            f".label{{font-size:38px !important; font-weight:bold !important;"
            f" font-family:DejaVu Sans, sans-serif !important;"
            f" fill:{INK} !important; paint-order:stroke fill;"
            f" stroke:{PAGE_BG} !important; stroke-width:5px !important;}}"
        ),
        # Soften grid: solid thin lines, low opacity; remove the box frames
        (
            "inline:"
            ".guide{stroke-dasharray:none !important;"
            " stroke-width:1.5px !important;"
            " stroke-opacity:0.18 !important;}"
            ".background,.chart-background,.plot .background"
            "{stroke:none !important;}"
        ),
    ],
    js=[],
)

# One series per spectral class, hottest first; dots shrink toward the cool end
for i, (stype, group) in enumerate(spectral_groups):
    pts = list(zip(-np.log10(group[TEMPERATURE]), group[LUMINOSITY], strict=True))
    chart.add(stype, pts, stroke=False, dots_size=max(7, 10 - i))

# The Sun: a larger marker in the theme-adaptive ink
chart.add(
    "Sun ☉",
    [
        {"value": (-np.log10(t), lum), "color": INK, "label": f"{SUN_NAME} ({t:,.0f} K)"}
        for t, lum in zip(sun[TEMPERATURE], sun[LUMINOSITY], strict=True)
    ],
    stroke=False,
    dots_size=16,
)

# Region labels, one near-invisible point each, placed in low-density zones
region_labels = {
    "supergiants": (8000, 5.8),
    "main sequence": (13000, 0.9),
    "red giants": (3300, 2.6),
    "white dwarfs": (15000, -2.8),
}
for region_name in df[REGION].unique():
    if region_name not in region_labels:
        continue
    rt, ry = region_labels[region_name]
    chart.add(None, [{"value": (-np.log10(rt), ry), "label": region_name.title()}], stroke=False, dots_size=2)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
