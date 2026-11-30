"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
UNIT = 5  # one icon stands for this many units
ICON_WIDTH = 0.8  # width of a whole icon, as a share of its grid cell

# Columns: set these to your table's column names
CATEGORY = "Fruit"  # role: category
VALUE = "Production (thousand tonnes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("production.csv")
df = pd.DataFrame({CATEGORY: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], VALUE: [35, 22, 18, 12, 8]})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
cat_field = CATEGORY.translate(ESCAPE)
order = df[CATEGORY].tolist()
LEGEND_ROW = " "  # blank row above the data rows that holds the unit legend

# One row per icon; the last icon of a row is cut to the remaining fraction of the unit
icons = df.loc[df.index.repeat(np.ceil(df[VALUE] / UNIT).astype(int))].copy()
icons["slot"] = icons.groupby(CATEGORY, sort=False).cumcount()
icons["fill"] = (icons[VALUE] / UNIT - icons["slot"]).clip(upper=1)
icons["x0"] = icons["slot"]
icons["x1"] = icons["slot"] + ICON_WIDTH * icons["fill"]

ends = icons.groupby(CATEGORY, sort=False).agg(x=("x1", "max"), value=(VALUE, "first")).reset_index()
ends["label"] = ends["value"].astype(int).astype(str) + "k"
ends["x"] = ends["x"] + 0.3

legend_icon = pd.DataFrame({CATEGORY: [LEGEND_ROW], "x0": [0.0], "x1": [ICON_WIDTH]})
legend_text = pd.DataFrame({CATEGORY: [LEGEND_ROW], "x": [1.0], "label": [f"= {UNIT}k tonnes"]})

x_domain = [-0.2, icons["slot"].max() + 2.4]
x_enc = alt.X("x0:Q", title=None, scale=alt.Scale(domain=x_domain, nice=False), axis=None)
y_enc = alt.Y(
    f"{cat_field}:N",
    title=None,
    sort=[LEGEND_ROW, *order],
    scale=alt.Scale(paddingInner=0.3, paddingOuter=0.1),
    axis=alt.Axis(labelFontSize=14, labelColor=INK, labelPadding=12, ticks=False, domain=False, grid=False),
)

icon_layer = (
    alt.Chart(icons)
    .mark_rect(color=BRAND, height=alt.RelativeBandSize(0.8), cornerRadius=3)
    .encode(
        x=x_enc,
        x2="x1:Q",
        y=y_enc,
        tooltip=[
            alt.Tooltip(f"{cat_field}:N", title=CATEGORY),
            alt.Tooltip(f"{VALUE.translate(ESCAPE)}:Q", title=VALUE),
        ],
    )
)
legend_layer = (
    alt.Chart(legend_icon)
    .mark_rect(color=BRAND, height=alt.RelativeBandSize(0.8), cornerRadius=3)
    .encode(x=x_enc, x2="x1:Q", y=y_enc)
)
legend_label = (
    alt.Chart(legend_text)
    .mark_text(align="left", baseline="middle", fontSize=14, color=INK_SOFT)
    .encode(x=alt.X("x:Q"), y=alt.Y(f"{cat_field}:N", sort=[LEGEND_ROW, *order]), text="label:N")
)
value_labels = (
    alt.Chart(ends)
    .mark_text(align="left", baseline="middle", fontSize=15, fontWeight="bold", color=INK)
    .encode(x=alt.X("x:Q"), y=alt.Y(f"{cat_field}:N", sort=[LEGEND_ROW, *order]), text="label:N")
)

chart = (
    alt.layer(icon_layer, legend_layer, legend_label, value_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="pictogram-basic · python · altair · anyplot.ai",
            subtitle=f"Annual harvest of a regional fruit cooperative, one block per {UNIT}k tonnes",
            fontSize=16,
            subtitleFontSize=13,
            subtitleColor=INK_MUTED,
            color=INK,
            anchor="start",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
