"""anyplot.ai
treemap-basic: Basic Treemap
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys

import pandas as pd


_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)
import altair as alt
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (categorical, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_W = 670  # layout box in view units, close to the aspect of the fitted view
LAYOUT_H = 390
GUTTER_OUTER = 3.2  # gap between category groups, in view units
GUTTER_INNER = 1.1  # gap between subcategory cells within a group
SHADE_MAX = 0.22  # shading tint of the smallest cells
LABEL_DARK, LABEL_LIGHT = "#1A1A17", "#FAF8F1"  # label inks, picked per fill so they hold in both themes
LABEL_AREA_SHARE = 0.018  # cells smaller than this share of the layout get no label


def _worst_ratio(row, side):
    row_sum = sum(row)
    row_max, row_min = max(row), min(row)
    return max((side**2 * row_max) / row_sum**2, row_sum**2 / (side**2 * row_min))


def squarify(sizes, x, y, w, h):
    """Squarified layout (Bruls, Huizing & van Wijk, 2000): `sizes` sum to w * h,
    rects come back in the same order, each close to a 1:1 aspect ratio."""
    sizes = list(sizes)
    rects = []
    while sizes:
        side = min(w, h)
        row = [sizes[0]]
        for size in sizes[1:]:
            if _worst_ratio([*row, size], side) <= _worst_ratio(row, side):
                row.append(size)
            else:
                break
        row_sum = sum(row)
        if w >= h:
            row_w = row_sum / h
            ry = y
            for size in row:
                rh = (size / row_sum) * h
                rects.append((x, ry, row_w, rh))
                ry += rh
            x, w = x + row_w, w - row_w
        else:
            row_h = row_sum / w
            rx = x
            for size in row:
                rw = (size / row_sum) * w
                rects.append((rx, y, rw, row_h))
                rx += rw
            y, h = y + row_h, h - row_h
        sizes = sizes[len(row) :]
    return rects


def _luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB color."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def label_ink(fill_hex, tint):
    """Dark or light label ink, whichever contrasts more with the fill after the shading tint."""
    shaded = "#" + "".join(f"{round(int(fill_hex[i : i + 2], 16) * (1 - tint) + 0x1A * tint):02x}" for i in (1, 3, 5))
    lum = _luminance(shaded)
    dark_contrast = (lum + 0.05) / (_luminance(LABEL_DARK) + 0.05)
    light_contrast = (_luminance(LABEL_LIGHT) + 0.05) / (lum + 0.05)
    return LABEL_DARK if dark_contrast >= light_contrast else LABEL_LIGHT


# Columns: set these to your table's column names
CATEGORY = "Sector"  # role: category
SUBCATEGORY = "Company"  # role: subcategory
VALUE = "Market cap (billion USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("holdings.csv")
df = pd.DataFrame(
    [
        ("Technology", "Apple", 2800),
        ("Technology", "Microsoft", 2400),
        ("Technology", "Google", 1800),
        ("Technology", "NVIDIA", 1200),
        ("Finance", "JPMorgan", 500),
        ("Finance", "BofA", 300),
        ("Finance", "Wells Fargo", 200),
        ("Healthcare", "UnitedHealth", 450),
        ("Healthcare", "J&J", 380),
        ("Healthcare", "Pfizer", 250),
        ("Energy", "Exxon", 420),
        ("Energy", "Chevron", 300),
        ("Consumer", "Amazon", 1500),
        ("Consumer", "Walmart", 400),
        ("Consumer", "Tesla", 600),
    ],
    columns=[CATEGORY, SUBCATEGORY, VALUE],
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
width, height = 800, 450

# Colors follow the sector totals: the largest sector takes Imprint position 1
category_totals = df.groupby(CATEGORY)[VALUE].sum().sort_values(ascending=False)
sorted_cats = list(category_totals.index)
color_map = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(sorted_cats)}

cat_sizes = (category_totals / category_totals.sum() * LAYOUT_W * LAYOUT_H).tolist()
cat_boxes_raw = squarify(cat_sizes, 0, 0, LAYOUT_W, LAYOUT_H)

category_boxes = []
all_rects = []
for cat, (cx, cy, cw, ch) in zip(sorted_cats, cat_boxes_raw, strict=True):
    category_boxes.append({"gx": cx, "gy": cy, "gx2": cx + cw, "gy2": cy + ch})

    # Inset the group so a visible gap separates it from its neighbors.
    ix, iy = cx + GUTTER_OUTER / 2, cy + GUTTER_OUTER / 2
    iw, ih = max(cw - GUTTER_OUTER, 1.0), max(ch - GUTTER_OUTER, 1.0)

    cat_df = df[df[CATEGORY] == cat].sort_values(VALUE, ascending=False)
    cat_total = cat_df[VALUE].sum()
    sub_sizes = (cat_df[VALUE] / cat_total * iw * ih).tolist()
    sub_boxes = squarify(sub_sizes, ix, iy, iw, ih)

    for (_, row), (sx, sy, sw, sh) in zip(cat_df.iterrows(), sub_boxes, strict=True):
        gx, gy = min(GUTTER_INNER / 2, sw / 3), min(GUTTER_INNER / 2, sh / 3)
        dx, dy = max(sw - 2 * gx, 0.5), max(sh - 2 * gy, 0.5)
        all_rects.append(
            {
                CATEGORY: cat,
                SUBCATEGORY: row[SUBCATEGORY],
                VALUE: row[VALUE],
                "display_value": f"${row[VALUE]}B",
                "share_of_category": row[VALUE] / cat_total,
                "label_color": label_ink(color_map[cat], SHADE_MAX * (1 - row[VALUE] / cat_total)),
                "x": sx + gx,
                "y": sy + gy,
                "x2": sx + gx + dx,
                "y2": sy + gy + dy,
                "x_center": sx + gx + dx / 2,
                "y_center": sy + gy + dy / 2,
                "area": dx * dy,
            }
        )

category_df = pd.DataFrame(category_boxes)
rects_df = pd.DataFrame(all_rects)
labels_df = rects_df[rects_df["area"] >= LAYOUT_W * LAYOUT_H * LABEL_AREA_SHARE]

x_scale = alt.Scale(domain=[0, LAYOUT_W])
y_scale = alt.Scale(domain=[0, LAYOUT_H])

# Group outline - a heavier border around each category shows the nesting
# depth (group -> item) independently of color.
group_outline = (
    alt.Chart(category_df)
    .mark_rect(filled=False, stroke=INK_SOFT, strokeWidth=2.2, strokeOpacity=0.55)
    .encode(
        x=alt.X("gx", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("gy", type="quantitative", scale=y_scale, axis=None),
        x2="gx2",
        y2="gy2",
    )
)

# Hover selection - a declarative param bound to encoding channels.
hover = alt.selection_point(on="pointerover", fields=[SUBCATEGORY.translate(ESCAPE)], empty=False)

cells = (
    alt.Chart(rects_df)
    .mark_rect()
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        x2="x2",
        y2="y2",
        color=alt.Color(
            CATEGORY.translate(ESCAPE),
            type="nominal",
            title=CATEGORY,
            scale=alt.Scale(domain=list(color_map.keys()), range=list(color_map.values())),
            legend=alt.Legend(
                titleFontSize=11,
                labelFontSize=9,
                labelLimit=200,
                padding=10,
                symbolSize=90,
                orient="right",
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                titleColor=INK,
                labelColor=INK_SOFT,
            ),
        ),
        stroke=alt.condition(hover, alt.value(INK), alt.value(PAGE_BG)),
        strokeWidth=alt.condition(hover, alt.value(3.0), alt.value(1.0)),
        tooltip=[
            alt.Tooltip(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY),
            alt.Tooltip(SUBCATEGORY.translate(ESCAPE), type="nominal", title=SUBCATEGORY),
            alt.Tooltip("display_value", type="nominal", title=VALUE),
        ],
    )
    .add_params(hover)
)

# Shading overlay - the smaller a cell is relative to its own sector, the
# more it is tinted toward a fixed near-black (same in both themes) (depth within the hierarchy).
shading = (
    alt.Chart(rects_df)
    .mark_rect(fill="#1A1A17")
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=None),
        x2="x2",
        y2="y2",
        opacity=alt.Opacity(
            "share_of_category",
            type="quantitative",
            scale=alt.Scale(domain=[0, 1], range=[SHADE_MAX, 0.0]),
            legend=None,
        ),
    )
)

name_labels = (
    alt.Chart(labels_df)
    .mark_text(fontSize=11, fontWeight="bold", dy=-9)
    .encode(
        color=alt.Color("label_color", type="nominal", scale=None),
        x=alt.X("x_center", type="quantitative", scale=x_scale),
        y=alt.Y("y_center", type="quantitative", scale=y_scale),
        text=alt.Text(SUBCATEGORY.translate(ESCAPE), type="nominal"),
    )
)

value_labels = (
    alt.Chart(labels_df)
    .mark_text(fontSize=10, dy=8)
    .encode(
        color=alt.Color("label_color", type="nominal", scale=None),
        x=alt.X("x_center", type="quantitative", scale=x_scale),
        y=alt.Y("y_center", type="quantitative", scale=y_scale),
        text=alt.Text("display_value", type="nominal"),
    )
)

chart = (
    alt.layer(group_outline, cells, shading, name_labels, value_labels)
    .properties(
        width=width,
        height=height,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="treemap-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_title(color=INK)
)

# Save: hard target 3200x1800 (see prompts/library/altair.md "Canvas")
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
