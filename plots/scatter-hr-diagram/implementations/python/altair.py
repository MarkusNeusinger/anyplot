"""anyplot.ai
scatter-hr-diagram: Hertzsprung-Russell Diagram
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"
PALE_WHITE = "#B8B6A8"  # pale tone standing for the white of A stars
DEEP_AMBER = "#E8B010"  # darker amber for G stars, the lighter ANYPLOT_AMBER is F

# Constants
# Semantic exception of the style guide: spectral classes follow the astrophysical hot-blue to
# cool-red sequence: Imprint blues and red at the ends, a pale tone for white A stars, amber shades for F and G.
SPECTRAL_DOMAIN = ["O", "B", "A", "F", "G", "K", "M"]
SPECTRAL_RANGE = [IMPRINT_PALETTE[2], IMPRINT_PALETTE[5], PALE_WHITE, ANYPLOT_AMBER]
SPECTRAL_RANGE += [DEEP_AMBER, IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]]
# Redundant shape encoding keeps the classes apart without color
SPECTRAL_SHAPES = ["circle", "diamond", "square", "triangle-up", "triangle-down", "cross", "triangle-left"]
# Lower bound (K) of each spectral class, hottest first; M takes the rest
CLASS_BOUNDS = [30000, 10000, 7500, 6000, 5200, 3700]
TEMPERATURE_TICKS = [2000, 3000, 5000, 7000, 10000, 20000, 40000]
SUN_TEMPERATURE = 5778
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

TEMPERATURE = "Temperature (K)"  # role: temperature
LUMINOSITY = "Luminosity (L/L☉)"  # role: luminosity
SPECTRAL_TYPE = "Spectral type"  # role: spectral_type
STAR_NAME = "Star"  # role: star_name
REGION = "Region"  # role: region

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Main sequence stars (diagonal band from hot/bright to cool/dim) through the anchors
# 1e5 L at 35,000 K, 40 at 10,000 K, 1 at 5,772 K and 0.003 at 3,000 K
n_main = 250
main_temp = 10 ** np.random.uniform(np.log10(3000), np.log10(35000), n_main)
anchor_log_temp = np.log10([3000, 5772, 10000, 35000])
anchor_log_lum = np.log10([0.003, 1, 40, 1e5])
main_log_lum = np.interp(np.log10(main_temp), anchor_log_temp, anchor_log_lum) + np.random.normal(0, 0.2, n_main)
main_lum = 10**main_log_lum

# Red giants (cool but bright)
n_giants = 50
giant_temp = 10 ** np.random.uniform(np.log10(3200), np.log10(5500), n_giants)
giant_lum = 10 ** np.random.uniform(1.2, 3.0, n_giants)

# Supergiants (very bright, wide temperature range)
n_super = 20
super_temp = 10 ** np.random.uniform(np.log10(3500), np.log10(30000), n_super)
super_lum = 10 ** np.random.uniform(3.5, 5.5, n_super)

# White dwarfs (hot but very dim)
n_wd = 40
# a narrow sloping band through 0.02 L at 20,000 K and 0.0015 L at 10,000 K
wd_temp = 10 ** np.random.uniform(np.log10(7000), np.log10(30000), n_wd)
wd_slope = (np.log10(0.02) - np.log10(0.0015)) / (np.log10(20000) - np.log10(10000))
wd_log_lum = np.log10(0.0015) + (np.log10(wd_temp) - 4) * wd_slope + np.random.normal(0, 0.15, n_wd)
wd_lum = 10**wd_log_lum

temperatures = np.concatenate([main_temp, giant_temp, super_temp, wd_temp])
luminosities = np.concatenate([main_lum, giant_lum, super_lum, wd_lum])
regions = ["Main Sequence"] * n_main + ["Red Giants"] * n_giants + ["Supergiants"] * n_super + ["White Dwarfs"] * n_wd

spectral_types = np.select(
    [temperatures >= bound for bound in CLASS_BOUNDS], SPECTRAL_DOMAIN[: len(CLASS_BOUNDS)], default="M"
)

df = pd.DataFrame(
    {
        TEMPERATURE: temperatures,
        LUMINOSITY: luminosities,
        SPECTRAL_TYPE: spectral_types,
        STAR_NAME: [f"Star {i + 1:03d}" for i in range(len(temperatures))],
        REGION: regions,
    }
)
# The Sun, the reference point
sun_row = pd.DataFrame(
    {
        TEMPERATURE: [SUN_TEMPERATURE],
        LUMINOSITY: [1.0],
        SPECTRAL_TYPE: ["G"],
        STAR_NAME: ["Sun"],
        REGION: ["Main Sequence"],
    }
)
df = pd.concat([df, sun_row], ignore_index=True)

# Plot
stars_df = df.iloc[:-1]  # the Sun is the last row
sun = df.iloc[[-1]].assign(label="Sun ☉")

# Region labels sit at their own population: beside the biggest, below the dimmest, above the rest
centre = stars_df.groupby(REGION).agg(
    n=(TEMPERATURE, "size"),
    temp=(TEMPERATURE, lambda s: np.exp(np.log(s).mean())),
    lum=(LUMINOSITY, lambda s: np.exp(np.log(s).mean())),
    lum_max=(LUMINOSITY, "max"),
    lum_min=(LUMINOSITY, "min"),
)
largest, dimmest = centre["n"].idxmax(), centre["lum"].idxmin()
region_labels = pd.DataFrame(
    {
        "x": centre["temp"] * np.where(centre.index == largest, 1.3, 1.0),
        "y": np.select(
            [centre.index == largest, centre.index == dimmest],
            [centre["lum"] * 250, centre["lum_min"] / 4.0],
            default=centre["lum_max"] * 2.2,
        ),
        "text": centre.index,
    }
)

# Axis limits come from the data, a little outside its extremes
temp_lo, temp_hi = df[TEMPERATURE].min(), df[TEMPERATURE].max()
lum_lo, lum_hi = df[LUMINOSITY].min(), df[LUMINOSITY].max()
x_scale = alt.Scale(type="log", domain=[temp_hi * 1.25, temp_lo / 1.2])  # reversed: hot on the left
y_scale = alt.Scale(type="log", domain=[lum_lo / 8, lum_hi * 8])

# Interactive selection: click the legend to highlight a spectral class
selection = alt.selection_point(fields=[SPECTRAL_TYPE.translate(ESCAPE)], bind="legend")

legend = alt.Legend(title=SPECTRAL_TYPE, symbolSize=150, orient="right")
x_enc = alt.X(
    TEMPERATURE.translate(ESCAPE),
    type="quantitative",
    scale=x_scale,
    axis=alt.Axis(title="Surface temperature (K)", values=TEMPERATURE_TICKS, format="~s"),
)
y_enc = alt.Y(
    LUMINOSITY.translate(ESCAPE), type="quantitative", scale=y_scale, axis=alt.Axis(title=LUMINOSITY, format=".0e")
)

stars = (
    alt.Chart(stars_df)
    .mark_point(strokeWidth=0, filled=True)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            SPECTRAL_TYPE.translate(ESCAPE),
            type="nominal",
            title=SPECTRAL_TYPE,
            scale=alt.Scale(domain=SPECTRAL_DOMAIN, range=SPECTRAL_RANGE),
            sort=SPECTRAL_DOMAIN,
            legend=legend,
        ),
        shape=alt.Shape(
            SPECTRAL_TYPE.translate(ESCAPE),
            type="nominal",
            title=SPECTRAL_TYPE,
            scale=alt.Scale(domain=SPECTRAL_DOMAIN, range=SPECTRAL_SHAPES),
            sort=SPECTRAL_DOMAIN,
            legend=legend,
        ),
        size=alt.value(60),
        opacity=alt.condition(selection, alt.value(0.75), alt.value(0.08)),
        tooltip=[
            alt.Tooltip(STAR_NAME.translate(ESCAPE), title=STAR_NAME),
            alt.Tooltip(TEMPERATURE.translate(ESCAPE), title=TEMPERATURE, format=",.0f"),
            alt.Tooltip(LUMINOSITY.translate(ESCAPE), title=LUMINOSITY, format=".3~g"),
            alt.Tooltip(SPECTRAL_TYPE.translate(ESCAPE), title=SPECTRAL_TYPE),
            alt.Tooltip(REGION.translate(ESCAPE), title=REGION),
        ],
    )
    .add_params(selection)
)

sun_point = (
    alt.Chart(sun)
    .mark_point(shape="cross", size=400, color=INK, stroke=PAGE_BG, strokeWidth=1.5, opacity=1, filled=True)
    .encode(x=x_enc, y=y_enc, tooltip=alt.value("Sun (G2V, 5778 K, 1.0 L☉)"))
)
sun_label = (
    alt.Chart(sun)
    .mark_text(fontSize=11, fontWeight="bold", color=INK, dx=26, dy=-24)
    .encode(x=x_enc, y=y_enc, text="label:N")
)
labels = (
    alt.Chart(region_labels)
    .mark_text(fontSize=13, fontStyle="italic", color=INK_MUTED, fontWeight="bold")
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.Y("y:Q", scale=y_scale), text="text:N")
)

TITLE = "scatter-hr-diagram · python · altair · anyplot.ai"

chart = (
    alt.layer(stars, sun_point, sun_label, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(TITLE, fontSize=16, anchor="start"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        tickSize=0,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        padding=8,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas block: only a chart that missed the target lands here
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
