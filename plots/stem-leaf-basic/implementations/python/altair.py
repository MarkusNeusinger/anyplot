""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BACK_TO_BACK_GROUPS = 2  # the back-to-back form compares exactly two groups around one stem column

# Columns: set these to your table's column names
HEIGHT = "Plant height after 10 weeks (cm)"  # role: value
PLOT = "Field plot"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("corn_heights.csv")
np.random.seed(42)
rainfed = np.random.normal(96, 17, 26).round()
irrigated = np.random.normal(134, 15, 26).round()
df = pd.DataFrame(
    {HEIGHT: np.concatenate([rainfed, irrigated]), PLOT: ["Rain-fed plot"] * 26 + ["Irrigated plot"] * 26}
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
values = df.dropna(subset=[HEIGHT]).copy()
values[PLOT] = values[PLOT].astype("string").fillna("(no group)")
groups = list(dict.fromkeys(values[PLOT]))
back_to_back = len(groups) == BACK_TO_BACK_GROUPS

# Leaf unit: a power of ten that gives about ten stems over the data's span
span = values[HEIGHT].max() - values[HEIGHT].min()
leaf_unit = 10.0 ** (np.floor(np.log10(span)) - 1) if span > 0 else 1.0
scaled = np.round(values[HEIGHT].to_numpy(dtype=float) / leaf_unit).astype(int)
values["stem"] = scaled // 10
values["leaf"] = scaled % 10
values = values.sort_values([PLOT, "stem", "leaf"], kind="stable")
values["rank"] = values.groupby([PLOT, "stem"]).cumcount()

# Leaf positions: the first group grows leftwards, every other one rightwards; smallest leaf next to the stem
values["side"] = np.where(back_to_back & (values[PLOT] == groups[0]), -1, 1)
values["x"] = values["side"] * (values["rank"] + 1.3)
values["leaf_text"] = values["leaf"].astype(str)

stems = np.arange(values["stem"].min(), values["stem"].max() + 1)
stem_rows = pd.DataFrame({"stem": stems, "stem_text": stems.astype(str)})
max_len = int(values["rank"].max()) + 1
x_left = -(max_len + 1.5) if back_to_back else -2.5
x_right = max_len + 1.5
header_y = stems.min() - 1.2

stem_width = len(str(stems.max())) * 0.32
dividers = pd.DataFrame({"x": [-stem_width, stem_width] if back_to_back else [stem_width]})
dividers["y_top"] = header_y + 0.6
dividers["y_bottom"] = stems.max() + 0.5

side_groups = groups if back_to_back else [", ".join(groups)]
headers = pd.DataFrame(
    {
        "x": [-stem_width - 0.6, stem_width + 0.6] if back_to_back else [stem_width + 0.6],
        "y": header_y,
        "label": side_groups,
        "align": ["right", "left"] if back_to_back else ["left"],
        "color": IMPRINT_PALETTE[: len(side_groups)],
    }
)

# Reading key from the first value of the data, in its own unit
first = values.iloc[0]
key_value = (first["stem"] * 10 + first["leaf"]) * leaf_unit
key_text = f"Key: {first['stem']} | {first['leaf']} = {key_value:g}"
if back_to_back:
    key_text += f"  (left side reads the same: {first['leaf']} | {first['stem']} = {key_value:g})"

y_scale = alt.Scale(domain=[stems.max() + 0.6, header_y - 0.6], nice=False, zero=False)
x_scale = alt.Scale(domain=[x_left, x_right], nice=False, zero=False)
hidden = alt.Axis(labels=False, ticks=False, domain=False, grid=False, title=None)
x_enc = alt.X("x", type="quantitative", scale=x_scale, axis=hidden)

leaves = (
    alt.Chart(values)
    .mark_text(font="DejaVu Sans Mono", fontSize=20, fontWeight="bold", baseline="middle")
    .encode(
        x=x_enc,
        y=alt.Y("stem", type="quantitative", scale=y_scale, axis=hidden),
        text=alt.Text("leaf_text", type="nominal"),
        color=alt.Color(
            PLOT.translate(ESCAPE), type="nominal", sort=groups, scale=alt.Scale(range=IMPRINT_PALETTE), legend=None
        ),
        tooltip=[
            alt.Tooltip(PLOT.translate(ESCAPE), type="nominal", title=PLOT),
            alt.Tooltip(HEIGHT.translate(ESCAPE), type="quantitative", title=HEIGHT),
        ],
    )
)

stem_labels = (
    alt.Chart(stem_rows)
    .mark_text(font="DejaVu Sans Mono", fontSize=20, color=INK, baseline="middle", align="center")
    .encode(
        x=alt.datum(0, type="quantitative", scale=x_scale, axis=hidden),
        y=alt.Y("stem", type="quantitative", scale=y_scale, axis=hidden),
        text=alt.Text("stem_text", type="nominal"),
    )
)

divider_lines = (
    alt.Chart(dividers)
    .mark_rule(color=INK_SOFT, strokeWidth=2.5)
    .encode(x=x_enc, y=alt.Y("y_top", type="quantitative", scale=y_scale, axis=hidden), y2="y_bottom")
)

group_headers = [
    alt.Chart(headers.iloc[[i]])
    .mark_text(fontSize=16, fontWeight="bold", baseline="middle", align=row.align, color=row.color)
    .encode(x=x_enc, y=alt.Y("y", type="quantitative", scale=y_scale, axis=hidden), text="label:N")
    for i, row in enumerate(headers.itertuples())
]

stem_header = (
    alt.Chart(pd.DataFrame({"y": [header_y], "label": ["Stem"]}))
    .mark_text(fontSize=13, color=INK_SOFT, baseline="middle", align="center")
    .encode(
        x=alt.datum(0, type="quantitative", scale=x_scale, axis=hidden),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=hidden),
        text="label:N",
    )
)

chart = (
    alt.layer(divider_lines, stem_labels, leaves, stem_header, *group_headers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "stem-leaf-basic · python · altair · anyplot.ai",
            subtitle=[f"{HEIGHT} by {PLOT.lower()}", key_text],
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="middle",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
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
