"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint warm semantic ramp: amber -> ochre -> matte red. Flame graphs carry a
# strong, widely-shared warm-palette convention; the spec calls it out directly,
# so this is a semantic exception ("Semantic exception" in the style guide).
# All three stops are Imprint members (amber anchor + ochre + matte-red).
WARM_STOPS = ["#DDCC77", "#BD8233", "#AE3030"]

# Constants
# In-bar label inks follow the bar's fill, not the page: the fills are the same in both themes.
LABEL_INK_ON_LIGHT = "#1A1A17"
LABEL_INK_ON_DARK = "#F0EFE8"
LABEL_FONT_PX = 8
LABEL_CHAR_PX = 4.6  # average advance of a bold 8 px character, with a little margin
LABEL_PAD_PX = 6  # clear space kept inside the bar around a label


def hex_rgb(color):
    """'#RRGGBB' as an array of three channels in [0, 1]."""
    return np.array([int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)])


def luminance(rgb):
    """WCAG relative luminance of RGB channels in [0, 1] (channel axis first)."""
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


# Columns: set these to your table's column names
FUNCTION = "Function"  # role: function
STACK = "Stack"  # role: stack
SAMPLES = "Samples (count)"  # role: value

# Data: replace this block with your own profile, for example df = pd.read_csv("profile.csv")
# Simulated CPU profiling samples from a Python web request handler: one row per stack, samples include callees
stacks = {
    "main": 1000,
    "main;request_handler": 820,
    "main;request_handler;parse_headers": 120,
    "main;request_handler;parse_headers;decode_utf8": 60,
    "main;request_handler;parse_headers;validate_fields": 40,
    "main;request_handler;parse_headers;validate_fields;check_content_type": 15,
    "main;request_handler;parse_headers;validate_fields;check_auth_header": 20,
    "main;request_handler;parse_headers;parse_cookies": 15,
    "main;request_handler;auth_middleware": 70,
    "main;request_handler;auth_middleware;verify_jwt": 50,
    "main;request_handler;auth_middleware;verify_jwt;base64_decode": 12,
    "main;request_handler;auth_middleware;verify_jwt;hmac_sha256": 32,
    "main;request_handler;auth_middleware;load_session": 15,
    "main;request_handler;route_dispatch": 60,
    "main;request_handler;route_dispatch;regex_match": 40,
    "main;request_handler;route_dispatch;resolve_view": 15,
    "main;request_handler;process_request": 480,
    "main;request_handler;process_request;db_query": 260,
    "main;request_handler;process_request;db_query;connect_pool": 35,
    "main;request_handler;process_request;db_query;connect_pool;acquire_conn": 25,
    "main;request_handler;process_request;db_query;execute_sql": 170,
    "main;request_handler;process_request;db_query;execute_sql;parse_query": 30,
    "main;request_handler;process_request;db_query;execute_sql;plan_query": 25,
    "main;request_handler;process_request;db_query;execute_sql;fetch_rows": 95,
    "main;request_handler;process_request;db_query;execute_sql;fetch_rows;socket_recv": 55,
    "main;request_handler;process_request;db_query;execute_sql;fetch_rows;decode_row": 35,
    "main;request_handler;process_request;db_query;execute_sql;bind_params": 15,
    "main;request_handler;process_request;db_query;serialize": 45,
    "main;request_handler;process_request;db_query;serialize;to_dict": 30,
    "main;request_handler;process_request;template_render": 140,
    "main;request_handler;process_request;template_render;compile_template": 40,
    "main;request_handler;process_request;template_render;compile_template;tokenize": 25,
    "main;request_handler;process_request;template_render;render_html": 90,
    "main;request_handler;process_request;template_render;render_html;escape_html": 30,
    "main;request_handler;process_request;template_render;render_html;render_loop": 50,
    "main;request_handler;process_request;template_render;render_html;render_loop;format_date": 20,
    "main;request_handler;process_request;json_encode": 45,
    "main;request_handler;process_request;json_encode;encode_str": 25,
    "main;request_handler;process_request;cache_lookup": 30,
    "main;request_handler;process_request;cache_lookup;redis_get": 22,
    "main;request_handler;send_response": 60,
    "main;request_handler;send_response;compress_gzip": 40,
    "main;request_handler;send_response;compress_gzip;deflate": 32,
    "main;request_handler;send_response;write_socket": 15,
    "main;gc_collect": 90,
    "main;gc_collect;mark_sweep": 60,
    "main;gc_collect;mark_sweep;mark_roots": 25,
    "main;gc_collect;mark_sweep;sweep_pages": 30,
    "main;gc_collect;compact_heap": 25,
    "main;logger": 50,
    "main;logger;format_message": 25,
    "main;logger;format_message;str_format": 15,
    "main;logger;write_file": 20,
    "main;logger;write_file;flush_buffer": 12,
    "main;metrics": 30,
    "main;metrics;record_latency": 18,
    "main;metrics;update_counter": 8,
}
df = pd.DataFrame({STACK: list(stacks), SAMPLES: list(stacks.values())})
df[FUNCTION] = df[STACK].str.split(";").str[-1]

