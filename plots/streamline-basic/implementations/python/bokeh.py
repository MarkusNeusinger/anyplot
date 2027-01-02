""" anyplot.ai
streamline-basic: Basic Streamline Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from scipy.integrate import solve_ivp
from scipy.interpolate import RegularGridInterpolator
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (lines and arrowheads sit on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
X = "X position (m)"  # role: x
Y = "Y position (m)"  # role: y
U = "Horizontal velocity (m/s)"  # role: u
V = "Vertical velocity (m/s)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
grid = np.linspace(-3, 3, 40)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), U: -gy.ravel(), V: gx.ravel()})  # vortex: u = -y, v = x

# Plot: reads only df and the constants above
field = df.dropna(subset=[X, Y])  # a row without a position cannot sit on the grid
u_table = field.pivot_table(index=Y, columns=X, values=U, dropna=False)
v_table = field.pivot_table(index=Y, columns=X, values=V, dropna=False).reindex_like(u_table)
xs_grid = u_table.columns.to_numpy(dtype=float)
ys_grid = u_table.index.to_numpy(dtype=float)
u_grid = u_table.to_numpy()
v_grid = v_table.to_numpy()
speed_grid = np.hypot(u_grid, v_grid)
SPEED = "Flow speed (m/s)"

u_interp = RegularGridInterpolator((ys_grid, xs_grid), u_grid, bounds_error=False, fill_value=np.nan)
v_interp = RegularGridInterpolator((ys_grid, xs_grid), v_grid, bounds_error=False, fill_value=np.nan)
speed_interp = RegularGridInterpolator((ys_grid, xs_grid), speed_grid, bounds_error=False, fill_value=np.nan)

x_lo, x_hi = xs_grid.min(), xs_grid.max()
y_lo, y_hi = ys_grid.min(), ys_grid.max()
span = min(x_hi - x_lo, y_hi - y_lo)
step = span / 120  # integration step
min_gap = span / 18  # a seed closer than this to an existing line would only retrace it


def flow(_t, state):
    """Unit flow direction at a point (zero where the field is undefined or at rest), so time is arc length."""
    u = u_interp([[state[1], state[0]]])[0]
    v = v_interp([[state[1], state[0]]])[0]
    norm = np.hypot(u, v)
    return [0.0, 0.0] if np.isnan(norm) or norm < 1e-9 else [u / norm, v / norm]


def leave_domain(_t, state):
    """Positive inside the domain, crossing zero at its edge."""
    return min(state[0] - x_lo, x_hi - state[0], state[1] - y_lo, y_hi - state[1])


leave_domain.terminal = True


# Seeds on a coarse grid spanning the whole domain; skip seeds already covered by a traced line
seed_x = np.linspace(x_lo * 0.85, x_hi * 0.85, 9)
seed_y = np.linspace(y_lo * 0.85, y_hi * 0.85, 9)
lines = []
covered = np.empty((0, 2))
for sy in seed_y:
    for sx in seed_x:
        if len(covered) and np.min(np.hypot(covered[:, 0] - sx, covered[:, 1] - sy)) < min_gap:
            continue

        def closed_orbit(_t, state, sx=sx, sy=sy):
            """Crosses zero from above when the line comes back to its seed, ending a closed loop."""
            return np.hypot(state[0] - sx, state[1] - sy) - step

        closed_orbit.terminal = True
        closed_orbit.direction = -1
        halves = {}
        for sign in (1, -1):
            sol = solve_ivp(
                lambda t, state, sign=sign: np.multiply(sign, flow(t, state)),
                (0, 5 * span),  # longer than any closed loop inside the domain
                [sx, sy],
                method="RK45",
                max_step=step,
                events=(leave_domain, closed_orbit),
            )
            halves[sign] = sol.y.T
            if len(sol.t_events[1]):  # a closed loop is already whole: tracing back would repeat it
                halves[-sign] = halves[sign][:1]
                halves[sign] = np.vstack([halves[sign], halves[sign][:1]])  # join the loop
                break
        path = np.vstack([halves[-1][::-1], halves[1][1:]])
        path = path[np.r_[True, np.hypot(*np.diff(path, axis=0).T) > 1e-9]]  # event points repeat the last step
        if len(path) < 10:
            continue
        speeds = speed_interp(path[:, ::-1])
        lines.append({"xs": path[:, 0], "ys": path[:, 1], "speed": float(np.nanmean(speeds))})
        covered = np.vstack([covered, path])

# Color: mean line speed through the Imprint sequential ramp for marks
mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=0, high=float(np.nanmax(speed_grid)))
line_speeds = np.array([ln["speed"] for ln in lines])
colors = [IMPRINT_SEQ256[int(np.clip(s / mapper.high * 255, 0, 255))] for s in line_speeds]

# Direction arrow at the middle of each line, pointing with the flow
arrow_len = span / 38
tips_x, tips_y = [], []
for ln in lines:
    mid = len(ln["xs"]) // 2
    d = np.array([ln["xs"][mid + 1] - ln["xs"][mid - 1], ln["ys"][mid + 1] - ln["ys"][mid - 1]])
    d /= np.hypot(*d)
    tip = np.array([ln["xs"][mid], ln["ys"][mid]]) + d * arrow_len / 2
    normal = np.array([-d[1], d[0]])
    base = tip - d * arrow_len
    tips_x.append([tip[0], (base + normal * arrow_len * 0.45)[0], (base - normal * arrow_len * 0.45)[0]])
    tips_y.append([tip[1], (base + normal * arrow_len * 0.45)[1], (base - normal * arrow_len * 0.45)[1]])

# Figure: square canvas, equal data scales so circular flow stays circular
p = figure(
    width=2400,
    height=2400,
    title="streamline-basic · python · bokeh · anyplot.ai",
    x_axis_label=X,
    y_axis_label=Y,
    x_range=(x_lo - span * 0.03, x_hi + span * 0.03),
    y_range=(y_lo - span * 0.03, y_hi + span * 0.03),
    match_aspect=True,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Style
p.title.text_font_size = "44pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "38pt"
p.yaxis.axis_label_text_font_size = "38pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "30pt"
p.yaxis.major_label_text_font_size = "30pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10
p.outline_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

line_source = ColumnDataSource(
    {
        "xs": [ln["xs"] for ln in lines],
        "ys": [ln["ys"] for ln in lines],
        "color": colors,
        SPEED: [round(s, 3) for s in line_speeds],
    }
)
lines_glyph = p.multi_line("xs", "ys", source=line_source, line_color="color", line_width=7, line_alpha=1)
arrow_source = ColumnDataSource({"xs": tips_x, "ys": tips_y, "color": colors})
p.patches("xs", "ys", source=arrow_source, fill_color="color", line_color="color", line_width=1, line_alpha=1)

p.add_tools(HoverTool(renderers=[lines_glyph], tooltips=[(SPEED, f"@{{{SPEED}}}")]))

colorbar = ColorBar(
    color_mapper=mapper,
    title=SPEED,
    title_text_font_size="30pt",
    title_text_color=INK,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    major_tick_line_color=INK_SOFT,
    bar_line_color=INK_SOFT,
    width=50,
    padding=20,
    title_standoff=20,
)
p.add_layout(colorbar, "right")

# Save HTML + PNG via headless Chrome
output_file(f"plot-{THEME}.html")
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
