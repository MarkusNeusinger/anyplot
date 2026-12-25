"""anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from scipy.interpolate import BSpline


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BUNDLING = 0.85  # 0 = straight lines, 1 = curves pass exactly through the hierarchy points
GROUP_RADIUS = 0.55  # radius of the group control points (leaves sit on the unit circle)
ARC_RADIUS = 1.05  # group arcs lie just outside the leaf dots
LABEL_RADIUS = 1.1  # leaf names start beyond the arcs
GAP_SLOTS = 1.6  # empty leaf slots left between neighbouring groups


def bspline_curve(points, samples=80):
    """Clamped B-spline through control points, cubic where there are enough of them."""
    degree = min(3, len(points) - 1)
    knots = np.concatenate([np.zeros(degree), np.linspace(0, 1, len(points) - degree + 1), np.ones(degree)])
    return BSpline(knots, points, degree)(np.linspace(0, 1, samples))


# Columns: set these to your table's column names
SOURCE = "Calling module"  # role: source
SOURCE_GROUP = "Calling package"  # role: source_group
TARGET = "Called module"  # role: target
TARGET_GROUP = "Called package"  # role: target_group
WEIGHT = "Calls per request"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("module_calls.csv")
np.random.seed(42)
packages = {
    "core": [
        "json_parser",
        "config_loader",
        "event_bus",
        "scheduler",
        "plugin_host",
        "task_queue",
        "cache_layer",
        "worker_pool",
        "lifecycle",
    ],
    "api": [
        "rest_router",
        "graphql_schema",
        "rate_limiter",
        "auth_middleware",
        "webhook_sender",
        "pagination",
        "error_mapper",
        "openapi_spec",
    ],
    "storage": [
        "sql_adapter",
        "blob_store",
        "migrations",
        "index_builder",
        "query_planner",
        "backup_agent",
        "conn_pool",
    ],
    "auth": [
        "token_issuer",
        "session_store",
        "password_hash",
        "oauth_client",
        "role_checker",
        "audit_trail",
        "mfa_verifier",
    ],
    "display": [
        "cart_view",
        "dashboard",
        "chart_widget",
        "form_renderer",
        "theme_engine",
        "i18n_strings",
        "nav_menu",
        "toast_notifier",
    ],
    "analytics": [
        "metrics_sink",
        "funnel_report",
        "ab_tester",
        "usage_tracker",
        "export_csv",
        "anomaly_alert",
        "cohort_builder",
    ],
    "utils": ["log_writer", "retry_policy", "date_helpers", "string_utils", "http_client", "feature_flags", "uuid_gen"],
}
# Relative call intensity between packages (row calls column)
affinity = np.array(
    [
        [3.0, 0.3, 2.0, 0.4, 0.2, 0.6, 3.0],
        [3.0, 1.5, 1.2, 3.0, 0.2, 0.8, 2.0],
        [1.5, 0.1, 2.0, 0.2, 0.1, 0.2, 2.0],
        [0.8, 0.2, 2.5, 1.5, 0.1, 0.4, 1.8],
        [0.6, 3.5, 0.2, 0.8, 1.8, 0.6, 1.2],
        [1.0, 0.4, 2.2, 0.2, 0.1, 1.5, 1.5],
        [0.4, 0.1, 0.1, 0.1, 0.1, 0.1, 0.8],
    ]
)
names = list(packages)
module_package = [(m, p) for p in names for m in packages[p]]
pair_prob = np.array(
    [[affinity[names.index(ps), names.index(pt)] for _, pt in module_package] for _, ps in module_package]
)
np.fill_diagonal(pair_prob, 0)
picked = np.random.choice(pair_prob.size, size=190, replace=False, p=(pair_prob / pair_prob.sum()).ravel())
src_idx, tgt_idx = np.unravel_index(np.sort(picked), pair_prob.shape)
df = pd.DataFrame(
    {
        SOURCE: [module_package[i][0] for i in src_idx],
        SOURCE_GROUP: [module_package[i][1] for i in src_idx],
        TARGET: [module_package[i][0] for i in tgt_idx],
        TARGET_GROUP: [module_package[i][1] for i in tgt_idx],
        WEIGHT: np.random.choice([1, 1, 1, 2, 2, 3], size=len(src_idx)),
    }
)
# The heaviest call paths join modules that plausibly call each other all the time
heavy_calls = [
    ("query_planner", "sql_adapter", 5),
    ("sql_adapter", "conn_pool", 5),
    ("rest_router", "auth_middleware", 5),
    ("auth_middleware", "token_issuer", 4),
    ("token_issuer", "session_store", 4),
    ("dashboard", "chart_widget", 5),
    ("cart_view", "rest_router", 5),
    ("form_renderer", "rest_router", 4),
    ("metrics_sink", "log_writer", 4),
    ("config_loader", "json_parser", 5),
    ("scheduler", "task_queue", 5),
    ("worker_pool", "task_queue", 4),
    ("rest_router", "rate_limiter", 4),
    ("export_csv", "string_utils", 4),
]
heavy = pd.DataFrame(heavy_calls, columns=[SOURCE, TARGET, WEIGHT])
heavy[SOURCE_GROUP] = heavy[SOURCE].map(dict(module_package))
heavy[TARGET_GROUP] = heavy[TARGET].map(dict(module_package))
is_heavy = pd.MultiIndex.from_frame(df[[SOURCE, TARGET]]).isin(pd.MultiIndex.from_frame(heavy[[SOURCE, TARGET]]))
df = pd.concat([df[~is_heavy], heavy[df.columns]], ignore_index=True)

# Plot: reads only df and the constants above
links = df.dropna(subset=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP])
leaf_group = (
    pd.concat(
        [
            links[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
            links[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
        ]
    )
    .drop_duplicates("leaf")
    .reset_index(drop=True)
)
groups = list(pd.unique(leaf_group["group"]))
group_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}
leaf_of = dict(
    zip(leaf_group["leaf"], leaf_group["group"], strict=True)
)  # each leaf keeps the first group it appears with
leaf_group["group_rank"] = leaf_group["group"].map({g: i for i, g in enumerate(groups)})
leaf_group = leaf_group.sort_values(["group_rank", "leaf"], kind="stable").reset_index(drop=True)

# Angles: one slot per leaf, plus a gap before every group
slot = np.arange(len(leaf_group)) + GAP_SLOTS * leaf_group["group_rank"].to_numpy()
total_slots = len(leaf_group) + GAP_SLOTS * len(groups)
leaf_angle = dict(zip(leaf_group["leaf"], 2 * np.pi * (slot + (GAP_SLOTS + 1) / 2) / total_slots, strict=True))
group_angle = {
    g: np.angle(np.exp(1j * np.array([leaf_angle[leaf] for leaf in rows["leaf"]])).mean())
    for g, rows in leaf_group.groupby("group", sort=False)
}

# Bundled curves: control points leaf → group → (center → group) → leaf, straightened by BUNDLING
segments, link_colors = [], []
for src, tgt in zip(links[SOURCE], links[TARGET], strict=True):
    src_group, tgt_group = leaf_of[src], leaf_of[tgt]
    link_colors.append(group_color[src_group])
    a0, a1 = leaf_angle[src], leaf_angle[tgt]
    g0, g1 = group_angle[src_group], group_angle[tgt_group]
    path = [(np.cos(a0), np.sin(a0)), (GROUP_RADIUS * np.cos(g0), GROUP_RADIUS * np.sin(g0))]
    if src_group != tgt_group:
        path += [(0.0, 0.0), (GROUP_RADIUS * np.cos(g1), GROUP_RADIUS * np.sin(g1))]
    path.append((np.cos(a1), np.sin(a1)))
    path = np.array(path)
    straight = path[0] + np.linspace(0, 1, len(path))[:, None] * (path[-1] - path[0])
    segments.append(bspline_curve(BUNDLING * path + (1 - BUNDLING) * straight))

weights = links[WEIGHT].to_numpy(dtype=float)
w_min, w_max = np.nanmin(weights), np.nanmax(weights)
w_span = w_max - w_min if w_max > w_min else 1.0
widths = np.where(np.isnan(weights), 0.5, 0.5 + 2.0 * (weights - w_min) / w_span)
order = np.argsort(np.nan_to_num(weights, nan=w_min))  # strong links drawn on top

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.add_collection(
    LineCollection(
        [segments[i] for i in order],
        colors=[link_colors[i] for i in order],
        linewidths=widths[order],
        alpha=0.42,
        capstyle="round",
        zorder=2,
    )
)

# Leaves on the circle, names outside following the radius
angles = np.array([leaf_angle[leaf] for leaf in leaf_group["leaf"]])
ax.scatter(
    np.cos(angles),
    np.sin(angles),
    s=26,
    color=[group_color[g] for g in leaf_group["group"]],
    edgecolors=PAGE_BG,
    linewidths=0.6,
    zorder=3,
)
for leaf, angle in zip(leaf_group["leaf"], angles, strict=True):
    deg = np.degrees(angle) % 360
    flip = 90 < deg < 270
    ax.text(
        LABEL_RADIUS * np.cos(angle),
        LABEL_RADIUS * np.sin(angle),
        leaf,
        rotation=deg + 180 if flip else deg,
        rotation_mode="anchor",
        ha="right" if flip else "left",
        va="center",
        fontsize=7.5,
        color=INK_SOFT,
    )

# Group arcs just outside the leaves, between dots and names, named in the legend
for g, rows in leaf_group.groupby("group", sort=False):
    span = np.unwrap(np.array([leaf_angle[leaf] for leaf in rows["leaf"]]))
    arc = np.linspace(span.min() - 0.02, span.max() + 0.02, 40)
    ax.plot(
        ARC_RADIUS * np.cos(arc), ARC_RADIUS * np.sin(arc), color=group_color[g], linewidth=3.2, solid_capstyle="round"
    )

handles = [Line2D([], [], color=group_color[g], linewidth=3.2, label=g) for g in groups]
leg = fig.legend(
    handles=handles,
    title=SOURCE_GROUP,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.955),
    ncol=len(groups),
    handlelength=1.6,
    columnspacing=1.4,
    fontsize=8,
    title_fontsize=8,
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

width_handles = [
    Line2D([], [], color=INK_SOFT, linewidth=0.5 + 2.0 * (w - w_min) / w_span, label=f"{w:g}")
    for w in np.unique(np.linspace(w_min, w_max, 3).round())
]
wleg = fig.legend(
    handles=width_handles,
    title=WEIGHT,
    loc="lower right",
    bbox_to_anchor=(0.985, 0.015),
    fontsize=8,
    title_fontsize=8,
    frameon=True,
)
wleg.get_frame().set_facecolor(ELEVATED_BG)
wleg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(wleg.get_texts(), color=INK_SOFT)
wleg.get_title().set_color(INK)

# Style
title = "Module Calls by Package · edge-bundling-hierarchical · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=4)
ax.set_xlim(-1.75, 1.75)
ax.set_ylim(-1.63, 1.87)  # a little headroom for the group legend under the title
ax.set_aspect("equal")
ax.axis("off")
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.95)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
