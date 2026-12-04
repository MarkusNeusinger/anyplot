"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: warm semantic exception for flame graphs (amber -> ochre -> matte red),
# all three stops are Imprint members; the fills are the same in both themes.
WARM_STOPS = ["#DDCC77", "#BD8233", "#AE3030"]

# Constants
LABEL_DARK = "#1A1A17"  # in-bar label ink on the amber and ochre frames
LABEL_LIGHT = "#FAF8F1"  # in-bar label ink on the red frames
LABEL_PX = 5.4  # estimated width of one 10 pt label character on the 4x canvas, in chart px
VIEW_PX = 740  # estimated width of the plotting area in chart px

# Columns: set these to your table's column names
FUNCTION = "Function"  # role: function
STACK = "Call stack"  # role: stack
SAMPLES = "Samples (count)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# (one row per stack frame, the call stack as semicolon-delimited path from the root)
profile = {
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
    {FUNCTION: [path.split(";")[-1] for path in profile], STACK: list(profile), SAMPLES: list(profile.values())}
)

# Plot: reads only df and the constants above
frames = df.dropna(subset=[SAMPLES, STACK]).copy()
frames["depth"] = frames[STACK].str.count(";")
frames = frames.sort_values("depth", kind="stable")
total = frames.loc[frames["depth"] == 0, SAMPLES].sum()
max_depth = int(frames["depth"].max())

# Pack each frame into an x-span: the parent defines the range, its children fill it
# left to right, widest first, so every callee sits within its caller's width.
spans = {}
for parent, group in frames.groupby(frames[STACK].str.rpartition(";")[0], sort=False):
    start = spans.get(parent, 0.0)
    for path, samples in group.sort_values(SAMPLES, ascending=False, kind="stable")[[STACK, SAMPLES]].itertuples(
        index=False
    ):
        spans[path] = start
        start += samples
frames["x0"] = frames[STACK].map(spans)
frames["x1"] = frames["x0"] + frames[SAMPLES]
frames["pct"] = (frames[SAMPLES] / total * 100).round(1)

# Fill: piecewise-linear blend along the warm stops by depth, and the label ink with the better contrast
stop_rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in WARM_STOPS], dtype=float)
t = frames["depth"].to_numpy() / max(max_depth, 1)
rgb = np.stack([np.interp(t, np.linspace(0, 1, len(WARM_STOPS)), stop_rgb[:, k]) for k in range(3)], axis=1)
frames["fill"] = [f"#{int(r):02x}{int(g):02x}{int(b):02x}" for r, g, b in np.round(rgb)]
luma = (rgb @ [0.2126, 0.7152, 0.0722]) / 255
frames["ink"] = np.where(luma > 0.3, LABEL_DARK, LABEL_LIGHT)

# Label a frame only when its name fits inside its own bar
fits = frames[SAMPLES] / total * VIEW_PX >= frames[FUNCTION].str.len() * LABEL_PX + 4
frames["label"] = frames[FUNCTION].where(fits, "")
frames["mid"] = (frames["x0"] + frames["x1"]) / 2

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FN, ST, SM = (name.translate(ESCAPE) for name in (FUNCTION, STACK, SAMPLES))

TITLE = "flamegraph-basic · python · altair · anyplot.ai"
TITLE_PX = max(11, round(16 * (67 / len(TITLE) if len(TITLE) > 67 else 1.0)))

hover = alt.selection_point(on="pointerover", fields=["depth", "x0"], empty=False, clear="pointerout")

base = alt.Chart(frames)
depth_axis = alt.Y("depth", type="ordinal", title="Stack depth (level)", sort="descending")

bars = base.mark_rect(stroke=PAGE_BG, strokeWidth=0.6, cornerRadius=2).encode(
    x=alt.X("x0", type="quantitative", title=SAMPLES, scale=alt.Scale(domain=[0, total], nice=False)),
    x2="x1",
    y=depth_axis,
    color=alt.Color("fill", type="nominal", scale=None, legend=None),
    tooltip=[
        alt.Tooltip(FN, type="nominal", title=FUNCTION),
        alt.Tooltip(SM, type="quantitative", title=SAMPLES),
        alt.Tooltip("pct", type="quantitative", title="% of total", format=".1f"),
        alt.Tooltip(ST, type="nominal", title=STACK),
    ],
)

# Hover overlay: an ink outline that lights up only the bar under the pointer
highlight = (
    base.mark_rect(stroke=INK, strokeWidth=2.5, fill="transparent", cornerRadius=2)
    .encode(
        x="x0",
        x2="x1",
        y=alt.Y("depth", type="ordinal", sort="descending"),
        opacity=alt.condition(hover, alt.value(1.0), alt.value(0.0)),
    )
    .add_params(hover)
)

labels = base.mark_text(fontSize=10, fontWeight="bold", align="center", baseline="middle").encode(
    x=alt.X("mid", type="quantitative"),
    y=alt.Y("depth", type="ordinal", sort="descending"),
    text=alt.Text("label", type="nominal"),
    color=alt.Color("ink", type="nominal", scale=None, legend=None),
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

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
