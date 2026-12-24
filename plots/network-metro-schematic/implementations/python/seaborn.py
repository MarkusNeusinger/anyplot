""" anyplot.ai
network-metro-schematic: Schematic Metro Map with Lines and Interchanges
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per line in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)


# Constants
def cross2(u, v):
    """z component of the cross product of two 2-D vectors."""
    return u[0] * v[1] - u[1] * v[0]


# Columns: set these to your table's column names
LINE = "Degree programme"  # role: line
STOP_ORDER = "Step along the programme"  # role: stop_order
STATION = "Course"  # role: station
X = "Grid x"  # role: x
Y = "Grid y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("course_map.csv")
programmes = {
    "Physics BSc": [
        ("Mechanics", 0.5, 5),
        ("Calculus I", 2, 5),
        ("Linear Algebra", 3.5, 5),
        ("Thermodynamics", 5, 5),
        ("Optics", 6.5, 5),
        ("Research Methods", 8, 5),
        ("Electromagnetism", 9.5, 5),
        ("", 11, 5),
        ("Quantum Mechanics", 12, 6),
        ("Solid State Physics", 13, 7),
        ("Physics Thesis", 14, 8),
    ],
    "Chemistry BSc": [
        ("Lab Safety", -1, 8),
        ("General Chemistry", 0.5, 6.5),
        ("Calculus I", 2, 5),
        ("Linear Algebra", 3.5, 5),
        ("Thermodynamics", 5, 5),
        ("Physical Chemistry", 5, 3.5),
        ("", 5, 2),
        ("Organic Chemistry", 6.5, 2),
        ("Biochemistry", 8, 2),
        ("Instrumentation", 9.5, 2),
        ("Scientific Computing", 11, 2),
        ("Chemistry Thesis", 12.5, 2),
    ],
    "Biology BSc": [
        ("Cell Biology", 8, 9.5),
        ("Genetics", 8, 8),
        ("Microbiology", 8, 6.5),
        ("Research Methods", 8, 5),
        ("Biostatistics", 8, 3.5),
        ("Biochemistry", 8, 2),
        ("Biology Thesis", 8, 0.5),
    ],
    "Data Science BSc": [
        ("Programming", 3.5, 9.5),
        ("Databases", 5, 8),
        ("Data Visualisation", 6.5, 6.5),
        ("Research Methods", 8, 5),
        ("Machine Learning", 9.5, 3.5),
        ("Scientific Computing", 11, 2),
        ("Data Science Capstone", 12.5, 0.5),
    ],
}
df = pd.DataFrame(
    [
        {LINE: line, STOP_ORDER: step, STATION: name, X: x, Y: y}
        for line, stops in programmes.items()
        for step, (name, x, y) in enumerate(stops, start=1)
    ]
)

# Plot: reads only df and the constants above
lines = list(pd.unique(df[LINE].dropna()))
# The spec allows up to six lines; a network past eight repeats the palette rather than fail
colors = {line: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, line in enumerate(lines)}
paths = {
    line: group.dropna(subset=[X, Y]).sort_values(STOP_ORDER)
    for line, group in df.dropna(subset=[LINE]).groupby(LINE, sort=False)
}
is_station = df[STATION].fillna("").astype(str).str.strip() != ""
station_lines = df[is_station].groupby(STATION, sort=False)[LINE].nunique()

# Which lines run along each track segment (lines on a shared track have equal coordinates)
segment_lines = {}
for line, path in paths.items():
    pts = [tuple(np.round(p, 6)) for p in path[[X, Y]].to_numpy(float)]
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        if a != b:
            segment_lines.setdefault(tuple(sorted((a, b))), []).append(line)

# Every size comes from the typical station spacing, so the map scales with the data
spacing = np.median([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segment_lines]) if segment_lines else 1.0
gap = 0.135 * spacing  # distance between parallel strokes on a shared track

# Canvas with equal x and y scales: limits padded to the axes' own 16:9-ish box
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0.02, 0.02, 0.96, 0.89))
box_w, box_h = 8 * 0.96, 4.5 * 0.89
x_lo, x_hi = np.nanmin(df[X]) - 1.2 * spacing, np.nanmax(df[X]) + 1.2 * spacing
y_lo, y_hi = np.nanmin(df[Y]) - 0.6 * spacing, np.nanmax(df[Y]) + 0.6 * spacing
span_x = max(x_hi - x_lo, (y_hi - y_lo) * box_w / box_h)
span_y = span_x * box_h / box_w
cx, cy = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2
xlim, ylim = (cx - span_x / 2, cx + span_x / 2), (cy - span_y / 2, cy + span_y / 2)
pt_per_unit = box_w * 72 / span_x
stroke_pt = 0.8 * gap * pt_per_unit
symbol_pt = 2.1 * stroke_pt

# Offset each line's path at right angles to shared track, joining bends at the miter point
drawn_rows, station_points, station_dirs = [], {}, {}
for line, path in paths.items():
    pts = path[[X, Y]].to_numpy(float)
    names = path[STATION].fillna("").astype(str).str.strip().to_numpy()
    offsets, shares = [], []
    for a, b in zip(pts[:-1], pts[1:], strict=False):
        key = tuple(sorted((tuple(np.round(a, 6)), tuple(np.round(b, 6)))))
        sharing = segment_lines.get(key, [line])
        d = np.subtract(key[1], key[0])
        normal = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-12)
        slot = sharing.index(line) - (len(sharing) - 1) / 2
        offsets.append(slot * gap * normal)
        shares.append(len(sharing))
    zero = np.zeros(2)
    out = [pts[0] + (offsets[0] if offsets else zero)]
    for i in range(1, len(pts) - 1):
        d0, d1 = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
        p0, p1 = pts[i] + offsets[i - 1], pts[i] + offsets[i]
        turn = cross2(d0, d1)
        out += [p0, p1] if abs(turn) < 1e-9 else [p0 + cross2(p1 - p0, d1) / turn * d0]
    if len(pts) > 1:
        out.append(pts[-1] + offsets[-1])
    drawn_rows += [{LINE: line, X: p[0], Y: p[1]} for p in out]
    for i, name in enumerate(names):
        if not name:
            continue
        adjacent = [j for j in (i - 1, i) if 0 <= j < len(offsets)]
        best = max(adjacent, key=lambda j: shares[j]) if adjacent else None
        station_points.setdefault(name, []).append(pts[i] + (offsets[best] if best is not None else zero))
        direction = sum(((pts[j + 1] - pts[j]) / max(np.hypot(*(pts[j + 1] - pts[j])), 1e-12) for j in adjacent), zero)
        station_dirs[(line, name)] = direction / max(np.hypot(*direction), 1e-12)
drawn = pd.DataFrame(drawn_rows)

# Lines: one continuous thick stroke per programme
sns.lineplot(
    data=drawn,
    x=X,
    y=Y,
    hue=LINE,
    hue_order=lines,
    palette=[colors[line] for line in lines],
    sort=False,
    estimator=None,
    linewidth=stroke_pt,
    solid_joinstyle="round",
    solid_capstyle="round",
    ax=ax,
    zorder=2,
)
ax.set(xlim=xlim, ylim=ylim)
ax.set_aspect("equal", adjustable="box")
ax.set_axis_off()

# Interchanges: one page-filled, ink-outlined symbol spanning every line at the station
outline_pt = 0.22 * symbol_pt
interchanges = [name for name, count in station_lines.items() if count > 1 and name in station_points]
dots = []
for name in interchanges:
    pts = np.array(station_points[name])
    far = max(((a, b) for a in pts for b in pts), key=lambda ab: np.hypot(*(ab[0] - ab[1])))
    if np.hypot(*(far[0] - far[1])) < 1e-6:
        dots.append({X: pts[0][0], Y: pts[0][1]})
        continue
    span_x_pts, span_y_pts = [far[0][0], far[1][0]], [far[0][1], far[1][1]]
    ax.plot(span_x_pts, span_y_pts, color=INK, linewidth=symbol_pt, solid_capstyle="round", zorder=4)
    ax.plot(
        span_x_pts, span_y_pts, color=PAGE_BG, linewidth=symbol_pt - 2 * outline_pt, solid_capstyle="round", zorder=5
    )
if dots:
    sns.scatterplot(
        data=pd.DataFrame(dots),
        x=X,
        y=Y,
        s=symbol_pt**2,
        color=PAGE_BG,
        edgecolor=INK,
        linewidth=outline_pt,
        ax=ax,
        zorder=5,
        legend=False,
    )
ax.set(xlabel=None, ylabel=None)

# Station names: try eight positions around each station, keep the first clear of lines and names
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
track_samples = np.vstack(
    [
        np.linspace(p, q, 40)
        for _, group in drawn.groupby(LINE, sort=False)
        for p, q in zip(group[[X, Y]].to_numpy()[:-1], group[[X, Y]].to_numpy()[1:], strict=False)
    ]
    or [np.empty((0, 2))]
)
track_px = ax.transData.transform(track_samples)
axes_box = ax.get_window_extent(renderer)
# Eight directions close to the station first, then the same eight a little farther out
directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]
candidates = [(dx, dy, far) for far in (1.0, 2.2) for dx, dy in directions]
label_gap = (0.5 * symbol_pt + 3.5) / pt_per_unit
label_pad = 0.5 * stroke_pt * fig.dpi / 72  # clearance around each name, in pixels
placed, label_dirs = [], {}
for name, pts in station_points.items():
    pts = np.array(pts)
    center = pts.mean(axis=0)
    reach = label_gap + np.max(np.hypot(*(pts - center).T))
    best = None
    for dx, dy, far in candidates:
        unit = np.array([dx, dy]) / np.hypot(dx, dy)
        text = ax.text(
            *(center + far * reach * unit),
            name,
            fontsize=7.5,
            color=INK,
            ha={1: "left", -1: "right", 0: "center"}[dx],
            va={1: "bottom", -1: "top", 0: "center"}[dy],
            zorder=6,
        )
        box = text.get_window_extent(renderer).padded(label_pad)
        inside = (track_px[:, 0] > box.x0) & (track_px[:, 0] < box.x1)
        inside &= (track_px[:, 1] > box.y0) & (track_px[:, 1] < box.y1)
        score = inside.sum() + 50 * sum(box.overlaps(other) for other in placed)
        score += 0 if axes_box.contains(box.x0, box.y0) and axes_box.contains(box.x1, box.y1) else 500
        if best is None or score < best[0]:
            if best is not None:
                best[1].remove()
            best = (score, text, box, unit)
        else:
            text.remove()
        if score == 0:
            break
    placed.append(best[2])
    label_dirs[name] = best[3]

# Plain stations: a tick in the line's colour, reaching past the stroke towards its name
tick_len = 0.5 * stroke_pt / pt_per_unit + 0.9 * stroke_pt / pt_per_unit
for (line, name), direction in station_dirs.items():
    if station_lines.get(name, 1) > 1:
        continue
    normal = np.array([-direction[1], direction[0]])
    side = np.dot(label_dirs[name], normal)
    point = station_points[name][0]
    if abs(side) > 0.3:
        ends = [point, point + np.sign(side) * tick_len * normal]
    else:
        ends = [point - tick_len * normal, point + tick_len * normal]
    ax.plot(*np.array(ends).T, color=colors[line], linewidth=0.75 * stroke_pt, solid_capstyle="butt", zorder=3)

# Legend: every line named, plus the interchange symbol
handles = [
    Line2D([], [], color=colors[line], linewidth=stroke_pt, solid_capstyle="round", label=line) for line in lines
]
handles.append(
    Line2D(
        [],
        [],
        linestyle="none",
        marker="o",
        markersize=symbol_pt,
        markerfacecolor=PAGE_BG,
        markeredgecolor=INK,
        markeredgewidth=outline_pt,
        label="Shared course (interchange)",
    )
)
ax.legend(
    handles=handles,
    title=LINE,
    loc="lower left",
    fontsize=8,
    title_fontsize=8,
    frameon=True,
    borderpad=0.8,
    handlelength=2.6,
    labelcolor=INK_SOFT,
)

title = "Science Faculty Course Map · network-metro-schematic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=round(12 * 67 / len(title)), fontweight="bold", color=INK, pad=10)

# Save (the axes sit at fixed margins, so no tight_layout)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
