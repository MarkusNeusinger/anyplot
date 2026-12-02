""" anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from math import cos, pi, sin
from pathlib import Path


# Remove this script's directory from sys.path so "bokeh" resolves to the
# installed package, not this file itself (which is also named bokeh.py).
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.dirname(os.path.abspath(__file__))]

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Output directory: same folder as this script, regardless of cwd
OUT_DIR = Path(__file__).parent

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per top-level category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LEVEL_1 = "Department"  # role: level_1
LEVEL_2 = "Team"  # role: level_2
LEVEL_3 = "Project"  # role: level_3
VALUE = "Budget (thousand USD)"  # role: value
SHORT = "Department (short)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Organizational budget breakdown (Department -> Team -> Project)
df = pd.DataFrame(
    {
        LEVEL_1: ["Engineering"] * 5 + ["Marketing"] * 4 + ["Sales"] * 3 + ["Operations"] * 3,
        LEVEL_2: ["Backend"] * 2
        + ["Frontend"] * 2
        + ["DevOps"]
        + ["Digital"] * 2
        + ["Content"] * 2
        + ["Enterprise"] * 2
        + ["SMB"]
        + ["Support"] * 2
        + ["HR"],
        LEVEL_3: ["API Platform", "Database", "Web App", "Mobile", "Infrastructure"]
        + ["Social Media", "SEO", "Blog", "Video"]
        + ["EMEA", "APAC", "Direct Sales"]
        + ["Tier 1", "Tier 2", "Recruiting"],
        VALUE: [120, 80, 100, 60, 50, 45, 35, 30, 40, 70, 55, 45, 40, 25, 30],
        SHORT: ["Eng."] * 5 + ["Mktg"] * 4 + ["Sales"] * 3 + ["Ops"] * 3,
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[VALUE, LEVEL_1, LEVEL_2, LEVEL_3])
# Keep each department's teams and each team's projects together, in the data's order
df = df.assign(
    dept_rank=pd.factorize(df[LEVEL_1])[0], team_rank=df.groupby([LEVEL_1, LEVEL_2], sort=False).ngroup()
).sort_values(["dept_rank", "team_rank"], kind="stable")
total = df[VALUE].sum()
departments = list(df[LEVEL_1].unique())
short_name = df.drop_duplicates(LEVEL_1).set_index(LEVEL_1)[SHORT]


def lerp_hex(c0, t):
    """Tint a hex color toward white by t."""
    r, g, b = (round(int(c0[i : i + 2], 16) * (1 - t) + 255 * t) for i in (1, 3, 5))
    return f"#{r:02X}{g:02X}{b:02X}"


def text_on(bg_hex):
    """Fixed (non theme-adaptive) black/white text pick via YIQ luminance: data-layer
    labels sit on data colors that stay constant across themes, so their text must too."""
    r, g, b = (int(bg_hex[i : i + 2], 16) for i in (1, 3, 5))
    return "#1A1A17" if (r * 299 + g * 587 + b * 114) / 1000 >= 128 else "#FFFFFF"


# Department color families: Imprint base tinted toward white for the child rings
family = {dept: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, dept in enumerate(departments)}

# One entry per ring, innermost first. Rings touch directly; the white wedge borders
# alone separate them (a gap would show as PAGE_BG, a near-black ring on dark).
R_OUT = 1.0
rings = [
    {"keys": [LEVEL_1], "r": (0.0, 0.33), "tint": 0.0, "line": 3, "font": "30pt", "min_share": 0.0},
    {"keys": [LEVEL_1, LEVEL_2], "r": (0.33, 0.66), "tint": 0.35, "line": 2, "font": "26pt", "min_share": 0.06},
    {
        "keys": [LEVEL_1, LEVEL_2, LEVEL_3],
        "r": (0.66, R_OUT),
        "tint": 0.68,
        "line": 1,
        "font": "28pt",
        "min_share": 0.04,
    },
]

# Square canvas: a sunburst has no preferred horizontal axis.
W = H = 2400
p = figure(
    width=W,
    height=H,
    title="sunburst-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    tools="",
    x_range=(-1.5, 1.5),
    y_range=(-1.85, 1.05),
    match_aspect=True,
)

for ring in rings:
    keys, (r_in, r_out) = ring["keys"], ring["r"]
    seg = df.groupby(keys, sort=False)[VALUE].sum().reset_index()
    span = seg[VALUE] / total * 2 * pi
    seg["start_angle"] = pi / 2 - (span.cumsum() - span)  # clockwise from 12 o'clock
    seg["end_angle"] = pi / 2 - span.cumsum()
    seg["fill_color"] = [lerp_hex(family[dept], ring["tint"]) for dept in seg[LEVEL_1]]
    seg["name"] = seg[keys[-1]]
    seg["budget"] = [f"${v:,.0f}K" for v in seg[VALUE]]

    wedges = p.annular_wedge(
        x=0,
        y=0,
        inner_radius=r_in,
        outer_radius=r_out,
        start_angle="start_angle",
        end_angle="end_angle",
        direction="clock",
        fill_color="fill_color",
        line_color="white",
        line_width=ring["line"],
        source=ColumnDataSource(seg),
    )
    p.add_tools(HoverTool(renderers=[wedges], tooltips=[(keys[-1], "@name"), ("Budget", "@budget")]))

    # Labels on the segments large enough to hold them; fixed text color per segment fill
    for _, row in seg[seg[VALUE] / total > ring["min_share"]].iterrows():
        mid = (row["start_angle"] + row["end_angle"]) / 2
        label_r = (r_in + r_out) / 2
        top_ring = len(keys) == 1
        p.add_layout(
            Label(
                x=label_r * cos(mid),
                y=label_r * sin(mid),
                text=short_name[row[LEVEL_1]] if top_ring else row["name"],
                text_font_size=ring["font"],
                text_color=text_on(row["fill_color"]),
                text_font_style="bold" if top_ring else "normal",
                text_align="center",
                text_baseline="middle",
            )
        )

    # Ring caption under the circle, centered below the ring's own band
    p.add_layout(
        Label(
            x=(r_in + r_out) / 2,
            y=-R_OUT - 0.14,
            text=keys[-1],
            text_font_size="28pt",
            text_color=INK_MUTED,
            text_align="center",
            text_baseline="middle",
        )
    )

# Legend: one column per department with its three shades and total, in a row below the rings
for i, dept in enumerate(departments):
    cx = (i - (len(departments) - 1) / 2) * 0.73
    for shade, x_off in zip((0.0, 0.35, 0.68), (-0.09, 0.0, 0.09), strict=True):
        p.rect(
            x=cx + x_off,
            y=-1.40,
            width=0.08,
            height=0.14,
            fill_color=lerp_hex(family[dept], shade),
            line_color=PAGE_BG,
            line_width=1,
        )
    p.add_layout(
        Label(
            x=cx,
            y=-1.59,
            text=dept,
            text_font_size="32pt",
            text_color=INK,
            text_font_style="bold",
            text_align="center",
            text_baseline="middle",
        )
    )
    p.add_layout(
        Label(
            x=cx,
            y=-1.74,
            text=f"${df.loc[df[LEVEL_1] == dept, VALUE].sum():,.0f}K",
            text_font_size="30pt",
            text_color=INK_SOFT,
            text_align="center",
            text_baseline="middle",
        )
    )

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML (use OUT_DIR so script runs correctly from any cwd)
html_path = OUT_DIR / f"plot-{THEME}.html"
png_path = OUT_DIR / f"plot-{THEME}.png"
output_file(str(html_path))
save(p)

# Screenshot with headless Chrome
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
driver.get(f"file://{html_path.resolve()}")
# Headless Chrome's --window-size sets the OUTER window, which still reserves
# a phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(str(png_path))
driver.quit()
