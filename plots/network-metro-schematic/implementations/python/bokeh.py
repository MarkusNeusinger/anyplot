""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per line, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: drawing sizes in screen pixels of the 3200 x 1800 canvas
W, H = 3200, 1800
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 70, 70, 150, 50
LINE_W = 18  # stroke of a line
TRACK_GAP = 8  # clear space between parallel strokes on shared track
PILL_D = 34  # inner diameter of an interchange symbol
PILL_EDGE = 6  # outline of an interchange symbol
TICK_LEN = 30  # station tick, from the stroke's centre outward
LABEL_PT = 25  # station names
BADGE_PT = 27  # line names at the start of each line
PT_TO_PX = 4 / 3
SIDEWAYS = 0.38  # a direction component below this centres a name on its anchor along that axis
REFINE_ROUNDS = 4  # passes that re-place every name with the others fixed

# Columns: set these to your table's column names
LINE = "Supply line"  # role: line
STOP_ORDER = "Stop order"  # role: stop_order
STATION = "Site"  # role: station
X = "Grid x"  # role: x
Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("network.csv")
routes = {
    "Fresh Food": [
        ("Orchard Growers", 0, 10),
        ("Dairy Collective", 2, 10),
        ("Cold Store West", 4, 10),
        ("Packhouse", 6, 8),
        ("Produce Auction", 8, 6),
        ("Ripening Center", 10, 6),
        ("Central DC", 12, 6),
        ("Cross-Dock East", 14, 6),
        ("Bulk Breaker", 16, 6),
        ("Regional Depot", 18, 6),
        ("Farmers Market", 20, 8),
        ("Riverside Grocer", 22, 10),
        ("Uptown Supermarket", 24, 10),
    ],
    "Apparel": [
        ("Spinning Mill", 4, 2),
        ("Dye House", 6, 2),
        ("", 8, 2),
        ("Garment Factory", 10, 4),
        ("Central DC", 12, 6),
        ("Fashion Warehouse", 14, 8),
        ("Flagship Store", 16, 10),
        ("Outlet Village", 18, 10),
    ],
    "Electronics": [
        ("Component Supplier", 12, 12),
        ("Assembly Plant", 12, 10),
        ("Quality Lab", 12, 8),
        ("Central DC", 12, 6),
        ("Device Warehouse", 14, 4),
        ("Repair Center", 16, 2),
        ("Electronics Megastore", 18, 2),
        ("Online Fulfillment", 20, 2),
    ],
    "Home Goods": [
        ("Sawmill", 6, 0),
        ("Furniture Works", 8, 0),
        ("Flatpack Plant", 10, 0),
        ("", 12, 0),
        ("Textile Mill", 12, 3),
        ("Central DC", 12, 6),
        ("Cross-Dock East", 14, 6),
        ("Bulk Breaker", 16, 6),
        ("Regional Depot", 18, 6),
        ("Homeware Outlet", 20, 6),
        ("DIY Superstore", 22, 6),
        ("Garden Center", 24, 4),
    ],
}
df = pd.DataFrame(
    [
        {LINE: line, STOP_ORDER: k + 1, STATION: name, X: x, Y: y}
        for line, stops in routes.items()
        for k, (name, x, y) in enumerate(stops)
    ]
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[X, Y]).sort_values(STOP_ORDER, kind="stable")
lines = list(df[LINE].dropna().unique())
paths = {line: rows[rows[LINE] == line] for line in lines}
# One Imprint hue per line; past eight lines the hues repeat and the line badges tell them apart
line_color = {line: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, line in enumerate(lines)}
FW, FH = W - BORDER_LEFT - BORDER_RIGHT, H - BORDER_TOP - BORDER_BOTTOM

