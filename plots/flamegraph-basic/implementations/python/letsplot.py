""" anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_rect,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Warm flame palette (the spec asks for it, a semantic exception to Imprint): yellows, oranges and reds, identical in both themes. Dark labels stay readable on all of them.
FLAME = ["#FFD54F", "#FFB74D", "#FFA726", "#FF8A65", "#F4795B", "#EF6C57"]
SEP = ";"  # separator of the frames in a stack path
LABEL_COLOR = "#1A1A17"
LABEL_CHAR_WIDTH = 0.013  # share of the total samples one label character takes at this canvas size
TIP_WIDTH = 30  # longest line in the hover box; a longer function name is cut and ends in "…"

# Columns: set these to your table's column names
FUNCTION = "function"  # role: function
STACK = "stack"  # role: stack
VALUE = "value"  # role: value
XMIN = "xmin"  # role: extra
XMAX = "xmax"  # role: extra
YMIN = "ymin"  # role: extra
YMAX = "ymax"  # role: extra
DEPTH = "depth"  # role: extra
SHARE = "share"  # role: extra
FILL = "fill"  # role: extra
LABEL = "label"  # role: extra
LABEL_X = "label_x"  # role: extra
LABEL_Y = "label_y"  # role: extra
CALLS = "calls"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Simulated CPU profile: one row per stack frame, with the samples spent in it (children included)
samples = {
    "main": 1000,
    "main;process_request": 800,
    "main;process_request;parse_input": 180,
    "main;process_request;parse_input;tokenize": 120,
    "main;process_request;parse_input;validate": 55,
    "main;process_request;compute": 420,
    "main;process_request;compute;matrix_mult": 210,
    "main;process_request;compute;matrix_mult;dot_product": 160,
    "main;process_request;compute;transform": 130,
    "main;process_request;compute;transform;normalize": 80,
    "main;process_request;compute;transform;scale": 45,
    "main;process_request;compute;aggregate": 70,
    "main;process_request;serialize": 190,
    "main;process_request;serialize;to_json": 110,
    "main;process_request;serialize;compress": 72,
    "main;init_config": 100,
    "main;init_config;load_file": 55,
    "main;init_config;parse_yaml": 40,
    "main;cleanup": 60,
    "main;cleanup;flush_cache": 35,
    "main;cleanup;close_conn": 22,
}
df = pd.DataFrame(
    {FUNCTION: [path.split(";")[-1] for path in samples], STACK: list(samples), VALUE: list(samples.values())}
)

# Plot: reads only df and the constants above
value_of = dict(zip(df[STACK], df[VALUE].fillna(0), strict=True))
parent_of = dict(zip(df[STACK], df[STACK].astype(str).str.rsplit(SEP, n=1).str[0], strict=True))

# A frame whose caller is not in the table is a root; roots share the baseline side by side
children = {}
for path, parent in parent_of.items():
    children.setdefault(parent if parent != path and parent in value_of else None, []).append(path)
total = float(sum(value_of[r] for r in children[None]))
value_of[None] = total

# Breadth-first layout: a frame's children sit side by side within its width, in proportion to
# their samples; half of the frame's own (self) time is left as a gap before the first child
xrange = {None: (0.0, total)}
rank = {None: 0}
depth_of = {None: -1}
queue = [None]
while queue:
    parent = queue.pop(0)
    kids = sorted(children.get(parent, []), key=str)
    if not kids:
        continue
    xmin, xmax = xrange[parent]
    scale = (xmax - xmin) / value_of[parent]
    self_time = value_of[parent] - sum(value_of[k] for k in kids)
    cursor = xmin + max(self_time, 0) * scale * 0.5
    for i, kid in enumerate(kids):
        xrange[kid] = (cursor, cursor + value_of[kid] * scale)
        rank[kid] = rank[parent] + i
        depth_of[kid] = depth_of[parent] + 1
        cursor = xrange[kid][1]
        queue.append(kid)

df[DEPTH] = df[STACK].map(depth_of)
df[XMIN] = df[STACK].map(lambda p: xrange[p][0])
df[XMAX] = df[STACK].map(lambda p: xrange[p][1])
df[YMIN] = df[DEPTH].astype(float)
df[YMAX] = df[YMIN] + 1.0
df[SHARE] = (df[VALUE] / total * 100).round(1)
# Neighbouring frames differ in hue: the shade steps with depth and with the sibling rank
df[FILL] = [FLAME[(d + rank[p]) % len(FLAME)] for d, p in zip(df[DEPTH], df[STACK], strict=True)]

# A name is drawn only when the bar is wide enough to contain it
fits = (df[XMAX] - df[XMIN]) >= df[FUNCTION].str.len() * LABEL_CHAR_WIDTH * total
df[LABEL] = df[FUNCTION].where(fits, "")
df[LABEL_X] = (df[XMIN] + df[XMAX]) / 2
df[LABEL_Y] = (df[YMIN] + df[YMAX]) / 2

# Hover text: the call stack from the root down, one function per line, long names cut with "…"
df[CALLS] = [
    "\n".join(f if len(f) <= TIP_WIDTH else f[: TIP_WIDTH - 1] + "…" for f in path.split(SEP)) for path in df[STACK]
]

plot = (
    ggplot(df)
    + geom_rect(
        aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=FILL),
        color=PAGE_BG,
        size=0.3,
        tooltips=layer_tooltips()
        .title(f"@{{{FUNCTION}}}")
        .line(f"Samples: @{{{VALUE}}}")
        .line(f"Percentage: @{{{SHARE}}}%")
        .line("Stack:")
        .line(f"@{{{CALLS}}}"),
    )
    + geom_text(
        aes(x=LABEL_X, y=LABEL_Y, label=LABEL),
        data=df[df[LABEL] != ""],
        size=7,
        color=LABEL_COLOR,
        fontface="bold",
        label_padding=0.15,
    )
    + scale_fill_identity()
    + scale_x_continuous(expand=[0.005, 0])
    + scale_y_continuous(expand=[0.02, 0])
    + coord_cartesian(ylim=[-0.1, df[DEPTH].max() + 1.15])
    + labs(title="flamegraph-basic · python · letsplot · anyplot.ai")
    + theme_void()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK, hjust=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_margin=[22, 16, 10, 16],
    )
    + ggsize(800, 450)
)

# Save - canvas: ggsize(800, 450) * scale=4 -> 3200x1800 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
