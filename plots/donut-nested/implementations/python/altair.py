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
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Direct-on-fill label ink - contrasted against each segment's own color, not
# the page theme, since segment fills are identical in both themes
TEXT_DARK = "#1A1A17"
TEXT_LIGHT = "#F0EFE8"

# Imprint palette (canonical order)
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
LEVEL_1 = "Region"  # role: level_1
LEVEL_2 = "Product line"  # role: level_2
VALUE = "Revenue (USD M)"  # role: value

# Data - market share by region (inner ring) and product lines within each region (outer ring)
df = pd.DataFrame(
    {
        LEVEL_1: ["Americas"] * 3 + ["EMEA"] * 4 + ["Asia"] * 4,
        LEVEL_2: [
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
        VALUE: [420, 280, 150, 320, 240, 180, 160, 380, 200, 220, 140],
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
KEY_L1, KEY_L2, KEY_VALUE = LEVEL_1.translate(ESCAPE), LEVEL_2.translate(ESCAPE), VALUE.translate(ESCAPE)


def hex_to_rgb(hex_color):
    return [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]


def ink_for(hex_color):
    r, g, b = hex_to_rgb(hex_color)
    return TEXT_DARK if 0.299 * r + 0.587 * g + 0.114 * b >= 0.52 else TEXT_LIGHT


# Inner ring: one segment per parent, in the order the parents first appear
inner_df = df.groupby(LEVEL_1, as_index=False, sort=False)[VALUE].sum()
inner_df["color"] = [IMPRINT[i % len(IMPRINT)] for i in range(len(inner_df))]
parent_color = dict(zip(inner_df[LEVEL_1], inner_df["color"], strict=False))

# Outer ring: each child keeps its parent's hue and saturation and takes its own
# lightness step centred on the parent, so neighbours stay distinct
child_colors = []
for parent, group in df.groupby(LEVEL_1, sort=False):
    hue, lightness, saturation = colorsys.rgb_to_hls(*hex_to_rgb(parent_color[parent]))
    low = min(max(lightness - 0.15, 0.34), 0.5)
    for j in range(len(group)):
        cr, cg, cb = colorsys.hls_to_rgb(hue, low + 0.1 * j, saturation)
        child_colors.append(f"#{round(cr * 255):02x}{round(cg * 255):02x}{round(cb * 255):02x}")
df["color"] = child_colors

inner_df["label_color"] = inner_df["color"].map(ink_for)
df["label_color"] = df["color"].map(ink_for)
for frame in (inner_df, df):
    frame["formatted_value"] = frame[VALUE].map(lambda v: f"${v}M")
    frame["sort_order"] = range(len(frame))

# Ring geometry (view units, before scale_factor)
INNER_R0, INNER_R1 = 50, 130
OUTER_R0, OUTER_R1 = 140, 218
OUTER_LABEL_R = (OUTER_R0 + OUTER_R1) / 2
OUTER_LABEL_FONTSIZE = 11
AVG_CHAR_PX = 6.1  # average glyph width at this font size
RADIAL_MARGIN = 3  # slack before the outer rim

# Outer labels are horizontal, so a wedge gets a label only when both text ends stay
# inside its radial and angular bounds; a two-word name may break onto two lines.
df["theta_start"] = (df[VALUE].cumsum() - df[VALUE]) / df[VALUE].sum() * 360
df["theta_end"] = df[VALUE].cumsum() / df[VALUE].sum() * 360


def label_fits(text, theta_start, theta_end):
    mid = math.radians((theta_start + theta_end) / 2)
    x0, y0 = OUTER_LABEL_R * math.sin(mid), -OUTER_LABEL_R * math.cos(mid)
    half_width = max(len(line) for line in text.split("\n")) * AVG_CHAR_PX / 2
    for x in (x0 - half_width, x0 + half_width):
        if math.hypot(x, y0) > OUTER_R1 - RADIAL_MARGIN:
            return False
        if not (theta_start - 0.5 <= math.degrees(math.atan2(x, -y0)) % 360 <= theta_end + 0.5):
            return False
    return True


def wrapped(text):
    return text.replace(" ", "\n", 1)


df["label"] = [
    next((t for t in (name, wrapped(name)) if label_fits(t, start, end)), "")
    for name, start, end in zip(df[LEVEL_2], df["theta_start"], df["theta_end"], strict=False)
]

# Inner ring (parent categories); the explicit order channel keeps every layer's stack in sync
inner_ring = (
    alt.Chart(inner_df)
    .mark_arc(innerRadius=INNER_R0, outerRadius=INNER_R1, cornerRadius=3, padAngle=0.01, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        theta=alt.Theta(KEY_VALUE, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        color=alt.Color("color", type="nominal", scale=None, legend=None),
        tooltip=[alt.Tooltip(KEY_L1, type="nominal", title=LEVEL_1), alt.Tooltip("formatted_value", title=VALUE)],
    )
)

# Outer ring (child categories)
outer_ring = (
    alt.Chart(df)
    .mark_arc(innerRadius=OUTER_R0, outerRadius=OUTER_R1, cornerRadius=3, padAngle=0.01, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        theta=alt.Theta(KEY_VALUE, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        color=alt.Color("color", type="nominal", scale=None, legend=None),
        tooltip=[
            alt.Tooltip(KEY_L1, type="nominal", title=LEVEL_1),
            alt.Tooltip(KEY_L2, type="nominal", title=LEVEL_2),
            alt.Tooltip("formatted_value", title=VALUE),
        ],
    )
)

inner_labels = (
    alt.Chart(inner_df)
    .mark_text(radius=(INNER_R0 + INNER_R1) / 2, fontSize=14, fontWeight="bold")
    .encode(
        theta=alt.Theta(KEY_VALUE, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        text=alt.Text(KEY_L1, type="nominal"),
        color=alt.Color("label_color", type="nominal", scale=None, legend=None),
    )
)

outer_labels = (
    alt.Chart(df)
    .mark_text(radius=OUTER_LABEL_R, fontSize=OUTER_LABEL_FONTSIZE, lineBreak="\n", lineHeight=12)
    .encode(
        theta=alt.Theta(KEY_VALUE, type="quantitative", stack=True),
        order=alt.Order("sort_order", type="quantitative"),
        text=alt.Text("label", type="nominal"),
        color=alt.Color("label_color", type="nominal", scale=None, legend=None),
    )
)

# Legend for the segments too small to carry a label: a layer with an invisible but
# filled mark carries the color scale, so the legend swatches take the segment fills
layers = [inner_ring, outer_ring, inner_labels, outer_labels]
unlabeled_df = df[df["label"] == ""].copy()
if not unlabeled_df.empty:
    unlabeled_df["legend_key"] = unlabeled_df[LEVEL_1] + ": " + unlabeled_df[LEVEL_2]
    legend_layer = (
        alt.Chart(unlabeled_df)
        .mark_point(filled=True, size=1, opacity=0)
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
                    symbolSize=140,
                    symbolOpacity=1,
                    symbolStrokeWidth=0,
                    labelFontSize=12,
                    padding=8,
                    columnPadding=14,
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
            "donut-nested · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=12, color=INK
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre it on the target canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
