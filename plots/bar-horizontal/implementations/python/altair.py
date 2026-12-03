"""anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is always the first (here the only) categorical series
BRAND = "#009E73"

# Columns: set these to your table's column names
LANGUAGE = "Programming language"  # role: category
POPULARITY = "Popularity (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        LANGUAGE: ["Python", "JavaScript", "Java", "C++", "C#", "TypeScript", "Go", "Rust", "Swift", "Kotlin"],
        POPULARITY: [28.5, 18.2, 15.8, 10.3, 8.7, 6.2, 4.8, 3.5, 2.4, 1.6],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
LANG_FIELD = LANGUAGE.translate(ESCAPE)
POP_FIELD = POPULARITY.translate(ESCAPE)

plot_df = df.assign(label=df[POPULARITY].map(lambda v: f"{v:.1f}%"), is_top=df[POPULARITY] == df[POPULARITY].max())

# Headroom on the value axis so end-of-bar labels never clip; the bar baseline stays at zero
x_max = df[POPULARITY].max() * 1.15

# Hovering a bar keeps it solid and dims the others; with no hover every bar is solid,
# so the fill is the same Imprint green on both themes
hover = alt.selection_point(on="pointerover", fields=[LANG_FIELD], empty=True)

bars = (
    alt.Chart(plot_df)
    .mark_bar(cornerRadiusEnd=3, color=BRAND)
    .encode(
        x=alt.X(
            POP_FIELD,
            type="quantitative",
            title=POPULARITY,
            scale=alt.Scale(domain=[0, x_max]),
            axis=alt.Axis(labelFontSize=11, titleFontSize=13),
        ),
        y=alt.Y(
            LANG_FIELD,
            type="nominal",
            title=LANGUAGE,
            sort="-x",
            axis=alt.Axis(labelFontSize=11, titleFontSize=13, ticks=False),
        ),
        opacity=alt.when(hover).then(alt.value(1.0)).otherwise(alt.value(0.45)),
        tooltip=[
            alt.Tooltip(LANG_FIELD, type="nominal", title=LANGUAGE),
            alt.Tooltip(POP_FIELD, type="quantitative", title=POPULARITY, format=".1f"),
        ],
    )
    .add_params(hover)
)

labels = (
    alt.Chart(plot_df)
    .mark_text(align="left", dx=6, fontWeight="bold")
    .encode(
        x=alt.X(POP_FIELD, type="quantitative"),
        y=alt.Y(LANG_FIELD, type="nominal", sort="-x"),
        text=alt.Text("label", type="nominal"),
        size=alt.when("datum.is_top").then(alt.value(13)).otherwise(alt.value(11)),
        color=alt.when("datum.is_top").then(alt.value(INK)).otherwise(alt.value(INK_SOFT)),
    )
)

chart = (
    alt.layer(bars, labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("bar-horizontal · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
