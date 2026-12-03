"""anyplot.ai
donut-nested: Nested Donut Chart
Library: altair 6.2.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import colorsys
import math
import os

import altair as alt
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Direct-on-fill label ink - contrasted against each segment's own color, not
# the page theme, since a light pastel child segment renders identically in
# both themes and a theme-only gray fails against it (near-white on near-white)
TEXT_DARK = "#1A1A17"
TEXT_LIGHT = "#F0EFE8"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Ring geometry (view units, before scale_factor)
INNER_R0, INNER_R1 = 60, 146
OUTER_R0, OUTER_R1 = 159, 232
OUTER_LABEL_R = (OUTER_R0 + OUTER_R1) / 2
OUTER_LABEL_FONTSIZE = 10
AVG_CHAR_PX = 5.6  # empirical average glyph width at this font size
RADIAL_MARGIN = 2  # px of slack before the outer rim
MIN_LABEL_SHARE = 0.055  # segments below this share of the total go to the legend
LIGHTEN_STEP = 0.12  # lightness added per child within a parent's color family
MAX_LIGHTNESS = 0.82  # capped short of white so children stay visible on the page


def label_fits(text, theta_start_deg, theta_end_deg):
    """Both text ends must stay inside the wedge's outer radius and angular span."""
    mid = math.radians((theta_start_deg + theta_end_deg) / 2)
    x0, y0 = OUTER_LABEL_R * math.sin(mid), -OUTER_LABEL_R * math.cos(mid)
    half_width = len(text) * AVG_CHAR_PX / 2
    for x in (x0 - half_width, x0 + half_width):
        if math.hypot(x, y0) > OUTER_R1 - RADIAL_MARGIN:
            return False
        angle = math.degrees(math.atan2(x, -y0)) % 360
        if not (theta_start_deg - 0.5 <= angle <= theta_end_deg + 0.5):
            return False
    return True


