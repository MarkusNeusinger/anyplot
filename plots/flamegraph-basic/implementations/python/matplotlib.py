"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
"""

import os

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Warm flame palette built from Imprint anchors (amber → ochre → matte red).
# Spec calls for the conventional warm flame-graph aesthetic; these three
# stops are the Imprint palette members that map onto that convention.
WARM_AMBER = "#DDCC77"  # Imprint amber anchor (cool / low-sample)
WARM_OCHRE = IMPRINT_PALETTE[3]  # Imprint position 4 (warm midtone)
WARM_RED = IMPRINT_PALETTE[4]  # Imprint position 5 (hot / high-sample)

# Constants
LABEL_MIN_SHARE = 0.04  # frames narrower than this share of the total get no label
BIG_SHARE = 0.18  # frames wider than this share get the larger bold label

# Columns: set these to your table's column names
STACK = "Call stack"  # role: stack
FUNCTION = "Function"  # role: function
SAMPLES = "CPU Samples"  # role: value
DEPTH = "Stack Depth"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Simulated CPU profiling stacks with sample counts, listed parent before child
# (the layout below relies on this order).
stacks = {
    "main": 950,
    "main;process_request": 800,
    "main;process_request;parse_input": 180,
    "main;process_request;parse_input;tokenize": 95,
    "main;process_request;parse_input;tokenize;split_lines": 50,
    "main;process_request;parse_input;tokenize;split_lines;find_newline": 30,
    "main;process_request;parse_input;tokenize;regex_match": 35,
    "main;process_request;parse_input;tokenize;regex_match;nfa_run": 22,
    "main;process_request;parse_input;validate": 45,
    "main;process_request;parse_input;validate;check_schema": 25,
    "main;process_request;parse_input;validate;check_schema;lookup_field": 15,
    "main;process_request;parse_input;validate;check_types": 15,
    "main;process_request;parse_input;normalize_keys": 30,
    "main;process_request;parse_input;normalize_keys;lowercase": 18,
    "main;process_request;compute": 450,
    "main;process_request;compute;matrix_multiply": 280,
    "main;process_request;compute;matrix_multiply;dot_product": 180,
    "main;process_request;compute;matrix_multiply;dot_product;simd_loop": 110,
    "main;process_request;compute;matrix_multiply;dot_product;accumulate": 55,
    "main;process_request;compute;matrix_multiply;allocate_buffer": 50,
    "main;process_request;compute;matrix_multiply;allocate_buffer;malloc": 30,
    "main;process_request;compute;matrix_multiply;allocate_buffer;zero_memory": 15,
    "main;process_request;compute;matrix_multiply;prefetch_data": 30,
    "main;process_request;compute;matrix_multiply;prefetch_data;cache_warm": 20,
    "main;process_request;compute;transform": 100,
    "main;process_request;compute;transform;normalize": 55,
    "main;process_request;compute;transform;normalize;compute_mean": 30,
    "main;process_request;compute;transform;normalize;subtract_mean": 18,
    "main;process_request;compute;transform;scale": 30,
    "main;process_request;compute;aggregate": 50,
    "main;process_request;compute;aggregate;group_by": 28,
    "main;process_request;compute;aggregate;group_by;hash_keys": 18,
    "main;process_request;compute;aggregate;reduce": 15,
    "main;process_request;send_response": 120,
    "main;process_request;send_response;serialize": 70,
    "main;process_request;send_response;serialize;to_json": 40,
    "main;process_request;send_response;serialize;to_json;format_value": 25,
    "main;process_request;send_response;serialize;escape_strings": 20,
    "main;process_request;send_response;compress": 25,
    "main;process_request;send_response;compress;gzip_encode": 18,
    "main;process_request;send_response;write_socket": 20,
    "main;process_request;send_response;write_socket;syscall_write": 15,
    "main;process_request;log_request": 30,
    "main;initialize": 100,
    "main;initialize;load_config": 55,
    "main;initialize;load_config;read_file": 30,
    "main;initialize;load_config;read_file;open_fd": 15,
    "main;initialize;load_config;parse_yaml": 20,
    "main;initialize;load_config;parse_yaml;tokenize_yaml": 12,
    "main;initialize;setup_logging": 25,
    "main;initialize;setup_logging;open_handlers": 15,
    "main;initialize;setup_logging;open_handlers;create_socket": 8,
    "main;initialize;register_handlers": 15,
    "main;gc_collect": 40,
    "main;gc_collect;mark_phase": 25,
    "main;gc_collect;mark_phase;scan_roots": 15,
    "main;gc_collect;mark_phase;scan_roots;walk_stack": 10,
    "main;gc_collect;sweep_phase": 12,
}
df = pd.DataFrame(
    {STACK: list(stacks), FUNCTION: [path.split(";")[-1] for path in stacks], SAMPLES: list(stacks.values())}
)

# Plot: reads only df and the constants above
df[DEPTH] = df[STACK].str.count(";")
total_samples = df.loc[df[DEPTH] == 0, SAMPLES].sum()

# Build flame graph rectangles with parent offset tracking
positions = {}
rects = []
parent_offsets = {}

for stack_path, func_name, samples, depth in zip(df[STACK], df[FUNCTION], df[SAMPLES], df[DEPTH], strict=True):
    if depth == 0:
        x_start = 0.0
    else:
        parent = stack_path.rsplit(";", 1)[0]
        if parent not in positions:
            continue
        x_start = parent_offsets.get(parent, positions[parent])
    positions[stack_path] = x_start
    parent_offsets[stack_path] = x_start
    if depth > 0:
        parent_offsets[parent] = x_start + samples
    rects.append((depth, func_name, x_start, samples))

# Warm sequential cmap built from Imprint palette members
flame_cmap = mcolors.LinearSegmentedColormap.from_list("flame_imprint", [WARM_AMBER, WARM_OCHRE, WARM_RED], N=256)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bar_height = 0.92
max_depth = int(df[DEPTH].max())

# Heuristic for whether a label fits inside its bar width (in data units).
# Axes width ≈ 82% of figsize width; x-axis spans 1.025 × the total.
# A character at fontsize N occupies ~N * 0.55 / 72 inches horizontally.
samples_per_inch = total_samples * 1.025 / (8 * 0.82)

for depth, func_name, x_start, width in rects:
    proportion = width / total_samples
    color_val = np.clip(proportion**0.6 * 1.8, 0.05, 1.0)
    color = flame_cmap(color_val)

    rect = mpatches.Rectangle(
        (x_start, depth - bar_height / 2),
        width,
        bar_height,
        facecolor=color,
        edgecolor=PAGE_BG,
        linewidth=0.6,
        zorder=2,
    )
    ax.add_patch(rect)

    bar_fraction = width / total_samples
    if bar_fraction < LABEL_MIN_SHARE:
        continue

    fontsize = 9 if bar_fraction > BIG_SHARE else 7.5
    fontweight = "bold" if bar_fraction > BIG_SHARE else "medium"
    char_w_samples = fontsize * 0.55 / 72 * samples_per_inch

    # Try name + percentage first; fall back to name only; skip if neither fits.
    candidate = f"{func_name} ({bar_fraction:.0%})"
    if len(candidate) * char_w_samples > width * 0.92:
        candidate = func_name
    if len(candidate) * char_w_samples > width * 0.92:
        continue
    label = candidate

    # Light text on the darker (red) end of the cmap, dark text on the
    # lighter (amber/ochre) end — data colors are theme-independent so
    # this decision uses color_val, not THEME.
    light_bar = color_val < 0.6
    text_color = "#1A1A17" if light_bar else "#FBEFE2"
    stroke_color = "#FAF8F1AA" if light_bar else "#00000055"
    path_effects = [pe.withStroke(linewidth=1.4, foreground=stroke_color)]

    ax.text(
        x_start + width / 2,
        depth,
        label,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight=fontweight,
        color=text_color,
        clip_on=True,
        path_effects=path_effects,
        zorder=5,
    )

# Style
ax.set_xlim(-0.01 * total_samples, 1.015 * total_samples)
ax.set_ylim(-0.6, max_depth + 0.6)
ax.set_xlabel(SAMPLES, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(DEPTH, fontsize=10, color=INK, labelpad=6)
ax.set_title("flamegraph-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", pad=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_yticks(range(max_depth + 1))
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_linewidth(0.6)
    ax.spines[s].set_color(INK_SOFT)

plt.tight_layout()
# Do NOT use bbox_inches="tight" — it would shave the canvas off-target.
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