# Pixels per grid unit, estimated from the stations with room for names around them
x_lo, x_hi, y_lo, y_hi = rows[X].min(), rows[X].max(), rows[Y].min(), rows[Y].max()
span = max(x_hi - x_lo, y_hi - y_lo, 1e-9)
ppu = min(FW / (x_hi - x_lo + 0.16 * span), FH / (y_hi - y_lo + 0.16 * span))
gap = (LINE_W + TRACK_GAP) / ppu

# Which lines run along each stretch of track (an undirected pair of grid points)
seg_lines = {}
for line, path in paths.items():
    pts = path[[X, Y]].to_numpy(float)
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        key = frozenset([tuple(np.round(a, 6)), tuple(np.round(b, 6))])
        if np.hypot(*(b - a)) > 1e-9 and line not in seg_lines.setdefault(key, {}):
            seg_lines[key][line] = (b - a) / np.hypot(*(b - a))

# Offset shared track at right angles: the first line on a stretch sets which side is left
drawn, station_pos, station_dir = {}, {}, {}
for line, path in paths.items():
    pts = path[[X, Y]].to_numpy(float)
    names = path[STATION].fillna("").astype(str).to_numpy()
    keep = np.r_[True, np.any(np.abs(np.diff(pts, axis=0)) > 1e-9, axis=1)]
    pts, names = pts[keep], names[keep]
    tangents, offsets = [], []
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        sharers = seg_lines[frozenset([tuple(np.round(a, 6)), tuple(np.round(b, 6))])]
        ref = next(iter(sharers.values()))
        rank = list(sharers).index(line)
        tangents.append((b - a) / np.hypot(*(b - a)))
        offsets.append(np.array([-ref[1], ref[0]]) * ((len(sharers) - 1) / 2 - rank) * gap)
    out = []
    for j, v in enumerate(pts):
        o_in = offsets[j - 1] if j > 0 else None
        o_out = offsets[j] if j < len(offsets) else None
        if o_in is None or o_out is None:
            here = [v + (o_out if o_in is None else o_in)] if offsets else [v]
        else:
            t1, t2 = tangents[j - 1], tangents[j]
            cross = t1[0] * t2[1] - t1[1] * t2[0]
            d = o_out - o_in
            if abs(cross) > 1e-9:
                here = [v + o_in + t1 * (d[0] * t2[1] - d[1] * t2[0]) / cross]
            else:
                here = [v + o_in] if np.allclose(o_in, o_out) else [v + o_in, v + o_out]
        out.extend(here)
        if names[j].strip():
            station_pos.setdefault(names[j], {})[line] = here
            near = [tangents[k] for k in (j - 1, j) if 0 <= k < len(tangents)]
            station_dir.setdefault(names[j], {})[line] = sum(near) if near else np.array([1.0, 0.0])
    drawn[line] = np.array(out)

# Everything a name must stay clear of: the strokes, sampled densely, and the station symbols
step = 4 / ppu
samples = [
    a + (b - a) * s
    for path in drawn.values()
    for a, b in zip(path[:-1], path[1:], strict=False)
    for s in np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / step) + 1))
]
samples = np.array(samples + [p for line_pos in station_pos.values() for here in line_pos.values() for p in here])
clear = (LINE_W / 2 + 20) / ppu
placed = []


def label_box(anchor, direction, text, font_pt, align=None, baseline=None):
    """Box (x0, x1, y0, y1) and bokeh alignment of a text set off from anchor in direction."""
    w = len(text) * 0.52 * font_pt * PT_TO_PX / ppu
    h = 1.5 * font_pt * PT_TO_PX / ppu
    align = align or ("left" if direction[0] > SIDEWAYS else "right" if direction[0] < -SIDEWAYS else "center")
    baseline = baseline or ("bottom" if direction[1] > SIDEWAYS else "top" if direction[1] < -SIDEWAYS else "middle")
    x0 = anchor[0] - {"left": 0, "right": w, "center": w / 2}[align]
    y0 = anchor[1] - {"bottom": 0, "top": h, "middle": h / 2}[baseline]
    return (x0, x0 + w, y0, y0 + h), align, baseline


