"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette + theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Warm flame-graph colors from the Imprint palette (semantic exception: flame graphs use
# yellows, oranges and reds): amber, ochre, matte red. Label ink follows the bar, not the theme.
WARM = ["#DDCC77", IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]]
WARM_LABEL = ["#1A1A17", "#1A1A17", "#F0EFE8"]
BAR_EDGE = PAGE_BG  # hairline separation between neighbouring frames

# Constants
LABEL_FONT = "Consolas, Monaco, monospace"
SEP = ";"  # frame separator of the call-stack paths

FUNCTION = "Function"  # role: function
STACK = "Call stack"  # role: stack
SAMPLES = "Samples"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Simulated CPU profile of a web request handler: semicolon-delimited stacks, self samples.
raw_stacks = [
    ("main", 0),
    ("main;process_request", 0),
    ("main;process_request;parse_headers", 120),
    ("main;process_request;parse_headers;validate_encoding", 45),
    ("main;process_request;parse_body", 80),
    ("main;process_request;parse_body;decode_json", 60),
    ("main;process_request;parse_body;decode_json;alloc_buffer", 25),
    ("main;process_request;route_handler", 0),
    ("main;process_request;route_handler;auth_check", 90),
    ("main;process_request;route_handler;auth_check;verify_token", 70),
    ("main;process_request;route_handler;auth_check;verify_token;decrypt", 55),
    ("main;process_request;route_handler;auth_check;load_session", 40),
    ("main;process_request;route_handler;query_db", 0),
    ("main;process_request;route_handler;query_db;connect", 30),
    ("main;process_request;route_handler;query_db;execute_sql", 150),
    ("main;process_request;route_handler;query_db;execute_sql;optimize_plan", 85),
    ("main;process_request;route_handler;query_db;execute_sql;fetch_rows", 110),
    ("main;process_request;route_handler;query_db;execute_sql;fetch_rows;deserialize", 65),
    ("main;process_request;route_handler;render_template", 95),
    ("main;process_request;route_handler;render_template;compile", 50),
    ("main;process_request;route_handler;render_template;escape_html", 35),
    ("main;process_request;send_response", 0),
    ("main;process_request;send_response;compress", 75),
    ("main;process_request;send_response;write_socket", 55),
    ("main;gc_collect", 40),
    ("main;gc_collect;mark_sweep", 30),
    ("main;gc_collect;compact_heap", 20),
    ("main;log_metrics", 25),
    ("main;log_metrics;serialize", 15),
]
df = pd.DataFrame(
    {
        FUNCTION: [stack.split(";")[-1] for stack, _ in raw_stacks],
        STACK: [stack for stack, _ in raw_stacks],
        SAMPLES: [samples for _, samples in raw_stacks],
    }
)

# Plot
# Inclusive samples of every frame (self + all descendants); ancestors missing from df are added.
table = df.dropna(subset=[STACK])
self_samples = dict(zip(table[STACK], table[SAMPLES].fillna(0), strict=True))
frames = {SEP.join(stack.split(SEP)[: i + 1]) for stack in self_samples for i in range(stack.count(SEP) + 1)}
inclusive = {
    frame: sum(v for s, v in self_samples.items() if s == frame or s.startswith(frame + SEP)) for frame in frames
}
total = max(inclusive.values())

# Children sorted alphabetically (flame-graph convention); x positions via an iterative DFS
children = {}
for frame in frames:
    if frame.count(SEP):
        children.setdefault(frame.rsplit(SEP, 1)[0], []).append(frame)
for kids in children.values():
    kids.sort(key=lambda s: s.split(SEP)[-1])

roots = sorted(f for f in frames if not f.count(SEP))
bars = []  # (x_start, width, depth, function, samples, stack)
work = [(root, 0.0) for root in reversed(roots)]
while work:
    frame, x_start = work.pop()
    bars.append((x_start, inclusive[frame] / total, frame.count(SEP), frame.split(SEP)[-1], inclusive[frame], frame))
    child_x = x_start
    for child in children.get(frame, []):
        work.append((child, child_x))
        child_x += inclusive[child] / total
max_depth = max(bar[2] for bar in bars)

# Adjacent frames differ in color: cycle amber / ochre / red by left-to-right rank within a depth
color_index = {}
for depth in range(max_depth + 1):
    row = sorted((bar[0], bar[5]) for bar in bars if bar[2] == depth)
    for rank, (_x, frame) in enumerate(row):
        color_index[frame] = (rank + depth) % len(WARM)

fig = go.Figure()
for idx, color in enumerate(WARM):
    group = [bar for bar in bars if color_index[bar[5]] == idx]
    fig.add_trace(
        go.Bar(
            x=[bar[1] for bar in group],
            y=[bar[2] for bar in group],
            base=[bar[0] for bar in group],
            orientation="h",
            marker={"color": color, "line": {"color": BAR_EDGE, "width": 0.6}},
            width=0.98,
            showlegend=False,
            hovertemplate=[
                f"<b>{bar[3]}</b><br>{STACK}: {bar[5]}<br>{SAMPLES}: {bar[4]} ({bar[1] * 100:.1f}%)<extra></extra>"
                for bar in group
            ],
        )
    )

# In-bar labels: drop or ellipsize so text never leaves its bar (hover carries the full name)
MARGIN = {"l": 80, "r": 40, "t": 60, "b": 70}
inner_px = 800 - MARGIN["l"] - MARGIN["r"]
px_per_char = 7.8
for x_start, width, depth, func_name, _samples, frame in bars:
    max_chars = int(inner_px * width / px_per_char)
    if max_chars < 4:
        continue
    text = func_name if len(func_name) <= max_chars else func_name[: max_chars - 1] + "…"
    fig.add_annotation(
        x=x_start + width / 2,
        y=depth,
        text=text,
        showarrow=False,
        font={"size": 13, "color": WARM_LABEL[color_index[frame]], "family": LABEL_FONT},
    )

fig.update_layout(
    autosize=False,
    title={
        "text": "flamegraph-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    barmode="overlay",
    bargap=0,
    hoverlabel={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "font": {"family": LABEL_FONT, "size": 12, "color": INK},
        "align": "left",
    },
    xaxis={
        "title": {"text": "Share of total samples", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, 1],
        "tickformat": ".0%",
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Stack depth (root → leaf)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "dtick": 1,
        "range": [-0.6, max_depth + 0.6],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
)

# Save: landscape 3200 x 1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    config={
        "displaylogo": False,
        "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"],
        "toImageButtonOptions": {"format": "png", "filename": "flamegraph-basic", "scale": 4},
    },
)