def ink_for(hex_color):
    """Dark or light label ink by the fill's own perceived luminance."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return TEXT_DARK if 0.299 * r + 0.587 * g + 0.114 * b >= 0.6 else TEXT_LIGHT


# Columns: set these to your table's column names
REGION = "Region"  # role: level_1
PRODUCT = "Product line"  # role: level_2
REVENUE = "Revenue (million USD)"  # role: value

# Data: market share by region (inner ring) and product lines within each region (outer ring)
df = pd.DataFrame(
    {
        REGION: ["Americas"] * 3 + ["EMEA"] * 4 + ["Asia"] * 4,
        PRODUCT: [
            "Cloud Services",
            "Software Licenses",
            "Consulting",
            "Cloud Services",
            "Software Licenses",
            "Hardware",
            "Support Services",
            "Cloud Services",
            "Hardware",
            "Software Licenses",
            "Training",
        ],
        REVENUE: [420, 280, 150, 320, 240, 180, 160, 380, 200, 220, 140],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
REGION_F, PRODUCT_F, REVENUE_F = (c.translate(ESCAPE) for c in (REGION, PRODUCT, REVENUE))

# Parent totals for the inner ring
inner_df = df.groupby(REGION, as_index=False, sort=False)[REVENUE].sum()
parents = inner_df[REGION].tolist()
inner_df["color"] = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(parents))]
parent_colors = dict(zip(parents, inner_df["color"], strict=True))
inner_df["label_color"] = inner_df["color"].map(ink_for)
inner_df["sort_order"] = range(len(inner_df))
inner_df["formatted_value"] = inner_df[REVENUE].map(lambda v: f"${v}M")

# Outer ring colors - same hue/saturation as the parent, stepped lightness per
# child so each color family reads as one region at a glance
child_rank = df.groupby(REGION, sort=False).cumcount()
outer_colors = []
for parent, rank in zip(df[REGION], child_rank, strict=True):
    parent_color = parent_colors.get(parent, "#6B6A63")  # rows without a region
    r, g, b = (int(parent_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    cr, cg, cb = colorsys.hls_to_rgb(hue, min(MAX_LIGHTNESS, lightness + rank * LIGHTEN_STEP), saturation)
    outer_colors.append(f"#{round(cr * 255):02x}{round(cg * 255):02x}{round(cb * 255):02x}")
df["color"] = outer_colors
df["label_color"] = df["color"].map(ink_for)
df["formatted_value"] = df[REVENUE].map(lambda v: f"${v}M")

# Explicit stack order, shared by every layer below - without it, Vega-Lite is
# free to pick a different implicit sort per layer, which rotates the arc and
# label layers out of sync and puts a name on the wrong wedge
df["sort_order"] = range(len(df))

# Inline labels only on segments both large enough and geometrically wide enough
# to hold the text inside their own wedge; the rest are named in the legend
total = df[REVENUE].sum()
cumulative = df[REVENUE].cumsum() - df[REVENUE]
df["theta_start"] = cumulative / total * 360
df["theta_end"] = (cumulative + df[REVENUE]) / total * 360
df["label"] = [
    name if value / total >= MIN_LABEL_SHARE and label_fits(name, start, end) else ""
    for name, value, start, end in zip(df[PRODUCT], df[REVENUE], df["theta_start"], df["theta_end"], strict=True)
]

# Inner ring (parent categories)
inner_ring = (
    alt.Chart(inner_df)
    .mark_arc(innerRadius=INNER_R0, outerRadius=INNER_R1, cornerRadius=3, padAngle=0.01, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        theta=alt.Theta(REVENUE_F, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        color=alt.Color("color", type="nominal", scale=None, legend=None),
        tooltip=[
            alt.Tooltip(REGION_F, type="nominal", title=REGION),
            alt.Tooltip("formatted_value", type="nominal", title=f"Total {REVENUE}"),
        ],
    )
)

# Outer ring (child categories)
outer_ring = (
    alt.Chart(df)
    .mark_arc(innerRadius=OUTER_R0, outerRadius=OUTER_R1, cornerRadius=3, padAngle=0.01, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        theta=alt.Theta(REVENUE_F, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        color=alt.Color("color", type="nominal", scale=None, legend=None),
        tooltip=[
            alt.Tooltip(REGION_F, type="nominal", title=REGION),
            alt.Tooltip(PRODUCT_F, type="nominal", title=PRODUCT),
            alt.Tooltip("formatted_value", type="nominal", title=REVENUE),
        ],
    )
)

# Labels for the inner ring (region names)
inner_labels = (
    alt.Chart(inner_df)
    .mark_text(radius=(INNER_R0 + INNER_R1) / 2, fontSize=13, fontWeight="bold")
    .encode(
        theta=alt.Theta(REVENUE_F, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        text=alt.Text(REGION_F, type="nominal"),
        color=alt.Color("label_color", type="nominal", scale=None, legend=None),
    )
)

# Labels for the outer ring (only segments that pass label_fits)
outer_labels = (
    alt.Chart(df)
    .mark_text(radius=OUTER_LABEL_R, fontSize=OUTER_LABEL_FONTSIZE)
    .encode(
        theta=alt.Theta(REVENUE_F, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        text=alt.Text("label", type="nominal"),
        color=alt.Color("label_color", type="nominal", scale=None, legend=None),
    )
)

# Legend fallback for segments too small or narrow to carry an inline label: an
# invisible mark carries a real Color scale, so Vega-Lite draws the standard legend
layers = [inner_ring, outer_ring, inner_labels, outer_labels]
unlabeled_df = df[df["label"] == ""].copy()
if not unlabeled_df.empty:
    unlabeled_df["legend_key"] = unlabeled_df[REGION] + ": " + unlabeled_df[PRODUCT]
    legend_layer = (
        alt.Chart(unlabeled_df)
        .mark_point(opacity=0, filled=True)
        .encode(
            color=alt.Color(
                "legend_key",
                type="nominal",
                scale=alt.Scale(domain=unlabeled_df["legend_key"].tolist(), range=unlabeled_df["color"].tolist()),
                legend=alt.Legend(
                    title=None,
                    orient="bottom",
                    direction="horizontal",
                    symbolType="square",
                    symbolOpacity=1,
                    labelFontSize=10,
                ),
            )
        )
    )
    layers.append(legend_layer)

chart = (
    alt.layer(*layers)
    .resolve_scale(color="independent")
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "donut-nested · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=16, color=INK
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
