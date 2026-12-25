""" anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_equal,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_label,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: brand green belongs to the moving observer's tilted axes alone
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TILTED = IMPRINT_PALETTE[0]
LIGHT_COLOR = IMPRINT_PALETTE[3]  # ochre light lines, apart from both pairs of axes

# Constants
BETA = 0.5  # speed of the moving observer as a fraction of c, along +x
WORLDLINE = "worldline"  # the spec's kind for one point of a moving object's path
EVENT = "event"  # the spec's kind for a single point

# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
POSITION = "Position x (light-years)"  # role: x
TIME = "Time ct (light-years)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("spacetime.csv")
path_ct = np.linspace(-4.0, 9.0, 14)
worldlines = {
    "Courier probe (moving)": BETA * path_ct,
    "Mission server (at rest)": np.zeros_like(path_ct),
    "Backup node (at rest)": np.full_like(path_ct, -3.5),
}
rows = [
    {OBJECT: name, KIND: WORLDLINE, STEP: i + 1, POSITION: x, TIME: ct}
    for name, xs in worldlines.items()
    for i, (x, ct) in enumerate(zip(xs, path_ct, strict=True))
]
events = [("Clock sync A", -1.0, 3.5), ("Clock sync B", 4.0, 6.0), ("Log write", 1.0, 5.0)]
rows += [{OBJECT: name, KIND: EVENT, STEP: 1, POSITION: x, TIME: ct} for name, x, ct in events]
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
gamma = 1 / np.sqrt(1 - BETA**2)
df["x_prime"] = gamma * (df[POSITION] - BETA * df[TIME])
df["ct_prime"] = gamma * (df[TIME] - BETA * df[POSITION])

# One square window around every point and the origin, equal on both axes
span = np.nanmax(np.abs(df[[POSITION, TIME]].to_numpy()))
lo = min(np.nanmin(df[[POSITION, TIME]].to_numpy()), 0) - 0.08 * span
hi = max(np.nanmax(df[[POSITION, TIME]].to_numpy()), 0) + 0.08 * span
size = hi - lo
tol = 1e-9 * size  # "on an axis" up to rounding

# Light cone fills: future and past in one neutral tint, elsewhere unfilled
left_end = max(lo, -hi)  # where x = -ct leaves the window at the top or the left
right_end = min(hi, -lo)  # where x = -ct leaves the window at the bottom or the right
cone = pd.DataFrame(
    {
        "x": [0, hi, left_end, left_end, 0, lo, right_end, right_end],
        "y": [0, hi, hi, -left_end, 0, lo, lo, -right_end],
        "region": ["future"] * 4 + ["past"] * 4,
    }
)
light_lines = pd.DataFrame(
    {"x": [lo, left_end], "y": [lo, -left_end], "xend": [hi, right_end], "yend": [hi, -right_end]}
)

# Tilted axes through the origin: ct' is x = beta*ct, x' is ct = beta*x
tilted_axes = pd.DataFrame(
    {"x": [BETA * lo, lo], "y": [lo, BETA * lo], "xend": [BETA * hi, hi], "yend": [hi, BETA * hi]}
)

# Ticks on the tilted axes at a round 1-2-5 step: one primed unit spans gamma*sqrt(1+beta^2) on the page
raw_step = size / 24
magnitude = 10 ** np.floor(np.log10(raw_step))
step = magnitude * min(m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
k = np.arange(np.ceil(lo / gamma / step), np.floor(hi / gamma / step) + 1)
k = k[k != 0]
upright_breaks = np.arange(np.ceil(lo / (2 * step)), np.floor(hi / (2 * step)) + 1) * 2 * step
tick_half = 0.012 * size
norm = np.sqrt(1 + BETA**2)
tick_text = [f"{v:g}" for v in k * step]
ct_ticks = pd.DataFrame({"k": k, "value": tick_text, "x": gamma * BETA * k * step, "y": gamma * k * step})
x_ticks = pd.DataFrame({"k": k, "value": tick_text, "x": gamma * k * step, "y": gamma * BETA * k * step})
ct_ticks = ct_ticks[(ct_ticks["y"] >= lo) & (ct_ticks["y"] <= hi)]
x_ticks = x_ticks[(x_ticks["x"] >= lo) & (x_ticks["x"] <= hi)]
ct_tick_segs = ct_ticks.assign(
    xs=ct_ticks["x"] - tick_half / norm,
    ys=ct_ticks["y"] + tick_half * BETA / norm,
    xe=ct_ticks["x"] + tick_half / norm,
    ye=ct_ticks["y"] - tick_half * BETA / norm,
)
x_tick_segs = x_ticks.assign(
    xs=x_ticks["x"] - tick_half * BETA / norm,
    ys=x_ticks["y"] + tick_half / norm,
    xe=x_ticks["x"] + tick_half * BETA / norm,
    ye=x_ticks["y"] - tick_half / norm,
)
label_gap = 0.035 * size
ct_tick_labels = ct_ticks[(ct_ticks["k"] % 2 == 0) & (ct_ticks["k"] > 0)].assign(
    lx=lambda d: d["x"] + label_gap / norm, ly=lambda d: d["y"] - label_gap * BETA / norm
)
x_tick_labels = x_ticks[(x_ticks["k"] % 2 == 0) & (x_ticks["k"] > 0)].assign(
    lx=lambda d: d["x"] + label_gap * BETA / norm, ly=lambda d: d["y"] - label_gap / norm
)

# Worldlines and events; the worldline along the ct' axis is the moving observer
paths = df[(df[KIND] == WORLDLINE) & df[OBJECT].notna()]
path_names = paths[OBJECT].unique().tolist()
paths = paths.sort_values(STEP, kind="stable")
event_rows = df[df[KIND] == EVENT].copy()
on_ct_prime = paths.groupby(OBJECT, sort=False)["x_prime"].apply(lambda s: np.nanmax(np.abs(s)) < tol)
others = iter(IMPRINT_PALETTE[1:3] + IMPRINT_PALETTE[4:])
path_colors = {name: TILTED if on_ct_prime[name] else next(others) for name in path_names}

# Events simultaneous for the moving observer share ct'; draw that line through them
ct_prime_rounded = event_rows["ct_prime"].round(6)
shared = ct_prime_rounded[ct_prime_rounded.duplicated(keep=False)].unique()
simultaneity = pd.DataFrame({"c": shared / gamma})
simultaneity = simultaneity.assign(x=lo, y=BETA * lo + simultaneity["c"], xend=hi, yend=BETA * hi + simultaneity["c"])

# Dashed projections for the events off every axis and off the simultaneity line
off_axes = (
    (event_rows[POSITION].abs() > tol)
    & (event_rows[TIME].abs() > tol)
    & (event_rows["x_prime"].abs() > tol)
    & (event_rows["ct_prime"].abs() > tol)
    & ~ct_prime_rounded.isin(shared)
)
projected = event_rows[off_axes]
proj_ct = projected.assign(xend=gamma * BETA * projected["ct_prime"], yend=gamma * projected["ct_prime"])
proj_x = projected.assign(xend=gamma * projected["x_prime"], yend=gamma * BETA * projected["x_prime"])
projections = pd.concat([proj_ct, proj_x])

# Each event gets a letter beside it, on the side away from the ct' axis; a key box in the
# empty lower-right corner gives its coordinates for both observers
event_rows["tag"] = [chr(65 + i) for i in range(len(event_rows))]
left_side = event_rows[POSITION] < BETA * event_rows[TIME]
event_rows["lx"] = event_rows[POSITION] + np.where(left_side, -1, 1) * 0.03 * size
event_rows["hjust"] = np.where(left_side, "right", "left")
event_key = "\n".join(
    f"{tag}  {name}\n     (x, ct) = ({x:g}, {ct:g})\n     (x′, ct′) = ({xp:.2f}, {ctp:.2f})"
    for tag, name, x, ct, xp, ctp in zip(
        event_rows["tag"],
        event_rows[OBJECT],
        event_rows[POSITION],
        event_rows[TIME],
        event_rows["x_prime"],
        event_rows["ct_prime"],
        strict=True,
    )
)
for value in shared:
    names = " and ".join(event_rows.loc[ct_prime_rounded == value, "tag"])
    event_key += f"\n{names} share ct′ = {value:.2f}\n     (dash-dot line)"

title = "line-spacetime-minkowski · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_polygon(aes("x", "y", group="region"), data=cone, fill=INK, alpha=0.07)
    + geom_hline(yintercept=0, color=INK, size=0.6)
    + geom_vline(xintercept=0, color=INK, size=0.6)
    + geom_segment(aes("x", "y", xend="xend", yend="yend"), data=light_lines, color=LIGHT_COLOR, size=1.1)
    + geom_segment(aes("x", "y", xend="xend", yend="yend"), data=tilted_axes, color=TILTED, size=0.8)
    + geom_segment(aes("xs", "ys", xend="xe", yend="ye"), data=ct_tick_segs, color=TILTED, size=0.8)
    + geom_segment(aes("xs", "ys", xend="xe", yend="ye"), data=x_tick_segs, color=TILTED, size=0.8)
    + geom_text(aes("lx", "ly", label="value"), data=ct_tick_labels, color=TILTED, size=7, ha="left", va="center")
    + geom_text(aes("lx", "ly", label="value"), data=x_tick_labels, color=TILTED, size=7, ha="center", va="top")
    + geom_segment(
        aes("x", "y", xend="xend", yend="yend"), data=simultaneity, color=TILTED, size=0.7, linetype="dashdot"
    )
    + geom_segment(
        aes(POSITION, TIME, xend="xend", yend="yend"), data=projections, color=TILTED, size=0.7, linetype="dashed"
    )
    + geom_path(aes(POSITION, TIME, color=OBJECT, group=OBJECT), data=paths, size=2.2, lineend="round")
    + geom_point(aes(POSITION, TIME), data=event_rows, color=INK, fill=PAGE_BG, size=3.6, stroke=1.2, shape="o")
    + [
        geom_text(
            aes("lx", TIME, label="tag"),
            data=event_rows[event_rows["hjust"] == side],
            color=INK,
            size=10,
            fontweight="bold",
            ha=side,
            va="center",
        )
        for side in ("left", "right")
    ]
    + geom_label(
        aes("x", "y", label="text"),
        data=pd.DataFrame({"x": [hi - 0.3 * size], "y": [lo + 0.02 * size], "text": [event_key]}),
        color=INK,
        fill=ELEVATED_BG,
        size=7,
        label_size=0.4,
        boxcolor=INK_SOFT,
        label_padding=0.5,
        ha="left",
        va="bottom",
    )
    # Region names, the light line name, the tilted axis names and the speed
    + annotate("text", x=lo * 0.45, y=hi * 0.92, label="FUTURE", color=INK_SOFT, size=10, fontweight="bold")
    + annotate("text", x=-lo * 0.4, y=lo * 0.82, label="PAST", color=INK_SOFT, size=10, fontweight="bold")
    + annotate("text", x=hi * 0.72, y=hi * 0.1, label="ELSEWHERE", color=INK_SOFT, size=10, fontweight="bold")
    + annotate(
        "text",
        x=hi * 0.4 - 0.02 * size,
        y=hi * 0.4 + 0.02 * size,
        label="light  x = ct",
        angle=45,
        color=LIGHT_COLOR,
        size=8,
        fontweight="bold",
    )
    + annotate("text", x=hi - 0.01 * size, y=BETA * hi + 0.035 * size, label="x′", color=TILTED, size=12, ha="right")
    + annotate(
        "text", x=BETA * hi + 0.07 * size, y=hi - 0.01 * size, label="ct′", color=TILTED, size=12, ha="left", va="top"
    )
    + annotate(
        "text",
        x=BETA * hi + 0.07 * size,
        y=hi - 0.06 * size,
        label=f"v = {BETA:g}c",
        color=TILTED,
        size=9,
        ha="left",
        fontweight="bold",
    )
    + scale_color_manual(values=path_colors, limits=path_names)
    + scale_x_continuous(limits=(lo, hi), expand=(0, 0), breaks=upright_breaks)
    + scale_y_continuous(limits=(lo, hi), expand=(0, 0), breaks=upright_breaks)
    + coord_equal()
    + labs(title=title, x=POSITION, y=TIME)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=12, weight="medium"),
        legend_position="bottom",
        legend_title=element_blank(),
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_key_width=26,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
