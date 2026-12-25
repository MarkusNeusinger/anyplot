""" anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_path,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    geom_vline,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: position 1 (brand green) is reserved for the moving observer's frame
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
OBSERVER = IMPRINT_PALETTE[0]
LIGHT_COLOR = IMPRINT_PALETTE[1]

# Constants
BETA = 0.6  # speed of the moving observer, v / c
WORLDLINE = "worldline"  # the spec's kind for one point of a moving object's path
EVENT = "event"  # the spec's kind for a single event

# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
POSITION = "Position x (light-years)"  # role: x
TIME = "Time ct (light-years)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("spacetime.csv")
df = pd.DataFrame(
    {
        OBJECT: [
            "Earth seed bank",
            "Earth seed bank",
            "Orchard colony",
            "Orchard colony",
            "Seed freighter",
            "Seed freighter",
            "Seed bank flare",
            "Harvest flare",
        ],
        KIND: [WORLDLINE] * 6 + [EVENT] * 2,
        STEP: [1, 2, 1, 2, 1, 2, 1, 1],
        POSITION: [0.0, 0.0, 6.0, 6.0, 0.0, 6.0, 0.0, 6.0],
        TIME: [-3.5, 11.0, -3.5, 11.0, 0.0, 10.0, 2.8, 6.4],
    }
)

# Plot: Lorentz transformation of every point for the moving observer
gamma = 1 / np.sqrt(1 - BETA**2)
df["x_prime"] = gamma * (df[POSITION] - BETA * df[TIME])
df["ct_prime"] = gamma * (df[TIME] - BETA * df[POSITION])

# Square window with equal scales, origin inside and room on every side
pad = 0.06 * (max(df[POSITION].max(), df[TIME].max(), 0.0) - min(df[POSITION].min(), df[TIME].min(), 0.0))
x_min, x_max = min(df[POSITION].min(), 0.0) - pad, max(df[POSITION].max(), 0.0) + pad
ct_min, ct_max = min(df[TIME].min(), 0.0) - pad, max(df[TIME].max(), 0.0) + pad
span = max(x_max - x_min, ct_max - ct_min)
x_min, x_max = (x_min + x_max - span) / 2, (x_min + x_max + span) / 2
ct_min, ct_max = (ct_min + ct_max - span) / 2, (ct_min + ct_max + span) / 2

# Light cone: future and past filled in one neutral tint, light lines x = ±ct edge to edge
future = pd.DataFrame({"x": [max(x_min, -ct_max), 0.0, min(x_max, ct_max)]})
future["ymin"], future["ymax"] = future["x"].abs(), ct_max
past = pd.DataFrame({"x": [max(x_min, ct_min), 0.0, min(x_max, -ct_min)]})
past["ymin"], past["ymax"] = ct_min, -past["x"].abs()
reach_pos = (max(x_min, ct_min), min(x_max, ct_max))
reach_neg = (max(x_min, -ct_max), min(x_max, -ct_min))
light_lines = pd.DataFrame(
    {
        "x": [reach_pos[0], reach_neg[0]],
        "y": [reach_pos[0], -reach_neg[0]],
        "xend": [reach_pos[1], reach_neg[1]],
        "yend": [reach_pos[1], -reach_neg[1]],
    }
)

# Tilted axes: ct' is the line x = β·ct, x' is the line ct = β·x, both across the window
ct_axis_t = (max(ct_min, x_min / BETA), min(ct_max, x_max / BETA))
x_axis_t = (max(x_min, ct_min / BETA), min(x_max, ct_max / BETA))
tilted_axes = pd.DataFrame(
    {
        "x": [BETA * ct_axis_t[0], x_axis_t[0]],
        "y": [ct_axis_t[0], BETA * x_axis_t[0]],
        "xend": [BETA * ct_axis_t[1], x_axis_t[1]],
        "yend": [ct_axis_t[1], BETA * x_axis_t[1]],
        "name": ["ct′", "x′"],
    }
)

u = span / 40  # one offset unit for labels, in data units

# Ticks on the tilted axes: one unit of x' or ct' sits γ·√(1+β²) page units from the origin
raw_step = span / 18
magnitude = 10 ** np.floor(np.log10(raw_step))
step = magnitude * min(m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
units = step * np.arange(1, int(np.floor(min(ct_axis_t[1], x_axis_t[1]) / (gamma * step))) + 1)
unit_labels = [f"{v:g}" for v in units]
ticks = pd.concat(
    [
        # ct' labels sit below-left of their ticks, clear of the light line x = ct and the simultaneity line
        pd.DataFrame(
            {"x": gamma * BETA * units, "y": gamma * units, "label": unit_labels, "hjust": 1.0, "dx": -0.85 * u}
        ),
        pd.DataFrame({"x": gamma * units, "y": gamma * BETA * units, "label": unit_labels, "hjust": 0.5, "dx": 0.0}),
    ]
)
ticks["ly"] = ticks["y"] - np.where(ticks["dx"] == 0, 1.1 * u, 0.6 * u)
ticks["lx"] = ticks["x"] + ticks["dx"]

# Worldlines: the one along the ct' axis is the moving observer, drawn in the tilted-axes color
worldlines = df[df[KIND] == WORLDLINE].sort_values([OBJECT, STEP], kind="stable")
on_ct_prime = worldlines.groupby(OBJECT, sort=False)["x_prime"].apply(
    lambda s: bool(np.allclose(s, 0, atol=1e-9 * span))
)
others = [name for name in worldlines[OBJECT].dropna().unique() if not on_ct_prime[name]]
line_colors = {name: IMPRINT_PALETTE[i + 2] for i, name in enumerate(others)}
line_colors.update(dict.fromkeys(on_ct_prime[on_ct_prime].index, OBSERVER))
line_labels = worldlines.groupby(OBJECT, sort=False).tail(1).copy()
line_labels["color"] = line_labels[OBJECT].map(line_colors)

# Events: coordinates for both observers, dashed leads parallel to the tilted axes
events = df[df[KIND] == EVENT].copy()
events["label"] = [
    f"{name}\n(x, ct) = ({x:g}, {ct:g})\n(x′, ct′) = ({xp:.2f}, {ctp:.2f})".replace("-", "−")
    for name, x, ct, xp, ctp in zip(
        events[OBJECT], events[POSITION], events[TIME], events["x_prime"], events["ct_prime"], strict=True
    )
]
# Labels of events at or left of the origin go above-left (clear of the light line x = −ct), the others right
left = events[POSITION] <= 0
events["hjust"] = np.where(left, 1.0, 0.0)
# Right-hand events: label unboxed below the x′ axis, right of the event's worldline, joined by a leader
events["lx"] = events[POSITION] + np.where(left, -0.5 * u, 2.2 * u)
events["ly"] = np.where(left, events[TIME] + 2.6 * u, BETA * events[POSITION] + BETA * 2.2 * u - 3.5 * u)
events["vjust"] = np.where(left, 0.0, 1.0)
event_leaders = events[~left].assign(xend=lambda d: d["lx"] - 0.2 * u, yend=lambda d: d["ly"] + 0.3 * u)
leads = pd.concat(
    [
        pd.DataFrame(
            {
                "x": events[POSITION],
                "y": events[TIME],
                "xend": gamma * BETA * events["ct_prime"],
                "yend": gamma * events["ct_prime"],
            }
        ),
        pd.DataFrame(
            {
                "x": events[POSITION],
                "y": events[TIME],
                "xend": gamma * events["x_prime"],
                "yend": gamma * BETA * events["x_prime"],
            }
        ),
    ]
)

# Lines of simultaneity for the moving observer: events that share one ct'
shared = events.groupby(events["ct_prime"].round(6), sort=False)[OBJECT].count()
simultaneous = pd.DataFrame({"ct_prime": shared[shared > 1].index.to_numpy(dtype=float)})
simultaneous["x"], simultaneous["xend"] = x_min, x_max
simultaneous["y"] = BETA * x_min + simultaneous["ct_prime"] / gamma
simultaneous["yend"] = BETA * x_max + simultaneous["ct_prime"] / gamma
simultaneous["label"] = [f"same ct′ = {c:.2f}" for c in simultaneous["ct_prime"]]

# Region and axis labels placed in data units derived from the window
region_labels = pd.DataFrame(
    {
        "x": [x_min + 0.2 * span, 0.11 * span, x_min + 0.08 * span, x_max - 0.12 * span],
        "y": [ct_max - 0.18 * span, ct_min + 0.05 * span, -0.055 * span, -0.10 * span],
        "label": ["Future", "Past", "Elsewhere", "Elsewhere"],
    }
)
end_ct = tilted_axes.iloc[0]
end_x = tilted_axes.iloc[1]
title = f"Seed Freighter at {BETA:g}c · line-spacetime-minkowski · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

plot = (
    ggplot()
    + geom_ribbon(
        aes(x="x", ymin="ymin", ymax="ymax"), data=future, fill=INK_MUTED, alpha=0.16, size=0, tooltips="none"
    )
    + geom_ribbon(aes(x="x", ymin="ymin", ymax="ymax"), data=past, fill=INK_MUTED, alpha=0.16, size=0, tooltips="none")
    + geom_hline(yintercept=0, color=INK, size=0.8, tooltips="none")
    + geom_vline(xintercept=0, color=INK, size=0.8, tooltips="none")
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=light_lines, color=LIGHT_COLOR, size=1.3, tooltips="none"
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=tilted_axes, color=OBSERVER, size=0.8, tooltips="none"
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=simultaneous,
        color=OBSERVER,
        size=0.7,
        alpha=0.7,
        tooltips="none",
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=leads,
        color=OBSERVER,
        size=0.9,
        linetype="dashed",
        tooltips="none",
    )
)
# Hover names an event with both coordinate pairs and a worldline by its name; helper layers stay silent
coordinate_tips = (
    layer_tooltips()
    .title(f"@{{{OBJECT}}}")
    .line(f"(x, ct) = (@{{{POSITION}}}, @{{{TIME}}})")
    .line("(x′, ct′) = (@x_prime, @ct_prime)")
    .format("@x_prime", ".2f")
    .format("@ct_prime", ".2f")
)
name_tip = layer_tooltips().line(f"@{{{OBJECT}}}")
for name, line in worldlines.groupby(OBJECT, sort=False):
    plot += geom_path(aes(x=POSITION, y=TIME), data=line, color=line_colors[name], size=2.6, tooltips=name_tip)
plot = (
    plot
    + geom_text(
        aes(x=POSITION, y=TIME, label=OBJECT, color="color"),
        data=line_labels,
        hjust=1,
        vjust=0,
        nudge_x=-0.75 * u,
        nudge_y=0.5 * u,
        size=6,
        fontface="bold",
    )
    + geom_point(
        aes(x=POSITION, y=TIME), data=events, color=INK, fill=INK, size=5.5, shape=21, tooltips=coordinate_tips
    )
    + geom_segment(
        aes(x=POSITION, y=TIME, xend="xend", yend="yend"),
        data=event_leaders,
        color=INK_MUTED,
        size=0.4,
        tooltips="none",
    )
    + geom_text(aes(x="lx", y="ly", label="label", hjust="hjust", vjust="vjust"), data=events[~left], color=INK, size=5)
    + geom_text(aes(x="lx", y="ly", label="label", hjust="hjust", vjust="vjust"), data=events[left], color=INK, size=5)
    + geom_point(
        aes(x="x", y="y"), data=ticks, color=OBSERVER, fill=PAGE_BG, size=3.2, stroke=1.2, shape=21, tooltips="none"
    )
    + geom_text(aes(x="lx", y="ly", label="label", hjust="hjust"), data=ticks, color=OBSERVER, size=5)
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=simultaneous,
        color=OBSERVER,
        size=5,
        hjust=0,
        angle=np.degrees(np.arctan(BETA)),
        nudge_x=0.5 * u,
        nudge_y=1.6 * u,
    )
    + geom_text(aes(x="x", y="y", label="label"), data=region_labels, color=INK_SOFT, size=7, fontface="italic")
    + geom_text(
        x=end_ct["xend"] + 0.75 * u,
        y=end_ct["yend"] - 1.2 * u,
        label="ct′",
        color=OBSERVER,
        size=8,
        fontface="bold",
        hjust=0,
    )
    + geom_text(
        x=end_x["xend"] - 0.75 * u, y=end_x["yend"] + 1.1 * u, label="x′", color=OBSERVER, size=8, fontface="bold"
    )
    + geom_text(
        x=end_ct["xend"] + 0.75 * u, y=end_ct["yend"] - 3.4 * u, label=f"v = {BETA:g}c", color=OBSERVER, size=6, hjust=0
    )
    + geom_text(
        x=0.55 * reach_neg[1] + 0.75 * u,
        y=-0.55 * reach_neg[1] + 0.75 * u,
        label="light  x = −ct",
        color=LIGHT_COLOR,
        size=5.5,
        angle=-45,
    )
    + geom_text(
        x=reach_pos[1] - 0.15 * span - 0.75 * u,
        y=reach_pos[1] - 0.15 * span + 0.75 * u,
        label="light  x = ct",
        color=LIGHT_COLOR,
        size=5.5,
        angle=45,
    )
    + scale_color_identity()
    + coord_fixed(ratio=1, xlim=[x_min, x_max], ylim=[ct_min, ct_max])
    + scale_x_continuous(name=POSITION, expand=[0, 0])
    + scale_y_continuous(name=TIME, expand=[0, 0])
    + labs(title=title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_position="none",
    )
)

plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
