""" anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 90/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.12)" if THEME == "light" else "rgba(240,239,232,0.12)"

# Imprint palette: position 1 (brand green) belongs to the moving observer alone
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
OBSERVER = IMPRINT_PALETTE[0]
LIGHT = IMPRINT_PALETTE[3]  # ochre light lines, a hue of their own
EVENT = IMPRINT_PALETTE[4]
OTHER_WORLDLINES = [IMPRINT_PALETTE[2], IMPRINT_PALETTE[1], IMPRINT_PALETTE[5], IMPRINT_PALETTE[6]]

# Constants
NAME_SHIFT_X, NAME_SHIFT_CT = 0.24, 0.035  # offset of the moving worldline name from its head, as window fractions
LEADER_FROM = 0.27  # where the leader leaves the readout block, as a fraction of the window
BETA = 0.6  # speed of the moving observer (the probe) as a fraction of c
GAMMA = 1 / np.sqrt(1 - BETA**2)
WORLDLINE, EVENT_KIND = "worldline", "event"  # the two values of the kind column

# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
X = "Position x (light-years)"  # role: x
CT = "Time ct (light-years)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("spacetime.csv")
# A spore-carrying probe, Kestrel, leaves Earth at 0.6 c for the exoplanet Verdant 5.8 light-years away
arrival = 5.8 / BETA
df = pd.DataFrame(
    {
        OBJECT: ["Earth", "Earth", "Verdant", "Verdant", "Kestrel probe", "Kestrel probe"]
        + ["Flare A", "Flare B", "Flash C"],
        KIND: [WORLDLINE] * 6 + [EVENT_KIND] * 3,
        STEP: [1, 2, 1, 2, 1, 2, 1, 1, 1],
        X: [0.0, 0.0, 5.8, 5.8, 0.0, 5.8, -5.0, 7.0, 2.0],
        CT: [-3.0, 10.0, -3.0, 10.0, 0.0, arrival, -0.6, 6.6, 7.5],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values([OBJECT, STEP], kind="stable")
df["x_prime"] = GAMMA * (df[X] - BETA * df[CT])
df["ct_prime"] = GAMMA * (df[CT] - BETA * df[X])

# Square window with equal scales around the data, the origin always inside
lo = np.array([min(df[X].min(), 0.0), min(df[CT].min(), 0.0)])
hi = np.array([max(df[X].max(), 0.0), max(df[CT].max(), 0.0)])
span = (hi - lo).max() * 1.08 + 1.0
centre = (lo + hi) / 2
x_min, ct_min = centre - span / 2
x_max, ct_max = centre + span / 2

# One round tick step (1, 2 or 5 times a power of ten) giving about eight ticks per axis
raw_step = span / 8
magnitude = 10 ** np.floor(np.log10(raw_step))
tick_step = magnitude * min([1, 2, 5, 10], key=lambda m: abs(np.log(m * magnitude / raw_step)))


def edge_point(dx, dct, reach=1.0):
    """Point where the ray from the origin along (dx, dct) leaves the window, scaled by reach."""
    limits = [
        (x_max if dx > 0 else x_min) / dx if dx else np.inf,
        (ct_max if dct > 0 else ct_min) / dct if dct else np.inf,
    ]
    t = min(limits) * reach
    return (dx * t, dct * t)


series = []  # (title, points, colour, label colour, options)

# Future and past light cones, one neutral tint; their outline is not drawn
a, b = max(x_min, -ct_max), min(x_max, ct_max)
c, d = max(x_min, ct_min), min(x_max, -ct_min)
cone_opts = {"fill": True, "show_dots": False, "stroke_style": {"width": "0.01"}}
series.append(("Future", [(0, 0), (b, b), (b, ct_max), (a, ct_max), (a, -a), (0, 0)], INK_MUTED, INK, cone_opts))
series.append(("Past", [(0, 0), (d, -d), (d, ct_min), (c, ct_min), (c, c), (0, 0)], INK_MUTED, INK, cone_opts))

# Region names, placed by fractions of the window
series.append(
    (
        "Regions",
        [
            {"value": (x_min + span * 0.1, ct_max - span * 0.3), "label": "FUTURE"},
            {"value": (-span * 0.12, ct_min + span * 0.04), "label": "PAST"},
            {"value": (x_min + span * 0.01, ct_min + span * 0.42), "label": "ELSEWHERE"},
            {"value": (x_max - span * 0.17, ct_min + span * 0.2), "label": "ELSEWHERE"},
        ],
        INK_MUTED,
        INK_SOFT,
        {"stroke": False, "dots_size": 0},
    )
)

# Light lines x = ct and x = -ct, named once on the second
HIDDEN = {"r": 0}  # a vertex that carries no dot
light_opts = {"stroke_style": {"width": 5}, "dots_size": 0}
series.append(("Light line x = ct", [edge_point(-1, -1), edge_point(1, 1)], LIGHT, LIGHT, light_opts))
series.append(("Light line x = -ct", [edge_point(1, -1), edge_point(-1, 1)], LIGHT, LIGHT, light_opts))
# pygal prints a label down-right of its vertex, which is along this line; a vertex to its right clears it
name_x, name_ct = edge_point(-1, 1, 0.8)
series.append(
    (
        "Light line name",
        [{"value": (name_x + span * 0.03, name_ct), "label": "light line  x = −ct"}],
        LIGHT,
        LIGHT,
        {"stroke": False, "dots_size": 0},
    )
)

# Upright axes x and ct through the origin, in the neutral ink
series.append(("x axis", [(x_min, 0), (x_max, 0)], INK, INK, {"stroke_style": {"width": 3}, "show_dots": False}))
series.append(("ct axis", [(0, ct_min), (0, ct_max)], INK, INK, {"stroke_style": {"width": 3}, "show_dots": False}))

# Tilted axes of the moving observer: ct' is x = beta*ct, x' is ct = beta*x; ticks every tick_step primed units
x_axis_far = edge_point(1, BETA)
ct_axis_far = edge_point(BETA, 1)
x_ticks = np.arange(tick_step, 0.85 * x_axis_far[0] / GAMMA, tick_step)
ct_ticks = np.arange(tick_step, 0.85 * ct_axis_far[1] / GAMMA, tick_step)
series.append(
    (
        "x' axis",
        [{"value": edge_point(-1, -BETA), "node": HIDDEN}]
        + [{"value": (GAMMA * t, GAMMA * BETA * t), "label": f"{t:g}"} for t in x_ticks]
        + [{"value": edge_point(1, BETA, 0.93), "label": "x′", "node": HIDDEN}, {"value": x_axis_far, "node": HIDDEN}],
        OBSERVER,
        OBSERVER,
        {"stroke_style": {"width": 3}, "dots_size": 7},
    )
)
series.append(
    (
        "ct' axis",
        [{"value": edge_point(-BETA, -1), "node": HIDDEN}]
        + [{"value": (GAMMA * BETA * t, GAMMA * t)} for t in ct_ticks]
        + [
            {"value": edge_point(BETA, 1, 0.93), "label": f"ct′   v = {BETA:g}c", "node": HIDDEN},
            {"value": ct_axis_far, "node": HIDDEN},
        ],
        OBSERVER,
        OBSERVER,
        {"stroke_style": {"width": 3}, "dots_size": 7},
    )
)
# The ct' tick numbers go left of their dots, away from the light line x = ct that runs close on the right
series.append(
    (
        "ct' ticks",
        [{"value": (GAMMA * BETA * t - span * 0.06, GAMMA * t + span * 0.028), "label": f"{t:g}"} for t in ct_ticks],
        OBSERVER,
        OBSERVER,
        {"stroke": False, "dots_size": 0},
    )
)

# Worldlines in step order; one moving at beta from the origin runs on the ct' axis and stays green
worldlines = df[df[KIND] == WORLDLINE]
others = iter(OTHER_WORLDLINES)
for name, path in worldlines.groupby(OBJECT, sort=False):
    on_ct_prime = np.allclose(path[X], BETA * path[CT])
    colour = OBSERVER if on_ct_prime else next(others)
    points = list(zip(path[X], path[CT], strict=True))
    at_rest = np.allclose(path[X], path[X].iloc[0])
    if at_rest:  # objects at rest are named at their foot
        points[0] = {"value": points[0], "label": name}
    series.append((name, points, colour, colour, {"stroke_style": {"width": 12}, "dots_size": 0}))
    if not at_rest:  # a moving one is named left of its head, above the dashed projection that ends near it
        head_x, head_ct = points[-1]
        series.append(
            (
                f"{name} name",
                [{"value": (head_x - span * NAME_SHIFT_X, head_ct + span * NAME_SHIFT_CT), "label": name}],
                colour,
                colour,
                {"stroke": False, "dots_size": 0},
            )
        )

# Events: simultaneous ones for the moving observer share one line parallel to the x' axis
events = df[df[KIND] == EVENT_KIND].copy()
events["same_time"] = events["ct_prime"].round(6)
for ct_p, group in events.groupby("same_time", sort=False):
    if len(group) > 1:
        offset = ct_p / GAMMA  # the line ct = beta*x + ct'/gamma
        ends = [(x_min, BETA * x_min + offset), (x_max, BETA * x_max + offset)]
        ends = [p for p in ends if ct_min <= p[1] <= ct_max] or ends
        series.append(
            (
                f"Simultaneous for the probe, ct' = {ct_p:.1f}",
                [
                    ends[0],
                    {
                        "value": (x_min + span * 0.02, BETA * (x_min + span * 0.02) + offset),
                        "label": f"ct′ = {ct_p:.1f}",
                        "node": HIDDEN,
                    },
                    ends[-1],
                ],
                OBSERVER,
                OBSERVER,
                {"stroke_style": {"width": 3}, "dots_size": 0},
            )
        )

# The latest event off every axis is projected onto the tilted axes and labelled for both observers
off_axes = events[
    (events[X].abs() > 1e-9)
    & (events[CT].abs() > 1e-9)
    & (events["x_prime"].abs() > 1e-9)
    & (events["ct_prime"].abs() > 1e-9)
]
if len(off_axes):
    focus = off_axes.loc[off_axes[CT].idxmax()]
    on_x_prime = (GAMMA * focus["x_prime"], GAMMA * BETA * focus["x_prime"])
    on_ct_prime = (GAMMA * BETA * focus["ct_prime"], GAMMA * focus["ct_prime"])
    leader_opts = {"stroke_style": {"width": 2}, "show_dots": False}
    dashed = {"stroke_style": {"width": 4, "dasharray": "22, 14"}, "show_dots": False}
    series.append(("to x' axis", [(focus[X], focus[CT]), on_x_prime], OBSERVER, OBSERVER, dashed))
    series.append(("to ct' axis", [(focus[X], focus[CT]), on_ct_prime], OBSERVER, OBSERVER, dashed))
    # A thin neutral leader joins the readout block to the event it describes
    leader_start = (x_min + span * LEADER_FROM, focus[CT])
    series.append(("Leader", [leader_start, (focus[X], focus[CT])], INK_MUTED, INK_MUTED, leader_opts))
    series.append(
        (
            "Coordinates",
            [
                {"value": (x_min + span * 0.01, focus[CT] + span * 0.04 * (1 - i)), "label": text}
                for i, text in enumerate(
                    [
                        f"{focus[OBJECT]}",
                        f"(x, ct) = ({focus[X]:.1f}, {focus[CT]:.1f})",
                        f"(x′, ct′) = ({focus['x_prime']:.1f}, {focus['ct_prime']:.1f})",
                    ]
                )
            ],
            INK,
            INK,
            {"stroke": False, "dots_size": 0},
        )
    )

series.append(
    (
        "Events",
        [
            {"value": (row[X], row[CT]), "label": row[OBJECT], "node": {"style": "fill-opacity: 1"}}
            for _, row in events.iterrows()
        ],
        EVENT,
        INK,
        {"stroke": False, "dots_size": 16},
    )
)

# Style
title = "line-spacetime-minkowski · python · pygal · anyplot.ai"
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=RULE,
    major_guide_stroke_color=RULE,
    colors=tuple(s[2] for s in series),
    value_colors=tuple(s[3] for s in series),
    opacity=0.13,
    opacity_hover=0.2,
    stroke_opacity=1,
    stroke_opacity_hover=1,
    title_font_size=round(66 * min(1.0, 67 / len(title))),
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    tooltip_font_size=40,
    stroke_width="inherit",  # lets each series' stroke_style width reach its line
    stroke_width_hover="inherit",
)

ticks = np.arange(np.ceil(x_min / tick_step) * tick_step, x_max + 1e-9, tick_step)
ct_ticks_upright = np.arange(np.ceil(ct_min / tick_step) * tick_step, ct_max + 1e-9, tick_step)
chart = pygal.XY(
    width=2400,
    height=2400,
    style=style,
    title=title,
    x_title=X,
    y_title=CT,
    show_legend=False,
    print_labels=True,
    stroke_style={"width": 3},
    xrange=(x_min, x_max),
    range=(ct_min, ct_max),
    x_labels=ticks.tolist(),
    y_labels=ct_ticks_upright.tolist(),
    x_value_formatter=lambda v: f"{v:g}",
    value_formatter=lambda v: f"{v:g}",
    show_x_guides=True,
    show_y_guides=True,
    include_x_axis=False,
    margin_left=40,
    margin_right=127,  # evens out the y-axis labels and title, so the plot area is square
    margin_top=40,
    margin_bottom=40,
    spacing=30,
)
for name, points, _, _, options in series:
    chart.add(
        name,
        points,
        fill=options.get("fill", False),
        stroke=options.get("stroke", True),
        show_dots=options.get("show_dots", True),
        dots_size=options.get("dots_size", 0),
        stroke_style=options.get("stroke_style"),
        formatter=lambda p: f"x = {p[0]:.2f}, ct = {p[1]:.2f}",
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
