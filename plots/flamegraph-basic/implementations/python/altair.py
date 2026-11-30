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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint warm semantic ramp: amber -> ochre -> matte red. Flame graphs carry a
# strong, widely-shared warm-palette convention; the spec calls it out directly,
# so this is a semantic exception ("Semantic exception" in the style guide).
# All three stops are Imprint members (amber anchor + ochre + matte-red).
WARM_STOPS = ["#DDCC77", "#BD8233", "#AE3030"]

# Columns: set these to your table's column names
FUNCTION = "Function"  # role: function
STACK = "Stack"  # role: stack
SAMPLES = "Samples (count)"  # role: value

# Data: simulated CPU profiling samples from a Python web request handler.
# Replace this block with your own table, for example df = pd.read_csv("profile.csv")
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
    {FUNCTION: [path.split(";")[-1] for path in stacks], STACK: list(stacks), SAMPLES: list(stacks.values())}
)

# Plot
# Pack each frame into an x-span: a parent defines the range, its children fill it
# left-to-right sorted widest-first. Standard icicle/flamegraph layout.
frames = df.assign(depth=df[STACK].str.count(";"), parent=df[STACK].str.rpartition(";")[0])
frames = frames.sort_values(["depth", SAMPLES], ascending=[True, False], kind="stable")
total_samples = frames.loc[frames["depth"] == 0, SAMPLES].sum()
max_depth = int(frames["depth"].max())

cursor = {"": 0}  # next free x position inside each parent
starts = []
for stack_path, parent, value in zip(frames[STACK], frames["parent"], frames[SAMPLES]):
    start = cursor[parent]
    cursor[parent] = start + value
    cursor[stack_path] = start
    starts.append(start)
frames["x"] = starts
frames["x2"] = frames["x"] + frames[SAMPLES]
frames["pct"] = (frames[SAMPLES] / total_samples * 100).round(1)

TITLE = "flamegraph-basic · python · altair · anyplot.ai"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FUNC_F, STACK_F, SAMPLES_F = FUNCTION.translate(ESCAPE), STACK.translate(ESCAPE), SAMPLES.translate(ESCAPE)

alt.data_transformers.disable_max_rows()

hover = alt.selection_point(on="pointerover", fields=["stack_id"], empty=False, clear="pointerout")
frames["stack_id"] = frames[STACK]

# A name is labeled only when its bar is wide enough to hold it (about 0.75 % of the
# width per character plus padding).
base = alt.Chart(frames).transform_calculate(
    mid="(datum.x + datum.x2) / 2",
    label=f"datum['{SAMPLES_F}'] / {total_samples} > length(datum['{FUNC_F}']) * 0.0075 + 0.012 ? datum['{FUNC_F}'] : ''",
)

bars = base.mark_rect(stroke=PAGE_BG, strokeWidth=0.8).encode(
    x=alt.X("x:Q", title=SAMPLES, scale=alt.Scale(domain=[0, total_samples], nice=False)),
    x2="x2:Q",
    y=alt.Y("depth:O", title="Stack depth (level)", sort="descending"),
    color=alt.Color(
        "depth:Q", scale=alt.Scale(domain=[0, max_depth], range=WARM_STOPS, interpolate="hsl"), legend=None
    ),
    tooltip=[
        alt.Tooltip(f"{FUNC_F}:N", title=FUNCTION),
        alt.Tooltip(f"{SAMPLES_F}:Q", title=SAMPLES),
        alt.Tooltip("pct:Q", title="% of total", format=".1f"),
        alt.Tooltip(f"{STACK_F}:N", title=STACK),
    ],
)

# Hover overlay: an ink outline that appears only on the bar under the pointer (HTML only).
highlight = (
    base.mark_rect(stroke=INK, strokeWidth=2.5, fill="transparent")
    .encode(
        x="x:Q",
        x2="x2:Q",
        y=alt.Y("depth:O", sort="descending"),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.0)),
    )
    .add_params(hover)
)

# Fixed dark ink: the warm bars stay light-to-mid in luminance in both themes.
labels = base.mark_text(fontSize=10, color="#1A1A17", fontWeight="bold", align="center", baseline="middle").encode(
    x="mid:Q", y=alt.Y("depth:O", sort="descending"), text="label:N"
)

chart = (
    (bars + highlight + labels)
    .interactive()
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(TITLE, fontSize=16, color=INK, anchor="start", offset=12),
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

# Save PNG, then pad (never crop) to the canonical 3200×1800 canvas.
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