def inside(points, box, pad):
    """Which points fall in a box grown by pad on every side."""
    x0, x1, y0, y1 = box
    return (points[:, 0] > x0 - pad) & (points[:, 0] < x1 + pad) & (points[:, 1] > y0 - pad) & (points[:, 1] < y1 + pad)


def clash(box, tick, boxes, points):
    """How badly a name box and its tick hit strokes, symbols, other ticks and other names."""
    g = 16 / ppu
    hit = (
        (box[0] - g < boxes[:, 1])
        & (boxes[:, 0] < box[1] + g)
        & (box[2] - g < boxes[:, 3])
        & (boxes[:, 2] < box[3] + g)
    )
    hits = int(hit.sum())
    if len(tick):
        tx0, tx1, ty0, ty1 = tick[:, 0].min(), tick[:, 0].max(), tick[:, 1].min(), tick[:, 1].max()
        e = LINE_W / 2 / ppu
        hits += int(
            (
                (tx0 - e < boxes[:, 1]) & (boxes[:, 0] < tx1 + e) & (ty0 - e < boxes[:, 3]) & (boxes[:, 2] < ty1 + e)
            ).sum()
        )
    crosses = bool(inside(points, box, LINE_W / 2 / ppu).any())
    # Crossing a stroke or another name is a collision; the clear margin around them is a soft cost
    return int(inside(points, box, clear).sum()) + 1000 * (hits + crosses)


# Line names in a framed badge just before each line's first stop
badges = []
for line, path in drawn.items():
    lead = path[0] - path[1] if len(path) > 1 else np.array([-1.0, 0.0])
    lead = lead / max(np.hypot(*lead), 1e-9)
    anchor = path[0] + lead * (PILL_D / 2 + 26) / ppu
    box, align, baseline = label_box(anchor, lead, f" {line} ", BADGE_PT)
    placed.append((box[0] - 10 / ppu, box[1] + 10 / ppu, box[2] - 10 / ppu, box[3] + 10 / ppu))
    badges.append((anchor[0], anchor[1], line, align, baseline, line_color[line]))

# Station symbols and names: interchanges first, they have the fewest free sides
compass = [np.array(v) / np.hypot(*v) for v in [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]]
pills = {"x0": [], "y0": [], "x1": [], "y1": []}
candidates, hover = {}, []
rim = (PILL_D / 2 + PILL_EDGE) / ppu  # an interchange symbol's reach beyond its stations
symbols = {}  # interchange name -> (left edge, right edge, y) of its symbol
for name, on_lines in station_pos.items():
    if len(on_lines) > 1:
        xs = [p[0] for here in on_lines.values() for p in here]
        symbols[name] = (min(xs) - rim, max(xs) + rim, np.mean([p[1] for here in on_lines.values() for p in here]))
