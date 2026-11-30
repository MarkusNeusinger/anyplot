""" anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 84/100 | Updated: 2026-11-30
"""

import os
import sys

import pandas as pd


# Work around the naming conflict between this script (plotnine.py) and the plotnine package
script_dir = os.path.dirname(os.path.abspath(__file__))
for entry in (script_dir, "", "."):
    if entry in sys.path:
        sys.path.remove(entry)

from plotnine import (  # noqa: E402
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Warm flame gradient from the Imprint palette (semantic association: flame → fire).
# amber → ochre → matte red — single-polarity continuous, no external cmap.
FLAME_LOW = "#DDCC77"  # Imprint amber (cool flame, low samples)
FLAME_MID = "#BD8233"  # Imprint ochre (medium heat)
FLAME_HIGH = "#AE3030"  # Imprint matte red (hottest path)
BAR_EDGE = PAGE_BG  # subtle gap between siblings, theme-aware
# Every fill lighter than the matte-red end is too light for cream INK text in dark mode —
# those labels take dark ink in both themes so the contrast follows the fill, not the theme.
AMBER_LABEL_INK = "#1A1A17"

# Columns: set these to your table's column names
STACK = "stack"  # role: stack
FUNCTION = "function"  # role: function
VALUE = "samples"  # role: value

# Derived columns of the layout below the Data block
DEPTH = "depth"
PARENT = "parent"
XMIN = "xmin"
XMAX = "xmax"
YMIN = "ymin"
YMAX = "ymax"
LABEL = "label"
LABEL_X = "label_x"
LABEL_Y = "label_y"
LABEL_COLOR = "label_color"

# Data: simulated CPU profiling stacks (web request handling, 59 unique stacks); replace with your own table
stacks = {
    "main": 1000,
    "main;request_handler": 800,
    "main;request_handler;parse_headers": 150,
    "main;request_handler;parse_headers;parse_cookies": 60,
    "main;request_handler;parse_headers;read_content_type": 40,
    "main;request_handler;parse_headers;read_user_agent": 30,
    "main;request_handler;parse_body": 120,
    "main;request_handler;parse_body;decode_json": 90,
    "main;request_handler;parse_body;decode_json;tokenize": 35,
    "main;request_handler;parse_body;decode_json;parse_tree": 45,
    "main;request_handler;parse_body;validate_schema": 25,
    "main;request_handler;parse_body;validate_schema;check_required": 15,
    "main;request_handler;route_dispatch": 480,
    "main;request_handler;route_dispatch;auth_middleware": 100,
    "main;request_handler;route_dispatch;auth_middleware;verify_token": 70,
    "main;request_handler;route_dispatch;auth_middleware;verify_token;decode_jwt": 25,
    "main;request_handler;route_dispatch;auth_middleware;verify_token;check_signature": 30,
    "main;request_handler;route_dispatch;auth_middleware;verify_token;check_expiry": 10,
    "main;request_handler;route_dispatch;auth_middleware;check_permissions": 25,
    "main;request_handler;route_dispatch;auth_middleware;check_permissions;load_roles": 15,
    "main;request_handler;route_dispatch;query_database": 250,
    "main;request_handler;route_dispatch;query_database;build_query": 40,
    "main;request_handler;route_dispatch;query_database;build_query;bind_params": 20,
    "main;request_handler;route_dispatch;query_database;execute_sql": 160,
    "main;request_handler;route_dispatch;query_database;execute_sql;fetch_rows": 100,
    "main;request_handler;route_dispatch;query_database;execute_sql;fetch_rows;read_socket": 40,
    "main;request_handler;route_dispatch;query_database;execute_sql;fetch_rows;parse_rows": 45,
    "main;request_handler;route_dispatch;query_database;execute_sql;deserialize": 45,
    "main;request_handler;route_dispatch;query_database;execute_sql;deserialize;parse_json_blob": 30,
    "main;request_handler;route_dispatch;query_database;cache_result": 35,
    "main;request_handler;route_dispatch;query_database;cache_result;key_hash": 10,
    "main;request_handler;route_dispatch;query_database;cache_result;serialize_value": 20,
    "main;request_handler;route_dispatch;render_template": 110,
    "main;request_handler;route_dispatch;render_template;compile_template": 40,
    "main;request_handler;route_dispatch;render_template;compile_template;parse_ast": 20,
    "main;request_handler;route_dispatch;render_template;compile_template;bytecode_gen": 15,
    "main;request_handler;route_dispatch;render_template;apply_filters": 55,
    "main;request_handler;route_dispatch;render_template;apply_filters;escape_html": 20,
    "main;request_handler;route_dispatch;render_template;apply_filters;format_date": 15,
    "main;request_handler;route_dispatch;render_template;apply_filters;truncate_text": 10,
    "main;request_handler;send_response": 40,
    "main;request_handler;send_response;serialize_body": 8,
    "main;request_handler;send_response;compress_gzip": 30,
    "main;request_handler;send_response;compress_gzip;deflate": 25,
    "main;gc_collect": 80,
    "main;gc_collect;mark_sweep": 60,
    "main;gc_collect;mark_sweep;traverse_refs": 30,
    "main;gc_collect;mark_sweep;mark_objects": 25,
    "main;gc_collect;compact_heap": 15,
    "main;gc_collect;compact_heap;move_objects": 10,
    "main;logging": 100,
    "main;logging;format_message": 40,
    "main;logging;format_message;render_format_str": 20,
    "main;logging;format_message;serialize_args": 15,
    "main;logging;write_file": 50,
    "main;logging;write_file;buffer_write": 30,
    "main;logging;write_file;fsync": 15,
    "main;heartbeat": 15,
    "main;heartbeat;ping_monitoring": 10,
}
df = pd.DataFrame(
    {STACK: list(stacks), FUNCTION: [path.split(";")[-1] for path in stacks], VALUE: list(stacks.values())}
)

# Plot: reads only df and the constants above
df[DEPTH] = df[STACK].str.count(";")
df[PARENT] = df[STACK].str.rsplit(";", n=1).str[0].where(df[DEPTH] > 0, "")
total_samples = df.loc[df[DEPTH] == 0, VALUE].sum()

# x positions: each frame starts at its parent's left edge, siblings laid out side by side;
# frames without a parent in the table (several roots) start side by side at zero
start: dict[str, float] = {}
cursor: dict[str, float] = {"": 0.0}
for stack_path, parent, value in df.sort_values(DEPTH, kind="stable")[[STACK, PARENT, VALUE]].itertuples(index=False):
    key = parent if parent in start else ""
    start[stack_path] = cursor.setdefault(key, start.get(key, 0.0))
    cursor[key] += value
df[XMIN] = df[STACK].map(start)
df[XMAX] = df[XMIN] + df[VALUE]
df[YMIN] = df[DEPTH] + 0.05
df[YMAX] = df[DEPTH] + 0.95

# Labels only where the name fits inside its bar; dark text on every fill lighter than the red end
fits = df[VALUE] / total_samples >= (0.0078 * df[FUNCTION].str.len()).clip(lower=0.04)
df[LABEL] = df[FUNCTION].where(fits, "")
df[LABEL_X] = (df[XMIN] + df[XMAX]) / 2
df[LABEL_Y] = df[DEPTH] + 0.5
df[LABEL_COLOR] = INK
df.loc[df[VALUE] < total_samples * 0.7, LABEL_COLOR] = AMBER_LABEL_INK
max_depth = df[DEPTH].max()

plot = (
    ggplot(df)
    + geom_rect(aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=VALUE), color=BAR_EDGE, size=0.4)
    + geom_text(
        aes(x=LABEL_X, y=LABEL_Y, label=LABEL, color=LABEL_COLOR),
        size=6,
        fontweight="bold",
        family="DejaVu Sans",
        show_legend=False,
    )
    + scale_color_identity()
    + scale_fill_gradientn(
        colors=[FLAME_LOW, FLAME_MID, FLAME_HIGH], name="Samples", breaks=[100, 500, 1000], limits=(0, total_samples)
    )
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0.1))
    + coord_cartesian(ylim=(0, max_depth + 1.1))
    + labs(title="flamegraph-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid=element_blank(),
        plot_title=element_text(size=12, color=INK, weight="bold", ha="center", margin={"b": 8, "t": 4}),
        plot_margin=0.02,
        legend_position="bottom",
        legend_direction="horizontal",
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_title=element_text(size=10, color=INK, weight="bold"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_width=70,
        legend_key_height=8,
        legend_box_margin=4,
    )
)

# Save — figsize=(8, 4.5) @ dpi=400 → 3200×1800
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
