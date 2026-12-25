"""anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, SingleIntervalTicker, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 belongs to the moving observer, position 4 to the light lines
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
OBSERVER_COLOR = IMPRINT_PALETTE[0]
LIGHT_COLOR = IMPRINT_PALETTE[3]
OTHER_COLORS = [c for c in IMPRINT_PALETTE if c not in (OBSERVER_COLOR, LIGHT_COLOR)]

# Constants
BETA = 0.6  # speed of the moving observer, v / c
GAMMA = 1 / np.sqrt(1 - BETA**2)
WORLDLINE, EVENT = "worldline", "event"  # the two values of the kind column

# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
POSITION = "Position x (light-years)"  # role: x
TIME = "Time ct (light-years)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("freight_run.csv")
span_ct = np.linspace(-3, 9, 13)
worldlines = [
    ("Cargo freighter", BETA * span_ct, span_ct),
    ("Trade hub", np.zeros_like(span_ct), span_ct),
    ("Outpost market", np.full_like(span_ct, 6.0), span_ct),
]
events = [("Bulk order placed", 2.0, 4.0), ("Price signal A", -2.0, 1.0), ("Price signal B", 6.0, 5.8)]
rows = [
    {OBJECT: name, KIND: WORLDLINE, STEP: i + 1, POSITION: x, TIME: ct}
    for name, xs, cts in worldlines
    for i, (x, ct) in enumerate(zip(xs, cts, strict=True))
]
rows += [{OBJECT: name, KIND: EVENT, STEP: 1, POSITION: x, TIME: ct} for name, x, ct in events]
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
df["x_prime"] = GAMMA * (df[POSITION] - BETA * df[TIME])
df["ct_prime"] = GAMMA * (df[TIME] - BETA * df[POSITION])

# Square view with equal scales, the origin inside it with room on every side
x_lo, x_hi = min(np.nanmin(df[POSITION]), 0), max(np.nanmax(df[POSITION]), 0)
t_lo, t_hi = min(np.nanmin(df[TIME]), 0), max(np.nanmax(df[TIME]), 0)
half = max(x_hi - x_lo, t_hi - t_lo) * 0.56
x_mid, t_mid = (x_lo + x_hi) / 2, (t_lo + t_hi) / 2
x_range = (x_mid - half, x_mid + half)
t_range = (t_mid - half, t_mid + half)
reach = 4 * half + abs(x_mid) + abs(t_mid)  # long enough to cross the whole view

title = "Interstellar Freight Run · line-spacetime-minkowski · python · bokeh · anyplot.ai"
p = figure(
    width=2400,
    height=2400,
    title=title,
    x_axis_label=POSITION,
    y_axis_label=TIME,
    x_range=Range1d(*x_range),
    y_range=Range1d(*t_range),
    toolbar_location=None,
    min_border_left=200,
    min_border_right=70,
    min_border_top=130,
    min_border_bottom=140,
)

# Light cone: future and past in one neutral tint, elsewhere unfilled
p.patch([0, reach, -reach], [0, reach, reach], fill_color=INK, fill_alpha=0.06, line_alpha=0)
p.patch([0, reach, -reach], [0, -reach, -reach], fill_color=INK, fill_alpha=0.06, line_alpha=0)
p.line([-reach, reach], [-reach, reach], line_color=LIGHT_COLOR, line_width=5)
p.line([-reach, reach], [reach, -reach], line_color=LIGHT_COLOR, line_width=5)

# Upright axes through the origin in the neutral ink
p.add_layout(Span(location=0, dimension="height", line_color=INK, line_width=3, level="underlay"))
p.add_layout(Span(location=0, dimension="width", line_color=INK, line_width=3, level="underlay"))

# Tilted axes of the moving observer: ct' is x = beta*ct, x' is ct = beta*x
p.line([-BETA * reach, BETA * reach], [-reach, reach], line_color=OBSERVER_COLOR, line_width=3)
p.line([-reach, reach], [-BETA * reach, BETA * reach], line_color=OBSERVER_COLOR, line_width=3)

# Tilted-axis ticks: one primed unit is sqrt((1+b^2)/(1-b^2)) times longer on the page
tick_len = 0.06 * half
magnitude = 10 ** np.floor(np.log10(half / 7))
# One round 1-2-5 step, shared by the upright and the tilted axes (2 for the sample)
tick_step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= half / 7)
for k in np.arange(np.floor(-2 * half / tick_step), np.ceil(2 * half / tick_step) + 1) * tick_step:
    if np.isclose(k, 0):
        continue
    for ux, ut, nx, nt, dx, dt in (
        (GAMMA * k, GAMMA * BETA * k, -BETA, 1, 0, -38),  # on the x' axis
        (GAMMA * BETA * k, GAMMA * k, 1, -BETA, 40, 0),  # on the ct' axis
    ):
        if x_range[0] < ux < x_range[1] and t_range[0] < ut < t_range[1]:
            norm = np.hypot(nx, nt)
            p.line(
                [ux - tick_len * nx / norm / 2, ux + tick_len * nx / norm / 2],
                [ut - tick_len * nt / norm / 2, ut + tick_len * nt / norm / 2],
                line_color=OBSERVER_COLOR,
                line_width=3,
            )
            p.add_layout(
                Label(
                    x=ux,
                    y=ut,
                    text=f"{k:g}",
                    x_offset=dx,
                    y_offset=dt,
                    text_align="center",
                    text_baseline="middle",
                    text_color=OBSERVER_COLOR,
                    text_font_size="24pt",
                    text_font_style="bold",
                )
            )

# Axis names at the positive ends
axis_t_top = t_range[1] - 0.06 * half
axis_x_end = x_range[1] - 0.06 * half
for x, y, text, color, align, dx, dy, baseline in (
    (BETA * axis_t_top, axis_t_top, "ct′", OBSERVER_COLOR, "left", 16, 12, "bottom"),
    # x' is named under its axis, leaving the space above it to the event labels
    (axis_x_end, BETA * axis_x_end, "x′", OBSERVER_COLOR, "right", -10, -44, "top"),
    (0, axis_t_top, "ct", INK, "left", 16, 12, "bottom"),
    (axis_x_end, 0, "x", INK, "right", -10, 12, "bottom"),
):
    p.add_layout(
        Label(
            x=x,
            y=y,
            text=text,
            x_offset=dx,
            y_offset=dy,
            text_baseline=baseline,
            text_align=align,
            text_color=color,
            text_font_size="44pt",
            text_font_style="bold italic",
        )
    )

# Worldlines: thicker than the axes; the one on the ct' axis takes the observer color
worldline_rows = df[df[KIND] == WORLDLINE].sort_values([OBJECT, STEP])
other = iter(OTHER_COLORS)
object_color = {}
for name, path in worldline_rows.groupby(OBJECT, sort=False):
    on_ct_prime = np.allclose(path[POSITION], BETA * path[TIME])
    color = OBSERVER_COLOR if on_ct_prime else next(other)
    object_color[name] = color
    p.line(path[POSITION], path[TIME], line_color=color, line_width=9)
    end = path.iloc[-1]
    label = f"{name} (v = {BETA:g}c)" if on_ct_prime else f"{name} (at rest)"
    angle = np.arctan2(*np.diff(path[[TIME, POSITION]].to_numpy()[-2:], axis=0)[0])
    p.add_layout(
        Label(
            x=end[POSITION],
            y=end[TIME],
            text=label,
            angle=angle,
            x_offset=-(60 if on_ct_prime else 24) * np.sin(angle),  # clear of the tilted-axis ticks
            y_offset=(60 if on_ct_prime else 24) * np.cos(angle),
            text_align="right",
            text_baseline="bottom",
            text_color=color,
            text_font_size="30pt",
            text_font_style="bold",
        )
    )

# Light lines, named once along x = -ct in the upper left
p.add_layout(
    Label(
        x=x_range[0] + 0.08 * half,
        y=-(x_range[0] + 0.08 * half),
        text="light, x = ±ct",
        angle=-np.pi / 4,
        x_offset=10,
        y_offset=10,
        text_align="left",
        text_baseline="bottom",
        text_color=LIGHT_COLOR,
        text_font_size="30pt",
        text_font_style="bold",
    )
)

# Regions of the light cone
half_past = min(-t_range[0], half)
for x, y, text, align in (
    (-0.3 * half, 0.75 * min(t_range[1], half), "FUTURE", "center"),
    # PAST sits on the side of the ct axis away from the tilted ct' axis, which leans the other way below 0
    (np.sign(BETA) * 0.5 * 0.75 * half_past, 0.75 * -half_past, "PAST", "center"),
    (x_range[1] - 0.05 * half, 0.3 * half, "ELSEWHERE", "right"),
):
    p.add_layout(
        Label(
            x=x,
            y=y,
            text=text,
            text_align=align,
            text_baseline="middle",
            text_color=INK_MUTED,
            text_font_size="34pt",
            text_font_style="bold",
        )
    )

# Events with dashed projections onto the tilted axes and coordinates for both observers
event_rows = df[df[KIND] == EVENT]
for _, ev in event_rows.iterrows():
    x0, t0, xp, tp = ev[POSITION], ev[TIME], ev["x_prime"], ev["ct_prime"]
    off_axes = not (np.isclose(x0, 0) or np.isclose(t0, 0) or np.isclose(xp, 0) or np.isclose(tp, 0))
    if off_axes:
        p.line([x0, GAMMA * BETA * tp], [t0, GAMMA * tp], line_color=OBSERVER_COLOR, line_width=3, line_dash=[18, 12])
        p.line([x0, GAMMA * xp], [t0, GAMMA * BETA * xp], line_color=OBSERVER_COLOR, line_width=3, line_dash=[18, 12])
    object_color[ev[OBJECT]] = next(other)

# Events simultaneous for the moving observer share one line parallel to the x' axis
for tp, group in event_rows.groupby(event_rows["ct_prime"].round(6)):
    if len(group) > 1:
        p.line(
            [-reach, reach],
            [BETA * -reach + tp / GAMMA, BETA * reach + tp / GAMMA],
            line_color=OBSERVER_COLOR,
            line_width=2,
            line_alpha=0.8,
        )
        p.add_layout(
            Label(
                # Under the right end of the line, past the last event and clear of the light lines
                x=x_range[1] - 0.03 * half,
                y=BETA * (x_range[1] - 0.03 * half) + tp / GAMMA,
                text=f"simultaneous, ct′ = {tp:g}",
                angle=np.arctan(BETA),
                x_offset=-12 * np.sin(np.arctan(BETA)),  # perpendicular, above the line
                y_offset=12 * np.cos(np.arctan(BETA)),
                text_align="right",
                text_baseline="bottom",
                text_color=OBSERVER_COLOR,
                text_font_size="24pt",
                text_font_style="bold",
            )
        )

events_source = ColumnDataSource(
    event_rows.assign(color=[object_color[n] for n in event_rows[OBJECT]]).rename(
        columns={"x_prime": "xp", "ct_prime": "tp"}
    )
)
event_glyphs = p.scatter(
    x=POSITION, y=TIME, source=events_source, size=38, fill_color="color", line_color=INK, line_width=3
)
for _, ev in event_rows.iterrows():
    # Labels without boxes: straight above the point and ending at it for an event left of the
    # ct' axis; for an event right of the axis, beside it under the simultaneity line and
    # above the x' axis
    right = ev[POSITION] >= BETA * ev[TIME]
    p.add_layout(
        Label(
            x=ev[POSITION],
            y=ev[TIME],
            text=(
                f"{ev[OBJECT]}\n(x, ct) = ({ev[POSITION]:g}, {ev[TIME]:g})\n"
                f"(x′, ct′) = ({ev['x_prime']:.2f}, {ev['ct_prime']:.2f})"
            ),
            x_offset=16 if right else 6,
            y_offset=-22 if right else 34,
            text_align="left" if right else "right",
            text_baseline="top" if right else "bottom",
            text_color=INK,
            text_font_size="20pt",
        )
    )
p.add_tools(
    HoverTool(
        renderers=[event_glyphs],
        tooltips=[
            (OBJECT, f"@{{{OBJECT}}}"),
            ("x, ct", f"@{{{POSITION}}}{{0.00}}, @{{{TIME}}}{{0.00}}"),
            ("x′, ct′", "@xp{0.00}, @tp{0.00}"),
        ],
    )
)

# Style
p.title.text_font_size = f"{max(34, round(50 * 67 / len(title)))}pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
for axis in (p.xaxis, p.yaxis):
    axis.ticker = SingleIntervalTicker(interval=tick_step)
    axis.axis_label_text_font_size = "42pt"
    axis.major_label_text_font_size = "34pt"
    axis.axis_label_text_color = INK
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = INK_SOFT
    axis.minor_tick_line_color = None
    axis.axis_label_text_font_style = "normal"
for grid in (p.xgrid, p.ygrid):
    grid.grid_line_color = INK
    grid.grid_line_alpha = 0.08

# Save
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 2400, 2400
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
