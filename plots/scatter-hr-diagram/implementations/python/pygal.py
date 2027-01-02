"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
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
# Spectral classes from hot to cool with their lower temperature bound (K). Colors follow the
# conventional hot-blue to cool-red order (semantic exception of the Imprint palette); the Sun uses INK.
SPECTRAL_CLASSES = ["O/B Stars", "A Stars", "F/G Stars", "K Stars", "M Stars"]
SPECTRAL_LOWER_BOUNDS = [10000, 7500, 5200, 3700]
SPECTRAL_COLORS = {
    "O/B Stars": IMPRINT_PALETTE[2],
    "A Stars": IMPRINT_PALETTE[5],
    "F/G Stars": IMPRINT_PALETTE[7],
    "K Stars": IMPRINT_PALETTE[3],
    "M Stars": IMPRINT_PALETTE[4],
}
SUN_CLASS = "Sun ☉"
# Region label anchor (a quantile of the region's luminosity: 1.0 = max, 0.5 = median, 0.0 = min)
# and gap as a share of the luminosity span
REGION_LABEL = {
    "Supergiants": (1.0, 0.11),
    "Red Giants": (1.0, 0.06),
    "Main Sequence": (0.5, -0.21),
    "White Dwarfs": (0.0, -0.06),
}
SUN_LABEL_SHIFT = 0.0  # log10 units the Sun's label is moved along the temperature axis
TICK_TEMPERATURES = [40000, 25000, 10000, 7500, 5000, 3500, 2500]

# Columns: set these to your table's column names
TEMPERATURE = "Surface temperature (K)"  # role: temperature
LUMINOSITY = "log₁₀ Luminosity (L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
rng = np.random.default_rng(42)

# Main sequence: diagonal band from hot and bright to cool and dim
main_temp = 3000 * (35000 / 3000) ** rng.beta(1, 2.2, 200)  # log-spaced, weighted toward the common cool stars
main_lum = np.interp(main_temp, [3000, 5000, 8000, 15000, 35000], [-2, -0.5, 1.5, 3.5, 5.5])
main_lum += rng.normal(0, 0.3, 200)
# Red giants: cool but luminous
giant_temp = rng.uniform(3200, 5500, 40)
giant_lum = rng.uniform(1.5, 3.2, 40)
# Supergiants: very luminous at any temperature
super_temp = rng.uniform(3500, 25000, 15)
super_lum = rng.uniform(4.0, 5.8, 15)
# White dwarfs: hot but very dim
wd_temp = rng.uniform(5000, 30000, 30)
wd_lum = rng.uniform(-4, -1.5, 30)

df = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([main_temp, giant_temp, super_temp, wd_temp, [5778.0]]),
        LUMINOSITY: np.concatenate([main_lum, giant_lum, super_lum, wd_lum, [0.0]]),
        REGION: ["Main Sequence"] * 200 + ["Red Giants"] * 40 + ["Supergiants"] * 15 + ["White Dwarfs"] * 30 + ["Sun"],
        STAR_NAME: [""] * 285 + ["The Sun"],
    }
)
class_index = np.searchsorted(sorted(SPECTRAL_LOWER_BOUNDS), df[TEMPERATURE].to_numpy(), side="right")
df[SPECTRAL_TYPE] = np.array(SPECTRAL_CLASSES[::-1])[class_index]
df.loc[df[STAR_NAME] != "", SPECTRAL_TYPE] = SUN_CLASS

# Plot
hot_x = -np.log10(df[TEMPERATURE])  # negated so hot stars sit on the left
is_sun = df[STAR_NAME].fillna("") != ""
stars = df[~is_sun]
lum_span = df[LUMINOSITY].max() - df[LUMINOSITY].min()

# One series per spectral type, hottest first; the named star (the Sun) is drawn last in INK
star_types = stars.groupby(SPECTRAL_TYPE)[TEMPERATURE].mean().sort_values(ascending=False).index.tolist()
sun_types = df.loc[is_sun, SPECTRAL_TYPE].drop_duplicates().tolist()
series_names = star_types + [name for name in sun_types if name not in star_types]
series_colors = [
    INK if name in sun_types else SPECTRAL_COLORS.get(name, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)])
    for i, name in enumerate(series_names)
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
    colors=tuple(series_colors),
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

# Kelvin tick labels at the negated-log positions that fall inside the data
t_lo, t_hi = df[TEMPERATURE].min(), df[TEMPERATURE].max()
x_labels = [{"value": -np.log10(t), "label": f"{t:,} K"} for t in TICK_TEMPERATURES if t_lo / 1.2 <= t <= t_hi * 1.3]

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="scatter-hr-diagram · python · pygal · anyplot.ai",
    x_title=f"Hot  ←  {TEMPERATURE}  →  Cool",
    y_title=LUMINOSITY,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(series_names),
    legend_box_size=22,
    stroke=False,
    dots_size=8,
    show_x_guides=True,
    show_y_guides=True,
    x_labels=x_labels,
    x_label_rotation=-30,
    xrange=(-np.log10(t_hi * 1.3), -np.log10(t_lo / 1.2)),
    range=(df[LUMINOSITY].min() - lum_span * 0.1, df[LUMINOSITY].max() + lum_span * 0.18),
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
        # Region and Sun labels: bold, ink colored, with a page-colored halo
        (
            f"inline:"
            f".label{{font-size:38px !important; font-weight:bold !important;"
            f" font-family:DejaVu Sans, sans-serif !important;"
            f" fill:{INK} !important; paint-order:stroke fill;"
            f" stroke:{PAGE_BG} !important; stroke-width:5px !important;}}"
        ),
        # Soften the grid: solid thin lines, low opacity; remove the frame
        (
            "inline:"
            ".guide{stroke-dasharray:none !important;"
            " stroke-width:1.5px !important;"
            " stroke-opacity:0.18 !important;}"
            ".background,.chart-background"
            "{stroke:none !important;}"
        ),
    ],
    js=[],
)

for name in series_names:
    members = df[df[SPECTRAL_TYPE] == name]
    dots = 16 if name in sun_types else 8
    chart.add(name, list(zip(hot_x[members.index], members[LUMINOSITY], strict=True)), stroke=False, dots_size=dots)

# Region labels sit in the empty space next to their population, carried by an invisible dot
for region in stars[REGION].drop_duplicates():
    anchor, gap = REGION_LABEL.get(region, (1.0, 0.06))
    members = stars[stars[REGION] == region]
    label_y = members[LUMINOSITY].quantile(anchor) + gap * lum_span
    chart.add(
        None,
        [{"value": (hot_x[members.index].median(), label_y), "label": region}],
        stroke=False,
        dots_size=0,
        show_dots=True,
    )

# The Sun's name, beside its marker on the hot side
for _, sun in df[is_sun].iterrows():
    chart.add(
        None,
        [
            {
                "value": (hot_x[sun.name] + SUN_LABEL_SHIFT, sun[LUMINOSITY] + 0.04 * lum_span),
                "label": f"← {sun[STAR_NAME]}",
            }
        ],
        stroke=False,
        dots_size=0,
        show_dots=True,
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