order = sorted(station_pos, key=lambda name: -len(station_pos[name]))
for name in order:
    on_lines = station_pos[name]
    pos = np.array([p for here in on_lines.values() for p in here])
    centre = pos.mean(axis=0)
    neighbours = [v for n, v in symbols.items() if n != name]
    if len(on_lines) > 1:
        far = max(((a, b) for a in pos for b in pos), key=lambda ab: np.hypot(*(ab[0] - ab[1])))
        pills["x0"].append(far[0][0])
        pills["y0"].append(far[0][1])
        pills["x1"].append(far[1][0])
        pills["y1"].append(far[1][1])
        options = [
            (centre + u * (max(np.dot(pos - centre, u)) + (PILL_D / 2 + PILL_EDGE + 10) / ppu), u, None)
            for u in compass
        ]
    else:
        line, tangent = next(iter(station_dir[name].items()))
        tangent = tangent / max(np.hypot(*tangent), 1e-9)
        normal = np.array([-tangent[1], tangent[0]])
        # The tick stays at right angles to the line; the name may also sit flush beside the tick's end
        options = [
            (pos[0] + side * normal * (TICK_LEN + 10) / ppu, u, line)
            for side in (1, -1)
            for u in (
                side * normal,
                np.array([np.sign(side * normal[0]), 0.0]),
                np.array([0.0, np.sign(side * normal[1])]),
            )
            if np.dot(u, side * normal) > 0.3
        ]
    # A centred name may also slide along its side or run left or right of its anchor,
    # a middle one likewise up and down; the tick keeps the unshifted anchor
    candidates[name] = []
    for a, u, tick_line in options:
        (x0, x1, y0, y1), align, baseline = label_box(a, u, name, LABEL_PT)
        variants = [(a, align, baseline)]
        if abs(u[0]) <= SIDEWAYS:
            variants += [(a + [s * (x1 - x0) / 4, 0], align, baseline) for s in (-1, 1)]
            variants += [(a, "left", baseline), (a, "right", baseline)]
            if (
                len(on_lines) > 1
            ):  # an interchange name may end flush before, or start flush after, a neighbour's symbol
                variants += [
                    (np.array([sx0 - 6 / ppu, a[1]]), "right", baseline) for sx0, sx1, _ in neighbours if sx0 > a[0]
                ]
                variants += [
                    (np.array([sx1 + 6 / ppu, a[1]]), "left", baseline) for sx0, sx1, _ in neighbours if sx1 < a[0]
                ]
        if abs(u[1]) <= SIDEWAYS:
            variants += [(a + [0, s * (y1 - y0) / 4], align, baseline) for s in (-1, 1)]
            variants += [(a, align, "bottom"), (a, align, "top")]
        tick = None
        if tick_line is not None:
            end = pos[0] + (a - pos[0]) * TICK_LEN / (TICK_LEN + 10)
            tick = (pos[0][0], pos[0][1], end[0], end[1], line_color[tick_line])
        tick_pts = np.array([pos[0] + (end - pos[0]) * s for s in np.linspace(0, 1, 6)] if tick else np.zeros((0, 2)))
        for shift, (la, al, bl) in enumerate(variants):
            box = label_box(la, u, name, LABEL_PT, al, bl)[0]
            candidates[name].append((shift, (la[0], la[1], name, al, bl), box, tick, tick_pts))
    hover.append((centre[0], centre[1], name, ", ".join(on_lines)))

