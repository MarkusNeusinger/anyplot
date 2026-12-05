"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LABEL_DARK = "#1A1A17"  # in-bar text on the light amber and ochre rows (same in both themes)
LABEL_LIGHT = "#F0EFE8"  # in-bar text on the matte-red rows (same in both themes)

# Imprint palette (canonical order); flame graphs use a warm ramp instead of the categorical
# colors, a semantic exception of the style guide: amber -> ochre -> matte red, all Imprint members.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
WARM_STOPS = ["#DDCC77", "#BD8233", "#AE3030"]

# Constants
DARK_LABEL_SHARE = 0.7  # rows below this share of the maximum depth are light enough for dark text
PLOT_WIDTH_PX = 690  # approximate drawn width of the x axis, used to decide which names fit
CHAR_WIDTH_PX = 7.0  # approximate width of one bold 10 pt character
LABEL_PAD_PX = 6  # breathing room inside a bar

# Columns: set these to your table's column names
FUNCTION = "Function"  # role: function
STACK = "Stack"  # role: stack
VALUE = "Samples (count)"  # role: value
START = "Start"  # role: extra
END = "End"  # role: extra
DEPTH = "Stack depth (level)"  # role: extra
SHARE = "Share of samples (%)"  # role: extra
LABEL = "Label"  # role: extra
LABEL_INK = "Label ink"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Simulated CPU profiling samples from a Python web request handler (semicolon-delimited stacks).
stacks = {
    "main": 500,
    "main;request_handler": 420,
    "main;request_handler;parse_headers": 80,
    "main;request_handler;parse_headers;decode_utf8": 45,
    "main;request_handler;parse_headers;validate_fields": 30,
    "main;request_handler;route_dispatch": 60,
    "main;request_handler;route_dispatch;regex_match": 40,
    "main;request_handler;process_request": 250,
    "main;request_handler;process_request;db_query": 140,
    "main;request_handler;process_request;db_query;connect_pool": 25,
    "main;request_handler;process_request;db_query;execute_sql": 90,
    "main;request_handler;process_request;db_query;execute_sql;parse_query": 35,
    "main;request_handler;process_request;db_query;execute_sql;fetch_rows": 45,
    "main;request_handler;process_request;db_query;serialize": 20,
    "main;request_handler;process_request;template_render": 80,
    "main;request_handler;process_request;template_render;compile_template": 30,
    "main;request_handler;process_request;template_render;render_html": 45,
    "main;request_handler;process_request;json_encode": 25,
    "main;request_handler;send_response": 25,
    "main;request_handler;send_response;compress_gzip": 18,
    "main;gc_collect": 50,
    "main;gc_collect;mark_sweep": 35,
    "main;gc_collect;compact_heap": 12,
    "main;logger": 25,
    "main;logger;format_message": 15,
    "main;logger;write_file": 8,
}
df = pd.DataFrame(
    {FUNCTION: [path.split(";")[-1] for path in stacks], STACK: list(stacks), VALUE: list(stacks.values())}
)

# Plot
# Pack each frame into an x-span: the parent defines the range, its children fill it
# left to right, widest first (standard flame graph layout).
df[DEPTH] = df[STACK].str.count(";")
df["_parent"] = df[STACK].str.rpartition(";")[0]
total = df.loc[df[DEPTH] == 0, VALUE].sum()
start_of = {}
for _, row in df.sort_values([DEPTH, VALUE], ascending=[True, False]).iterrows():
    if row[DEPTH] == 0:
        start_of[row[STACK]] = 0
        continue
    siblings = df[df["_parent"] == row["_parent"]]
    earlier = siblings[(siblings[VALUE] > row[VALUE]) | ((siblings[VALUE] == row[VALUE]) & (siblings.index < row.name))]
    start_of[row[STACK]] = start_of[row["_parent"]] + earlier[VALUE].sum()

df[START] = df[STACK].map(start_of)
df[END] = df[START] + df[VALUE]
df[SHARE] = (df[VALUE] / total * 100).round(1)
max_depth = int(df[DEPTH].max())

# Name a frame only when its text fits inside the bar, in ink that follows the fill
fits = df[VALUE] / total * PLOT_WIDTH_PX > df[FUNCTION].str.len() * CHAR_WIDTH_PX + LABEL_PAD_PX
df[LABEL] = df[FUNCTION].where(fits, "")
df[LABEL_INK] = (df[DEPTH] / max_depth).map(lambda share: LABEL_DARK if share < DARK_LABEL_SHARE else LABEL_LIGHT)
df["_mid"] = (df[START] + df[END]) / 2

TITLE = "flamegraph-basic · python · altair · anyplot.ai"
ratio = 67 / len(TITLE) if len(TITLE) > 67 else 1.0
TITLE_PX = max(11, round(16 * ratio))

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_field, x2_field = START.translate(ESCAPE), END.translate(ESCAPE)
depth_field = DEPTH.translate(ESCAPE)

hover = alt.selection_point(on="pointerover", fields=[STACK.translate(ESCAPE)], empty=False, clear="pointerout")

bars = (
    alt.Chart(df)
    .mark_rect(stroke=PAGE_BG, strokeWidth=0.6, cornerRadius=2)
    .encode(
        x=alt.X(x_field, type="quantitative", title=VALUE, scale=alt.Scale(domain=[0, total], nice=False)),
        x2=alt.X2(x2_field),
        y=alt.Y(depth_field, type="ordinal", title=DEPTH, sort="descending"),
        color=alt.Color(
            depth_field,
            type="quantitative",
            scale=alt.Scale(domain=[0, max_depth], range=WARM_STOPS, interpolate="hsl"),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip(FUNCTION.translate(ESCAPE), type="nominal", title=FUNCTION),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE),
            alt.Tooltip(SHARE.translate(ESCAPE), type="quantitative", title=SHARE, format=".1f"),
            alt.Tooltip(STACK.translate(ESCAPE), type="nominal", title=STACK),
        ],
    )
)

# Hover overlay: an ink outline that lights up only the bar under the pointer
highlight = (
    alt.Chart(df)
    .mark_rect(stroke=INK, strokeWidth=2.5, fill="transparent", cornerRadius=2)
    .encode(
        x=alt.X(x_field, type="quantitative"),
        x2=alt.X2(x2_field),
        y=alt.Y(depth_field, type="ordinal", sort="descending"),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.0)),
    )
    .add_params(hover)
)

labels = (
    alt.Chart(df)
    .mark_text(fontSize=10, fontWeight="bold", align="center", baseline="middle")
    .encode(
        x=alt.X("_mid", type="quantitative"),
        y=alt.Y(depth_field, type="ordinal", sort="descending"),
        text=alt.Text(LABEL.translate(ESCAPE), type="nominal"),
        color=alt.Color(LABEL_INK.translate(ESCAPE), type="nominal", scale=None, legend=None),
    )
)

chart = (
    alt.layer(bars, highlight, labels)
    .interactive()
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(TITLE, fontSize=TITLE_PX, color=INK, anchor="start", offset=12),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
)

# Save PNG at 3200 x 1800 (800 x 450 at scale 4), then the interactive HTML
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
