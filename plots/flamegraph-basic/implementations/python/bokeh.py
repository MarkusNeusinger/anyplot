""" anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Warm flame-graph hues from the Imprint palette (ochre, matte red) plus the amber anchor
WARM = [IMPRINT_PALETTE[3], IMPRINT_PALETTE[4], ANYPLOT_AMBER]
# Label ink is chosen per fill, identical in both themes because the fills are
LABEL_DARK, LABEL_LIGHT = "#1A1A17", "#F0EFE8"

# Canvas
W, H = 3200, 1800

# Columns: set these to your table's column names
FUNCTION = "Function"  # role: function
STACK = "Call stack"  # role: stack
VALUE = "Samples"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Simulated CPU profile of a small web server (10,000 samples)
stacks = [
    "main",
    "main;handle_request",
    "main;handle_request;parse_headers",
    "main;handle_request;parse_headers;read_line",
    "main;handle_request;parse_headers;read_line;decode_utf8",
    "main;handle_request;parse_headers;read_line;strip_whitespace",
    "main;handle_request;parse_headers;validate_content_type",
    "main;handle_request;parse_headers;parse_cookies",
    "main;handle_request;authenticate",
    "main;handle_request;authenticate;verify_token",
    "main;handle_request;authenticate;verify_token;decode_jwt",
    "main;handle_request;authenticate;verify_token;decode_jwt;base64_decode",
    "main;handle_request;authenticate;verify_token;decode_jwt;verify_signature",
    "main;handle_request;authenticate;verify_token;check_expiry",
    "main;handle_request;authenticate;load_user",
    "main;handle_request;authenticate;load_user;query_cache",
    "main;handle_request;authenticate;load_user;query_db",
    "main;handle_request;process_query",
    "main;handle_request;process_query;parse_sql",
    "main;handle_request;process_query;parse_sql;tokenize",
    "main;handle_request;process_query;parse_sql;build_ast",
    "main;handle_request;process_query;optimize",
    "main;handle_request;process_query;optimize;rewrite_joins",
    "main;handle_request;process_query;optimize;estimate_cost",
    "main;handle_request;process_query;execute",
    "main;handle_request;process_query;execute;fetch_rows",
    "main;handle_request;process_query;execute;fetch_rows;read_index",
    "main;handle_request;process_query;execute;fetch_rows;read_index;btree_search",
    "main;handle_request;process_query;execute;fetch_rows;read_index;page_read",
    "main;handle_request;process_query;execute;fetch_rows;deserialize",
    "main;handle_request;process_query;execute;fetch_rows;deserialize;decode_row",
    "main;handle_request;process_query;execute;apply_filter",
    "main;handle_request;process_query;execute;apply_filter;compare_values",
    "main;handle_request;process_query;execute;apply_filter;check_null",
    "main;handle_request;process_query;format_result",
    "main;handle_request;process_query;format_result;build_json",
    "main;handle_request;process_query;format_result;paginate",
    "main;handle_request;send_response",
    "main;handle_request;send_response;serialize_json",
    "main;handle_request;send_response;serialize_json;encode_utf8",
    "main;handle_request;send_response;compress",
    "main;handle_request;send_response;compress;deflate",
    "main;handle_request;send_response;write_socket",
    "main;gc_collect",
    "main;gc_collect;mark_phase",
    "main;gc_collect;mark_phase;trace_refs",
    "main;gc_collect;mark_phase;check_weak_refs",
    "main;gc_collect;sweep_phase",
    "main;gc_collect;sweep_phase;free_objects",
    "main;gc_collect;sweep_phase;compact_heap",
    "main;log_metrics",
    "main;log_metrics;collect_counters",
    "main;log_metrics;flush_buffer",
    "main;log_metrics;flush_buffer;write_file",
    "main;log_metrics;flush_buffer;rotate_log",
]
samples = [
    10000, 8500, 1200, 700, 350, 200, 300, 150, 2000, 1400, 900, 500, 350, 400, 500, 300, 180, 4000, 600, 350,
    200, 500, 280, 180, 2400, 1500, 800, 500, 250, 600, 400, 700, 450, 200, 400, 250, 120, 1000, 500, 300,
    300, 200, 150, 1000, 550, 350, 150, 400, 250, 120, 400, 200, 150, 100, 40,
]  # fmt: skip
df = pd.DataFrame({STACK: stacks, VALUE: samples})
df[FUNCTION] = df[STACK].str.split(";").str[-1]

# Plot: reads only df and the constants above
frames = df.dropna(subset=[VALUE]).set_index(STACK)
parts = {key: key.split(";") for key in frames.index}
children_map = {}
for key, path in parts.items():
    parent = ";".join(path[:-1])
    if len(path) > 1 and parent in frames.index:
        children_map.setdefault(parent, []).append(key)
roots = [key for key, path in parts.items() if len(path) == 1]
total_samples = frames.loc[roots, VALUE].sum()

# One hue per top-level branch (code area), in order of first appearance
branches = list(dict.fromkeys(path[1] for path in parts.values() if len(path) > 1))
branch_color = {name: WARM[i % len(WARM)] for i, name in enumerate(branches)}

# Layout: iterative DFS placing each child proportional to its sample share.
# Siblings run in reverse alphabetical order left to right; the x-axis is not temporal.
rects = []
x_end_total = 100.0
work_stack = []
x_cursor = 0.0
for root in sorted(roots, reverse=True):
    root_w = x_end_total * frames.loc[root, VALUE] / total_samples
    work_stack.append((root, x_cursor, x_cursor + root_w))
    x_cursor += root_w
while work_stack:
    stack_key, x_start, x_end = work_stack.pop()
    row = frames.loc[stack_key]
    depth = len(parts[stack_key]) - 1
    # Subtle parity-based alpha gives adjacent frames a faint banding cue
    fill_alpha = 1.0 if depth % 2 == 0 else 0.9
    color = branch_color.get(parts[stack_key][1], ANYPLOT_AMBER) if depth >= 1 else ANYPLOT_AMBER
    rects.append(
        {
            "name": parts[stack_key][-1],
            "depth": depth,
            "x_center": (x_start + x_end) / 2,
            "y_center": depth + 0.5,
            "width": x_end - x_start,
            "color": color,
            "fill_alpha": fill_alpha,
            "samples": row[VALUE],
            "pct": f"{row[VALUE] / total_samples * 100:.1f}%",
            "stack": stack_key,
        }
    )
    current_x = x_start
    for ck in sorted(children_map.get(stack_key, []), reverse=True):
        cw = (x_end - x_start) * frames.loc[ck, VALUE] / row[VALUE]
        work_stack.append((ck, current_x, current_x + cw))
        current_x += cw

max_depth = max(r["depth"] for r in rects)
rect_df = pd.DataFrame(rects)
source = ColumnDataSource(rect_df)

# Plot — landscape canvas, axes hidden (flame-graph convention)
title = "flamegraph-basic · python · bokeh · anyplot.ai"
BORDER_X = 40
x_pad = 0.5
p = figure(
    width=W,
    height=H,
    title=title,
    x_range=(-x_pad, x_end_total + x_pad),
    y_range=(-0.05, max_depth + 1.05),
    tools="",
    toolbar_location=None,
    min_border_left=BORDER_X,
    min_border_right=BORDER_X,
    min_border_top=110,
    min_border_bottom=40,
)

bars = p.rect(
    x="x_center",
    y="y_center",
    width="width",
    height=0.94,
    source=source,
    fill_color="color",
    fill_alpha="fill_alpha",
    line_color=PAGE_BG,
    line_width=1.5,
)

# HoverTool — bokeh's distinctive interactive feature, surfaces the full call stack
hover = HoverTool(
    renderers=[bars],
    tooltips=[(FUNCTION, "@name"), (VALUE, "@samples"), ("CPU %", "@pct"), (STACK, "@stack")],
    point_policy="follow_mouse",
)
p.add_tools(hover)

# Function-name labels: the largest size from the ladder at which the text fits inside its own bar.
# Text width is estimated from the font size (CSS pt = 4/3 px, about 0.5 em per character).
px_per_unit = (W - 2 * BORDER_X) / (x_end_total + 2 * x_pad)
for r in rects:
    bar_px = r["width"] * px_per_unit * 0.96
    choice = None
    for text in (f"{r['name']} ({r['pct']})", r["name"]):
        for size_pt in (26, 22, 20):
            if len(text) * size_pt * 4 / 3 * 0.5 <= bar_px:
                choice = (text, size_pt)
                break
        if choice:
            break
    if choice is None:
        continue
    p.add_layout(
        Label(
            x=r["x_center"],
            y=r["y_center"],
            text=choice[0],
            text_align="center",
            text_baseline="middle",
            text_font_size=f"{choice[1]}pt",
            text_color=LABEL_LIGHT if r["color"] == IMPRINT_PALETTE[4] else LABEL_DARK,
        )
    )

# Style — chrome (axes hidden, theme-adaptive title + background)
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.title.align = "center"

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save — interactive HTML + headless-Chrome screenshot at exact canvas size.
# CDP setDeviceMetricsOverride makes the inner viewport authoritative — --window-size
# alone leaves Chrome chrome eating ~140 px, yielding 3200x1661 instead of 3200x1800.
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