# Place the names greedily, then re-place each with all the others fixed so early names can make room;
# a few start orders escape arrangements where two names block each other, the fewest collisions win
centres = {h[2]: h[0] + h[1] * 1j for h in hover}
starts = [order, order[::-1]] + [sorted(order, key=lambda n, f=f: f(centres[n])) for f in (np.real, np.imag)]
starts += [s[::-1] for s in starts[2:]]
best = None
for start in starts:
    choice, scores = {}, {}
    for _ in range(REFINE_ROUNDS):
        before = dict(choice)
        for name in start:
            others = [candidates[n][choice[n]] for n in choice if n != name]
            boxes = np.array(placed + [c[2] for c in others])
            points = np.vstack([samples] + [c[4] for c in others])
            # An interchange's name must not run across a neighbouring interchange symbol, or it reads as that one's
            spans = [v for n, v in symbols.items() if n != name] if name in symbols else []
            scored = [
                (
                    clash(c[2], c[4], boxes, points)
                    + 1000
                    * sum(
                        c[2][0] < x1
                        and x0 < c[2][1]
                        and abs((c[2][2] + c[2][3]) / 2 - y) < 3 * LABEL_PT * PT_TO_PX / ppu
                        for x0, x1, y in spans
                    ),
                    c[0],
                )
                for c in candidates[name]
            ]
            choice[name] = min(range(len(scored)), key=lambda k: scored[k])
            scores[name] = scored[choice[name]][0]
        if choice == before:
            break
    total = (sum(s // 1000 for s in scores.values()), sum(scores.values()))
    if best is None or total < best[0]:
        best = (total, dict(choice))
    if best[0][0] == 0:
        break
choice = best[1]
chosen = [candidates[name][choice[name]] for name in order]
labels = [c[1] for c in chosen]
ticks = [c[3] for c in chosen if c[3] is not None]
placed += [c[2] for c in chosen]
samples = np.vstack([samples] + [c[4] for c in chosen])

# Equal x and y scales: frame the network and its names, then widen the short side
boxes = np.array(placed)
x_lo = min(boxes[:, 0].min(), samples[:, 0].min()) - 30 / ppu
x_hi = max(boxes[:, 1].max(), samples[:, 0].max()) + 30 / ppu
y_lo = min(boxes[:, 2].min(), samples[:, 1].min()) - 30 / ppu
y_hi = max(boxes[:, 3].max(), samples[:, 1].max()) + 30 / ppu
units_per_px = max((x_hi - x_lo) / FW, (y_hi - y_lo) / FH)
x_mid, y_mid = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2

title = "Retail Supply Network · network-metro-schematic · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    x_range=Range1d(x_mid - units_per_px * FW / 2, x_mid + units_per_px * FW / 2),
    y_range=Range1d(y_mid - units_per_px * FH / 2, y_mid + units_per_px * FH / 2),
    x_axis_type=None,
    y_axis_type=None,
    toolbar_location=None,
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    outline_line_color=None,
)
p.grid.visible = False

# Lines: one continuous stroke each, mitred so the bends close without gaps
for line, path in drawn.items():
    p.line(path[:, 0], path[:, 1], line_width=LINE_W, color=line_color[line], line_join="miter", line_cap="round")

# Station ticks in the line's colour, reaching beyond the stroke
tick_source = ColumnDataSource(pd.DataFrame(ticks, columns=["x0", "y0", "x1", "y1", "color"]))
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", source=tick_source, color="color", line_width=10)

# Interchanges: one page-coloured capsule outlined in the text colour across all its lines
for colour, size in ((INK, PILL_D + 2 * PILL_EDGE), (PAGE_BG, PILL_D)):
    p.segment(
        x0="x0",
        y0="y0",
        x1="x1",
        y1="y1",
        source=ColumnDataSource(pills),
        color=colour,
        line_width=size,
        line_cap="round",
    )
    for end in ("0", "1"):
        p.scatter(x="x" + end, y="y" + end, source=ColumnDataSource(pills), size=size, color=colour, line_width=0)

# Names: stations in INK, lines in a frame of their own colour
label_source = ColumnDataSource(pd.DataFrame(labels, columns=["x", "y", "text", "align", "baseline"]))
badge_source = ColumnDataSource(pd.DataFrame(badges, columns=["x", "y", "text", "align", "baseline", "color"]))
p.text(
    x="x",
    y="y",
    text="text",
    source=label_source,
    text_align="align",
    text_baseline="baseline",
    text_color=INK,
    text_font_size=f"{LABEL_PT}pt",
)
p.text(
    x="x",
    y="y",
    text="text",
    source=badge_source,
    text_align="align",
    text_baseline="baseline",
    text_color=INK,
    text_font_size=f"{BADGE_PT}pt",
    text_font_style="bold",
    background_fill_color=ELEVATED_BG,
    border_line_color="color",
    border_line_width=6,
    border_radius=10,
    padding=8,
)

# Hover targets for the interactive HTML
hover_source = ColumnDataSource(pd.DataFrame(hover, columns=["x", "y", "name", "lines"]))
stations = p.scatter(x="x", y="y", source=hover_source, size=PILL_D, alpha=0)
p.add_tools(HoverTool(renderers=[stations], tooltips=[(STATION, "@name"), (LINE, "@lines")]))

# Style
p.title.text_font_size = f"{max(34, round(50 * min(1, 67 / len(title))))}pt"
p.title.text_color = INK
p.title.align = "center"

# Save: interactive HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html", title=title)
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