# Plot: reads only df and the constants above
# Pack each frame into an x-span: the parent defines the range, children fill it
# left-to-right sorted widest-first. Standard icicle/flamegraph layout.
frames = df.rename(columns={STACK: "stack", SAMPLES: "samples", FUNCTION: "function"})
frames["depth"] = frames["stack"].str.count(";")
frames["parent"] = frames["stack"].str.rsplit(";", n=1).str[0].where(frames["depth"] > 0, "")
frames = frames.sort_values(["depth", "samples"], ascending=[True, False]).reset_index(drop=True)

next_x = {"": 0.0}  # left edge of the next free slot inside each frame
starts = []
for stack_path, parent, value in zip(frames["stack"], frames["parent"], frames["samples"], strict=True):
    start = next_x.get(parent, np.nan)
    starts.append(start)
    next_x[parent] = start + value
    next_x[stack_path] = start
frames["x"] = starts
frames["x2"] = frames["x"] + frames["samples"]

total_samples = frames.loc[frames["depth"] == 0, "samples"].sum()
frames["pct"] = (frames["samples"] / total_samples * 100).round(1)
max_depth = max(int(frames["depth"].max()), 1)

# Dark ink on light fills, light ink on dark fills: whichever contrasts more with the bar.
# The fill is the color scale's RGB interpolation of WARM_STOPS at depth / max_depth.
stops = np.array([hex_rgb(c) for c in WARM_STOPS])
t = frames["depth"].to_numpy() / max_depth
fill_lum = luminance(np.array([np.interp(t, np.linspace(0, 1, len(stops)), stops[:, k]) for k in range(3)]))
contrast_dark = (fill_lum + 0.05) / (luminance(hex_rgb(LABEL_INK_ON_LIGHT)) + 0.05)
contrast_light = (luminance(hex_rgb(LABEL_INK_ON_DARK)) + 0.05) / (fill_lum + 0.05)
frames["label_ink"] = np.where(contrast_dark >= contrast_light, LABEL_INK_ON_LIGHT, LABEL_INK_ON_DARK)

# Chart
TITLE = "flamegraph-basic · python · altair · anyplot.ai"
ratio = 67 / len(TITLE) if len(TITLE) > 67 else 1.0
TITLE_PX = max(11, round(16 * ratio))
CHART_W, CHART_H = 800, 450  # whole chart incl. title and axes (autosize fit)
VIEW_W = 720  # estimated plotting-area width after the y axis and padding, for label fitting

alt.data_transformers.disable_max_rows()

tooltip = [
    alt.Tooltip("function:N", title=FUNCTION),
    alt.Tooltip("samples:Q", title="Samples"),
    alt.Tooltip("pct:Q", title="% Total", format=".1f"),
    alt.Tooltip("stack:N", title=STACK),
]

hover = alt.selection_point(on="pointerover", fields=["stack"], empty=False, clear="pointerout")

# A label is drawn only when its estimated text width fits inside its own bar.
base = alt.Chart(frames).transform_calculate(
    mid="(datum.x + datum.x2) / 2",
    label=(
        f"datum.samples / {total_samples} * {VIEW_W} >= length(datum.function) * {LABEL_CHAR_PX} + {LABEL_PAD_PX}"
        " ? datum.function : ''"
    ),
)

bars = base.mark_rect(stroke=PAGE_BG, strokeWidth=0.6, cornerRadius=2).encode(
    x=alt.X("x:Q", title=SAMPLES, scale=alt.Scale(domain=[0, total_samples], nice=False)),
    x2="x2:Q",
    y=alt.Y("depth:O", title="Stack Depth (level)", sort="descending"),
    color=alt.Color(
        "depth:Q", scale=alt.Scale(domain=[0, max_depth], range=WARM_STOPS, interpolate="rgb"), legend=None
    ),
    tooltip=tooltip,
)

labels = base.mark_text(fontSize=LABEL_FONT_PX, fontWeight="bold", align="center", baseline="middle").encode(
    x="mid:Q",
    y=alt.Y("depth:O", sort="descending"),
    text="label:N",
    color=alt.Color("label_ink:N", scale=None),
    tooltip=tooltip,
)

# Hover overlay, drawn last so it catches the pointer over bars and names alike: an ink
# outline that lights up only the frame under the pointer, with the same tooltip.
highlight = (
    base.mark_rect(stroke=INK, strokeWidth=2.5, fill="transparent", cornerRadius=2)
    .encode(
        x="x:Q",
        x2="x2:Q",
        y=alt.Y("depth:O", sort="descending"),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.0)),
        tooltip=tooltip,
    )
    .add_params(hover)
)

chart = (
    (bars + labels + highlight)
    .interactive()
    .properties(
        width=CHART_W,
        height=CHART_H,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        padding=10,
        title=alt.Title(
            TITLE,
            subtitle="Hover bars to highlight · drag to pan · scroll to zoom",
            fontSize=TITLE_PX,
            subtitleFontSize=10,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=12,
            subtitlePadding=4,
        ),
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

# Save PNG, then PAD (never crop) to the canonical 3200×1800 canvas.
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
