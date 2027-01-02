"""anyplot.ai
flamegraph-basic: Flame Graph for Performance Profiling
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette warm anchors. Flame graphs use a warm palette by domain
# convention; staying inside the Imprint palette means picking its closest
# warm members rather than inventing custom hexes.
IMPRINT_AMBER = "#DDCC77"
IMPRINT_OCHRE = "#BD8233"
IMPRINT_RED = "#AE3030"

sns.set_theme(
    style="ticks",
    context="paper",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Warm flame colormap from Imprint warm anchors via seaborn.blend_palette —
# the seaborn-native way to build a perceptually smooth multi-stop gradient.
flame_cmap = sns.blend_palette([IMPRINT_AMBER, IMPRINT_OCHRE, IMPRINT_RED], n_colors=256, as_cmap=True)

# Constants
N_COLS = 3800  # heatmap columns across the canvas; adjacent bars share cell edges without a seam


def color_for(name):
    # A polynomial hash of the characters (not Python's salted hash()) keeps colors
    # identical across PYTHONHASHSEED-randomised processes.
    h = 0
    for ch in name:
        h = (h * 131 + ord(ch)) % 65521
    return 0.18 + (h / 0xFFFF) * 0.78


# Columns: set these to your table's column names
FUNCTION = "Function"  # role: function
STACK = "Stack"  # role: stack
SAMPLES = "Samples"  # role: value
DEPTH = "Stack depth"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Simulated CPU profiling stacks — ~65 stack traces, 7 depth levels.
# Models a web-service request handler with realistic bottleneck patterns.
stacks = {
    "main": 950,
    "main;init_config": 50,
    "main;process_request": 600,
    "main;cleanup": 80,
    "main;log_metrics": 180,
    "main;health_check": 40,
    "main;init_config;load_env": 25,
    "main;init_config;parse_args": 20,
    "main;process_request;parse_headers": 80,
    "main;process_request;authenticate": 120,
    "main;process_request;handle_route": 350,
    "main;process_request;send_response": 30,
    "main;process_request;log_request": 15,
    "main;cleanup;close_connections": 45,
    "main;cleanup;flush_logs": 30,
    "main;log_metrics;collect_stats": 90,
    "main;log_metrics;write_to_disk": 60,
    "main;log_metrics;aggregate": 25,
    "main;health_check;ping_db": 20,
    "main;health_check;check_memory": 15,
    "main;process_request;parse_headers;decode_utf8": 35,
    "main;process_request;parse_headers;validate_content_type": 30,
    "main;process_request;parse_headers;extract_cookies": 10,
    "main;process_request;authenticate;verify_token": 70,
    "main;process_request;authenticate;check_permissions": 40,
    "main;process_request;handle_route;query_database": 200,
    "main;process_request;handle_route;serialize_response": 90,
    "main;process_request;handle_route;compress": 40,
    "main;process_request;handle_route;cache_lookup": 15,
    "main;process_request;send_response;write_headers": 15,
    "main;process_request;send_response;write_body": 10,
    "main;log_metrics;collect_stats;cpu_usage": 40,
    "main;log_metrics;collect_stats;mem_usage": 35,
    "main;log_metrics;collect_stats;disk_io": 10,
    "main;log_metrics;write_to_disk;buffer_flush": 35,
    "main;log_metrics;write_to_disk;fsync": 20,
    "main;log_metrics;aggregate;compute_p99": 15,
    "main;log_metrics;aggregate;compute_mean": 8,
    "main;cleanup;close_connections;tcp_shutdown": 25,
    "main;cleanup;close_connections;release_pool": 15,
    "main;process_request;authenticate;verify_token;decode_jwt": 35,
    "main;process_request;authenticate;verify_token;check_expiry": 20,
    "main;process_request;authenticate;verify_token;validate_sig": 12,
    "main;process_request;authenticate;check_permissions;load_acl": 22,
    "main;process_request;authenticate;check_permissions;match_role": 14,
    "main;process_request;handle_route;query_database;build_sql": 50,
    "main;process_request;handle_route;query_database;execute": 120,
    "main;process_request;handle_route;query_database;fetch_rows": 25,
    "main;process_request;handle_route;serialize_response;to_json": 70,
    "main;process_request;handle_route;serialize_response;validate_schema": 15,
    "main;process_request;handle_route;compress;gzip_encode": 30,
    "main;process_request;handle_route;compress;set_headers": 8,
    "main;log_metrics;collect_stats;cpu_usage;read_proc": 25,
    "main;log_metrics;collect_stats;cpu_usage;calc_percent": 12,
    "main;process_request;handle_route;query_database;execute;prepare_stmt": 40,
    "main;process_request;handle_route;query_database;execute;send_query": 55,
    "main;process_request;handle_route;query_database;execute;parse_result": 20,
    "main;process_request;handle_route;serialize_response;to_json;encode_fields": 40,
    "main;process_request;handle_route;serialize_response;to_json;format_dates": 20,
    "main;process_request;authenticate;verify_token;decode_jwt;base64_decode": 18,
    "main;process_request;authenticate;verify_token;decode_jwt;parse_claims": 12,
    "main;process_request;handle_route;query_database;execute;send_query;tcp_write": 30,
    "main;process_request;handle_route;query_database;execute;send_query;await_ack": 20,
}

df = pd.DataFrame({STACK: list(stacks), SAMPLES: list(stacks.values())})
df[FUNCTION] = df[STACK].str.split(";").str[-1]

# Plot
df = df.dropna(subset=[STACK, SAMPLES]).reset_index(drop=True)
df[DEPTH] = df[STACK].str.count(";")
root = df.loc[df[DEPTH] == 0, STACK].iloc[0]
total_samples = int(df.loc[df[STACK] == root, SAMPLES].iloc[0])
samples_of = dict(zip(df[STACK], df[SAMPLES], strict=True))

# Lay out x-positions: each child sits inside its parent's span, siblings adjacent
# (alphabetical by function name; the left-to-right order carries no meaning).
positions = {root: (0, total_samples)}
cursors = {root: 0}
for stack_path in df.sort_values([DEPTH, FUNCTION], kind="stable")[STACK]:
    if stack_path == root:
        continue
    parent = stack_path.rsplit(";", 1)[0]
    if parent not in positions:
        continue
    positions[stack_path] = (cursors.get(parent, positions[parent][0]), samples_of[stack_path])
    cursors[parent] = positions[stack_path][0] + samples_of[stack_path]
    cursors[stack_path] = positions[stack_path][0]

max_depth = int(df[DEPTH].max())
n_rows = max_depth + 1

# Build a 2D grid as the heatmap substrate. Every bar edge snaps to one shared column
# boundary, so adjacent bars share cell edges with no antialiased seam. Empty regions
# stay NaN + masked.
RES = N_COLS / total_samples  # heatmap columns per sample

grid = np.full((n_rows, N_COLS), np.nan)
for stack_path, (x_pos, width) in positions.items():
    depth = stack_path.count(";")
    func_name = stack_path.split(";")[-1]
    grid[depth, round(x_pos * RES) : round((x_pos + width) * RES)] = color_for(func_name)

# Flip rows so depth 0 (root) renders at the bottom of the heatmap.
grid_display = grid[::-1]
mask = np.isnan(grid_display)

# Canvas — figsize × dpi → 3200 × 1800 px. No bbox_inches="tight" on save.
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

sns.heatmap(
    grid_display,
    ax=ax,
    cmap=flame_cmap,
    mask=mask,
    cbar=False,
    linewidths=0,
    xticklabels=False,
    yticklabels=False,
    vmin=0.0,
    vmax=1.0,
    rasterized=True,
)

# In-bar function-name labels. Bars below 0.045 fraction skip labels — at 400px
# web preview their truncated 5pt text was borderline and didn't add value.
for stack_path, (x_pos, width) in positions.items():
    fraction = width / total_samples
    if fraction <= 0.045:
        continue

    func_name = stack_path.split(";")[-1]
    pct = fraction * 100
    label = f"{func_name} ({pct:.0f}%)" if fraction > 0.07 else func_name

    # 8 pt where the whole label fits its bar; otherwise the smaller size that keeps the words.
    if len(label) * 0.0109 <= fraction:
        fs = 8
    else:
        fs = 7 if fraction > 0.09 else 6
    share_per_char = {8: 0.0109, 7: 0.0095, 6: 0.008}[fs]
    max_chars = max(3, int(fraction / share_per_char))
    if len(label) > max_chars:
        label = label[: max(3, max_chars - 1)] + "…"

    depth = stack_path.count(";")
    r, g, b = flame_cmap(color_for(func_name))[:3]
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    # Bar fills are theme-invariant, so the label color follows the fill, not the theme.
    text_color = "#1A1A17" if luminance > 0.40 else "#FAF8F1"

    ax.text(
        (x_pos + width / 2) * RES,
        (max_depth - depth) + 0.5,
        label,
        ha="center",
        va="center",
        fontsize=fs,
        fontweight="semibold" if fraction > 0.12 else "regular",
        color=text_color,
        clip_on=True,
        zorder=5,
    )

# Axes
ax.set_xlabel(SAMPLES, fontsize=10)
ax.set_ylabel(DEPTH, fontsize=10)
ax.set_title("flamegraph-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=10)
ax.tick_params(axis="both", labelsize=8, length=0)

ax.set_yticks([i + 0.5 for i in range(n_rows)])
ax.set_yticklabels([f"D{d}" for d in range(max_depth, -1, -1)])

xtick_positions = [
    t for t in MaxNLocator(nbins=5, steps=[1, 2, 4, 5, 10]).tick_values(0, total_samples) if t <= total_samples
]
ax.set_xticks([t * RES for t in xtick_positions])
ax.set_xticklabels([str(int(t)) for t in xtick_positions])

# Heatmap forces all spines on; remove top & right per default style.
sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Subtle vertical guides only — horizontal grid would fight the stacked bars.
ax.xaxis.grid(True, alpha=0.12, linewidth=0.5, color=INK)
ax.yaxis.grid(False)
ax.set_axisbelow(False)

# Pad margins via subplots_adjust — tight_layout/bbox_inches='tight' would
# shave the canvas off-target and fail the post-render size gate.
fig.subplots_adjust(left=0.06, right=0.985, top=0.92, bottom=0.11)

# Page-colored separators: outline every frame in the page color, so each edge between two
# neighbors (siblings and depth rows) becomes one line of about 4 px in the 3200 px picture.
# Narrow frames get a thinner line (at most a fifth of their width) so none vanishes.
PX_TO_PT = 72 / fig.dpi
ax_width_px = ax.get_window_extent().width
for stack_path, (x_pos, width) in positions.items():
    row = max_depth - stack_path.count(";")
    width_px = width * RES * ax_width_px / N_COLS
    ax.add_patch(
        Rectangle(
            (x_pos * RES, row),
            width * RES,
            1,
            fill=False,
            edgecolor=PAGE_BG,
            linewidth=min(4, 0.2 * width_px) * PX_TO_PT,
            joinstyle="miter",
            zorder=3,
        )
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
