"""anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, HoverTool, LabelSet, VeeHead
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per route type in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "From"  # role: source
TARGET = "To"  # role: target
ROUTE = "Route"  # role: route_id
DEPARTURE = "Departure"  # role: departure_time
ARRIVAL = "Arrival"  # role: arrival_time
SOURCE_X = "From x"  # role: source_x
SOURCE_Y = "From y"  # role: source_y
TARGET_X = "To x"  # role: target_x
TARGET_Y = "To y"  # role: target_y
SERVICE = "Service type"  # role: route_type
STATION = "Station"  # role: extra
X = "x"  # role: extra
Y = "y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("routes.csv"), one row per route.
# Coordinates are schematic canvas units, not geography.
STATION_ID = "Station ID"
stations = pd.DataFrame(
    {
        STATION_ID: list("ABCDEFGHIJKL"),
        STATION: [
            "Central Station",
            "North Terminal",
            "East Junction",
            "South Hub",
            "Airport",
            "University",
            "Industrial Park",
            "Harbor",
            "Stadium",
            "Tech Campus",
            "Medical Center",
            "Downtown",
        ],
        X: [480, 850, 1400, 850, 2200, 2200, 2850, 250, 250, 2850, 2850, 1500],
        Y: [720, 1260, 495, 225, 1305, 270, 720, 1260, 225, 1260, 225, 990],
    }
)
routes = pd.DataFrame(
    {
        SOURCE: list("AAABBCCDDEFFLLJKAHI"),
        TARGET: list("BDCHELFIFJGKEGGGLAA"),
        ROUTE: [
            "RE 10",
            "RE 20",
            "RE 30",
            "S1",
            "RE 10",
            "RE 30",
            "RE 40",
            "S2",
            "RE 20",
            "RE 10",
            "RE 40",
            "RE 20",
            "EX 1",
            "RE 30",
            "RE 10",
            "RE 20",
            "EX 1",
            "S1",
            "S2",
        ],
        DEPARTURE: [
            "06:00",
            "06:15",
            "06:30",
            "06:35",
            "06:40",
            "07:05",
            "07:10",
            "06:45",
            "06:50",
            "07:25",
            "07:45",
            "07:35",
            "07:30",
            "07:25",
            "07:50",
            "08:05",
            "07:00",
            "05:30",
            "05:45",
        ],
        ARRIVAL: [
            "06:25",
            "06:35",
            "07:00",
            "06:50",
            "07:15",
            "07:20",
            "07:35",
            "07:00",
            "07:25",
            "07:40",
            "08:10",
            "07:55",
            "07:50",
            "08:00",
            "08:15",
            "08:25",
            "07:20",
            "05:55",
            "06:10",
        ],
        SERVICE: [
            "Regional Express",
            "Regional Express",
            "Regional Express",
            "S-Bahn",
            "Regional Express",
            "Regional Express",
            "Regional Express",
            "S-Bahn",
            "Regional Express",
            "Regional Express",
            "Regional Express",
            "Regional Express",
            "Express",
            "Regional Express",
            "Regional Express",
            "Regional Express",
            "Express",
            "S-Bahn",
            "S-Bahn",
        ],
    }
)
lookup = stations.set_index(STATION_ID)
df = routes.copy()
df[SOURCE_X] = lookup.loc[routes[SOURCE], X].to_numpy()
df[SOURCE_Y] = lookup.loc[routes[SOURCE], Y].to_numpy()
df[TARGET_X] = lookup.loc[routes[TARGET], X].to_numpy()
df[TARGET_Y] = lookup.loc[routes[TARGET], Y].to_numpy()
df[SOURCE] = lookup.loc[routes[SOURCE], STATION].to_numpy()
df[TARGET] = lookup.loc[routes[TARGET], STATION].to_numpy()

# Plot: reads only df and the constants above
W, H = 3200, 1800
BORDER_L, BORDER_R, BORDER_T, BORDER_B = 70, 0, 290, 60
NODE_SIZE = 72  # circle diameter in px; the canvas maps one data unit to one px

# Edges run from the border of the source node to the border of the target node
ends_of = [
    df[[col, x, y]].set_axis([STATION, X, Y], axis=1)
    for col, x, y in ((SOURCE, SOURCE_X, SOURCE_Y), (TARGET, TARGET_X, TARGET_Y))
]
nodes = pd.concat(ends_of).drop_duplicates(STATION).reset_index(drop=True)
pos = nodes.set_index(STATION)
start = df[[SOURCE_X, SOURCE_Y]].to_numpy(dtype=float)
end = df[[TARGET_X, TARGET_Y]].to_numpy(dtype=float)
unit = (end - start) / np.linalg.norm(end - start, axis=1, keepdims=True)
gap = NODE_SIZE / 2 + 6
edges = df.assign(
    x0=start[:, 0] + unit[:, 0] * gap,
    y0=start[:, 1] + unit[:, 1] * gap,
    x1=end[:, 0] - unit[:, 0] * gap,
    y1=end[:, 1] - unit[:, 1] * gap,
    angle=np.arctan2(unit[:, 1] * np.sign(unit[:, 0] + 1e-9), np.abs(unit[:, 0])),  # reads left to right
    label=df[ROUTE] + " | " + df[DEPARTURE] + "→" + df[ARRIVAL],
    origin=df[SOURCE],
    dest=df[TARGET],
)
edges["xs"] = edges["x1"] - 60 * unit[:, 0]  # the arrow's short shaft starts 60 px before the head
edges["ys"] = edges["y1"] - 60 * unit[:, 1]
edges["xm"] = (edges["x0"] + edges["x1"]) / 2
edges["ym"] = (edges["y0"] + edges["y1"]) / 2

# Station names go on the side (above, below, left or right) that is farthest from every route at the station;
# a two-word name that fits beside the node only on two lines may break after its first word
name_dx, name_dy, name_text = [], [], []
for name in nodes[STATION]:
    here = pos.loc[name, [X, Y]].to_numpy(dtype=float)
    ends = pd.concat([df.loc[df[SOURCE] == name, TARGET], df.loc[df[TARGET] == name, SOURCE]])
    vec = pos.loc[ends, [X, Y]].to_numpy(dtype=float) - here
    vec /= np.linalg.norm(vec, axis=1, keepdims=True)
    reach = NODE_SIZE / 2 + 34
    room = W - BORDER_L - BORDER_R
    sides = [(0, reach, name), (0, -reach, name)]
    for text in (name, name.replace(" ", "\n", 1)):
        half = 11 * max(len(line) for line in text.split("\n"))  # half the width of the bold name at 28pt
        for sign in (-1, 1):  # left or right of the node, only where the whole name stays on the canvas
            if 0 < here[0] + sign * (NODE_SIZE / 2 + 12 + 2 * half) < room - 10:
                sides.append((sign * (NODE_SIZE / 2 + 12 + half), 0, text))
    # the side whose direction is least aligned with its closest route wins
    best = min(sides, key=lambda s: (vec @ (np.array(s[:2]) / np.linalg.norm(s[:2]))).max())
    name_dx.append(best[0])
    name_dy.append(best[1])
    name_text.append(best[2])
nodes = nodes.assign(name_dx=name_dx, name_dy=name_dy, name_text=name_text)

p = figure(
    width=W,
    height=H,
    title="network-transport-static · python · bokeh · anyplot.ai",
    x_range=(0, W - BORDER_L - BORDER_R),
    y_range=(0, H - BORDER_T - BORDER_B),
    tools="",
    toolbar_location=None,
    min_border_left=BORDER_L,
    min_border_right=BORDER_R,
    min_border_top=BORDER_T,
    min_border_bottom=BORDER_B,
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.grid.visible = False
p.axis.visible = False

# Routes: one segment glyph per service type (legend and hover), an arrowhead on each route
segments = []
for i, service in enumerate(edges[SERVICE].unique()):
    rows = edges[edges[SERVICE] == service]
    color = IMPRINT_PALETTE[i]
    segments.append(
        p.segment(
            x0="x0",
            y0="y0",
            x1="x1",
            y1="y1",
            source=ColumnDataSource(rows),
            line_color=color,
            line_width=7,
            line_alpha=0.9,
            legend_label=str(service),
        )
    )
    p.add_layout(
        Arrow(
            end=VeeHead(size=38, fill_color=color, line_color=color),
            x_start="xs",
            y_start="ys",
            x_end="x1",
            y_end="y1",
            source=ColumnDataSource(rows),
            line_color=color,
            line_width=7,
        )
    )
p.add_tools(
    HoverTool(
        renderers=segments,
        tooltips=[
            (ROUTE, f"@{{{ROUTE}}} (@{{{SERVICE}}})"),
            ("Journey", "@origin → @dest"),
            (DEPARTURE, f"@{{{DEPARTURE}}}"),
            (ARRIVAL, f"@{{{ARRIVAL}}}"),
        ],
    )
)

# Route labels sit on their own edge, rotated along it
p.add_layout(
    LabelSet(
        x="xm",
        y="ym",
        text="label",
        angle="angle",
        source=ColumnDataSource(edges),
        text_font_size="22pt",
        text_font_style="bold",
        text_color=INK,
        text_align="center",
        text_baseline="middle",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.95,
        border_line_color=INK_SOFT,
        border_line_alpha=0.5,
    )
)

# Stations: nodes at their coordinates, names beside them
node_source = ColumnDataSource(nodes)
p.scatter(x=X, y=Y, source=node_source, size=NODE_SIZE, fill_color=ELEVATED_BG, line_color=INK_SOFT, line_width=6)
p.add_layout(
    LabelSet(
        x=X,
        y=Y,
        text="name_text",
        x_offset="name_dx",
        y_offset="name_dy",
        source=node_source,
        text_font_size="28pt",
        text_font_style="bold",
        text_color=INK,
        text_align="center",
        text_baseline="middle",
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.85,
    )
)

# Legend
p.legend.title = SERVICE
p.legend.orientation = "horizontal"
p.legend.location = "top_center"
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 70
p.legend.label_standoff = 16
p.legend.spacing = 30
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK
p.add_layout(p.legend[0], "above")

# Save HTML + PNG
output_file(f"plot-{THEME}.html")
save(p)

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
