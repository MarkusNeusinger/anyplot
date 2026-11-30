"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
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

# Imprint hues: the root keeps the brand green as a single anchor, the top-level branches
# run through the warm Imprint positions (ochre, red, amber) of the conventional flame-graph look.
ROOT_COLOR = "#009E73"
WARM = ["#BD8233", "#AE3030", "#DDCC77", "#954477"]
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#FAF8F1"

# Constants
STACK = "Stack"  # role: stack
SAMPLES = "Samples"  # role: value

# Data — simulated CPU profile of a small web server
df = pd.DataFrame(
    [
        ("main", 10000),
        ("main;handle_request", 8500),
        ("main;handle_request;parse_headers", 1200),
        ("main;handle_request;parse_headers;read_line", 700),
        ("main;handle_request;parse_headers;read_line;decode_utf8", 350),
        ("main;handle_request;parse_headers;read_line;strip_whitespace", 200),
        ("main;handle_request;parse_headers;validate_content_type", 300),
        ("main;handle_request;parse_headers;parse_cookies", 150),
        ("main;handle_request;authenticate", 2000),
        ("main;handle_request;authenticate;verify_token", 1400),
        ("main;handle_request;authenticate;verify_token;decode_jwt", 900),
        ("main;handle_request;authenticate;verify_token;decode_jwt;base64_decode", 500),
        ("main;handle_request;authenticate;verify_token;decode_jwt;verify_signature", 350),
        ("main;handle_request;authenticate;verify_token;check_expiry", 400),
        ("main;handle_request;authenticate;load_user", 500),
        ("main;handle_request;authenticate;load_user;query_cache", 300),
        ("main;handle_request;authenticate;load_user;query_db", 180),
        ("main;handle_request;process_query", 4000),
        ("main;handle_request;process_query;parse_sql", 600),
        ("main;handle_request;process_query;parse_sql;tokenize", 350),
        ("main;handle_request;process_query;parse_sql;build_ast", 200),
        ("main;handle_request;process_query;optimize", 500),
        ("main;handle_request;process_query;optimize;rewrite_joins", 280),
        ("main;handle_request;process_query;optimize;estimate_cost", 180),
        ("main;handle_request;process_query;execute", 2400),
        ("main;handle_request;process_query;execute;fetch_rows", 1500),
        ("main;handle_request;process_query;execute;fetch_rows;read_index", 800),
        ("main;handle_request;process_query;execute;fetch_rows;read_index;btree_search", 500),
        ("main;handle_request;process_query;execute;fetch_rows;read_index;page_read", 250),
        ("main;handle_request;process_query;execute;fetch_rows;deserialize", 600),
        ("main;handle_request;process_query;execute;fetch_rows;deserialize;decode_row", 400),
        ("main;handle_request;process_query;execute;apply_filter", 700),
        ("main;handle_request;process_query;execute;apply_filter;compare_values", 450),
        ("main;handle_request;process_query;execute;apply_filter;check_null", 200),
        ("main;handle_request;process_query;format_result", 400),
        ("main;handle_request;process_query;format_result;build_json", 250),
        ("main;handle_request;process_query;format_result;paginate", 120),
        ("main;handle_request;send_response", 1000),
        ("main;handle_request;send_response;serialize_json", 500),
        ("main;handle_request;send_response;serialize_json;encode_utf8", 300),
        ("main;handle_request;send_response;compress", 300),
        ("main;handle_request;send_response;compress;deflate", 200),
        ("main;handle_request;send_response;write_socket", 150),
        ("main;gc_collect", 1000),
        ("main;gc_collect;mark_phase", 550),
        ("main;gc_collect;mark_phase;trace_refs", 350),
        ("main;gc_collect;mark_phase;check_weak_refs", 150),
        ("main;gc_collect;sweep_phase", 400),
        ("main;gc_collect;sweep_phase;free_objects", 250),
        ("main;gc_collect;sweep_phase;compact_heap", 120),
        ("main;log_metrics", 400),
        ("main;log_metrics;collect_counters", 200),
        ("main;log_metrics;flush_buffer", 150),
        ("main;log_metrics;flush_buffer;write_file", 100),
        ("main;log_metrics;flush_buffer;rotate_log", 40),
    ],
    columns=[STACK, SAMPLES],
)

# Plot — layout from df: iterative DFS placing each child proportional to its sample share.
# Sibling order is alphabetical (flame-graph convention; the x-axis is not temporal).
frames = df.dropna()
samples_of = dict(zip(frames[STACK], frames[SAMPLES], strict=True))
children_map = {}
for stack in frames[STACK]:
    parts = stack.split(";")
    children_map.setdefault(";".join(parts[:-1]) if len(parts) > 1 else None, []).append(stack)

root = children_map[None][0]
total_samples = samples_of[root]
# top-level branches get the warm hues, largest first
branches = sorted(children_map.get(root, []), key=lambda k: -samples_of[k])
branch_color = {b: WARM[i % len(WARM)] for i, b in enumerate(branches)}
rects = []
work_stack = [(root, 0.0, 100.0)]
while work_stack:
    stack_key, x_start, x_end = work_stack.pop()
    parts = stack_key.split(";")
    depth = len(parts) - 1
    width = x_end - x_start
    color = ROOT_COLOR if depth == 0 else branch_color[";".join(parts[:2])]
    # dark text on the light fills, light text on the dark ones (fixed per fill, both themes)
    luminance = sum(w * int(color[i : i + 2], 16) for w, i in ((0.30, 1), (0.59, 3), (0.11, 5)))
    rects.append(
        {
            "name": parts[-1],
            "x": (x_start + x_end) / 2,
            "y": depth + 0.5,
            "width": width,
            "color": color,
            "text_color": DARK_TEXT if luminance > 110 else LIGHT_TEXT,
            "count": samples_of[stack_key],
            "pct": f"{samples_of[stack_key] / total_samples * 100:.1f}%",
            "stack": stack_key,
        }
    )
    current_x = x_start
    for child in sorted(children_map.get(stack_key, []), reverse=True):
        child_width = width * samples_of[child] / samples_of[stack_key]
        work_stack.append((child, current_x, current_x + child_width))
        current_x += child_width

max_depth = max(len(s.split(";")) - 1 for s in frames[STACK])
source = ColumnDataSource(pd.DataFrame(rects))

title = "flamegraph-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=(0, 100),
    y_range=(0, max_depth + 1),
    tools="",
    toolbar_location=None,
    min_border_left=40,
    min_border_right=40,
    min_border_top=110,
    min_border_bottom=40,
)

bars = p.rect(
    x="x", y="y", width="width", height=1, source=source, fill_color="color", line_color=PAGE_BG, line_width=1.5
)

# HoverTool — bokeh's interactive feature, surfaces the full call stack in the HTML
p.add_tools(
    HoverTool(
        renderers=[bars],
        tooltips=[("Function", "@name"), (SAMPLES, "@count"), ("CPU %", "@pct"), ("Call Stack", "@stack")],
        point_policy="follow_mouse",
    )
)

# Function-name labels inside bars wide enough to fit them; narrower frames use the hover.
for r in rects:
    if r["width"] <= 5:
        continue
    font_size = "28pt" if r["width"] > 25 else "22pt" if r["width"] > 10 else "16pt"
    text = f"{r['name']} ({r['pct']})" if r["width"] > 12 else r["name"]
    p.add_layout(
        Label(
            x=r["x"],
            y=r["y"],
            text=text,
            text_align="center",
            text_baseline="middle",
            text_font_size=font_size,
            text_color=r["text_color"],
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
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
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
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport exactly: --window-size keeps a phantom title bar that shortens the shot.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
