""" anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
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
BUNDLING = 0.85  # 0 = straight lines, 1 = curves follow the hierarchy fully
GROUP_GAP = 2.0  # empty leaf slots between neighbouring groups on the circle
GROUP_RADIUS = 0.55  # radius of each group's control point (leaves sit on radius 1)
LINK_ALPHA = 0.4
LABEL_SIZE = 9  # leaf-name font size (px)
AXIS_R = 1.5  # half-width of the square data window
CANVAS_PX, MARGIN_TOP, MARGIN_BOTTOM = 600, 62, 14
LABEL_GAP = 0.07  # distance from the circle to the start of every leaf name
# Helvetica advance widths (1/1000 em) of the sans-serif the renderer falls back to
GLYPH_WIDTH = {
    **dict.fromkeys("ijl", 222),
    **dict.fromkeys("ft I", 278),
    "r": 333,
    **dict.fromkeys("sckvxyzJ", 500),
    **dict.fromkeys("abdeghnopqu", 556),
    "m": 833,
    "w": 722,
    "-": 333,
    "A": 667,
    "B": 667,
    "C": 722,
    "D": 722,
    "E": 667,
    "F": 611,
    "G": 778,
    "H": 722,
    "K": 667,
    "L": 556,
    "M": 833,
    "N": 722,
    "O": 778,
    "P": 667,
    "Q": 778,
    "R": 722,
    "S": 667,
    "T": 611,
    "U": 722,
    "V": 667,
    "W": 944,
    "X": 667,
    "Y": 667,
    "Z": 611,
}


def hex_to_rgba(hex_color, alpha):
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


def bspline_path(points, beta, samples=120):
    """Clamped B-spline through the control points, straightened toward the chord by 1 - beta."""
    points = np.asarray(points, dtype=float)
    t = np.linspace(0, 1, len(points))[:, None]
    chord = points[0] + t * (points[-1] - points[0])
    ctrl = beta * points + (1 - beta) * chord
    k = min(3, len(ctrl) - 1)
    knots = np.concatenate([np.zeros(k), np.linspace(0, 1, len(ctrl) - k + 1), np.ones(k)])
    return BSpline(knots, ctrl, k)(np.linspace(0, 1, samples))


# Columns: set these to your table's column names
SOURCE = "Lead lab"  # role: source
SOURCE_GROUP = "Faculty of lead lab"  # role: source_group
TARGET = "Partner lab"  # role: target
TARGET_GROUP = "Faculty of partner lab"  # role: target_group
WEIGHT = "Joint papers"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("coauthorships.csv")
np.random.seed(42)
faculties = {
    "Physics": ["Quantum Optics", "Condensed Matter", "Astrophysics", "Particle Physics", "Biophysics", "Plasma Lab"],
    "Chemistry": [
        "Catalysis",
        "Polymer Chem",
        "Electrochemistry",
        "Organic Synthesis",
        "Spectroscopy",
        "Materials Chem",
    ],
    "Life Sciences": [
        "Genomics",
        "Neurobiology",
        "Microbiology",
        "Plant Biology",
        "Ecology",
        "Cell Biology",
        "Immunology",
    ],
    "Computer Science": [
        "Machine Learning",
        "Robotics",
        "Databases",
        "HCI Lab",
        "Vision Lab",
        "Security Lab",
        "Theory",
    ],
    "Mathematics": ["Statistics", "Numerical Analysis", "Topology", "Optimization", "Probability"],
    "Earth Sciences": ["Climatology", "Seismology", "Oceanography", "Hydrology", "Glaciology", "Geochemistry"],
    "Medicine": ["Cardiology", "Oncology", "Epidemiology", "Radiology", "Pharmacology", "Public Health"],
}
affinity = {  # how often two faculties co-author, relative to the base rate
    ("Physics", "Chemistry"): 5,
    ("Physics", "Mathematics"): 4,
    ("Physics", "Earth Sciences"): 2,
    ("Chemistry", "Life Sciences"): 4,
    ("Chemistry", "Medicine"): 3,
    ("Life Sciences", "Medicine"): 7,
    ("Life Sciences", "Computer Science"): 3,
    ("Computer Science", "Mathematics"): 6,
    ("Computer Science", "Medicine"): 2,
    ("Mathematics", "Earth Sciences"): 3,
    ("Mathematics", "Medicine"): 2,
}
labs = [(lab, fac) for fac, members in faculties.items() for lab in members]
rows = []
for i, (lab_a, fac_a) in enumerate(labs):
    for lab_b, fac_b in labs[i + 1 :]:
        rate = 6 if fac_a == fac_b else affinity.get((fac_a, fac_b), affinity.get((fac_b, fac_a), 0.25))
        if np.random.rand() < 0.07 * rate:
            pair = [(lab_a, fac_a), (lab_b, fac_b)][:: np.random.choice([1, -1])]
            rows.append([pair[0][0], pair[0][1], pair[1][0], pair[1][1], 1 + np.random.poisson(1.6)])
df = pd.DataFrame(rows, columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP, WEIGHT])

# Plot: reads only df and the constants above
links = df.dropna(subset=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP])
leaves = pd.concat(
    [
        links[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
        links[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
    ]
).drop_duplicates()
groups = list(dict.fromkeys(leaves["group"]))
leaves = leaves.assign(order=leaves["group"].map({g: i for i, g in enumerate(groups)})).sort_values(
    ["order", "leaf"], kind="stable"
)
# Faculties colour the links without being a fixed set: the palette repeats past eight groups
group_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}

# Leaf angles: one slot per (group, leaf), plus a gap before each group
slot = np.arange(len(leaves)) + GROUP_GAP * leaves["order"].to_numpy()
angles = np.pi / 2 - 2 * np.pi * slot / (slot.max() + 1 + GROUP_GAP)
leaf_keys = list(zip(leaves["group"], leaves["leaf"], strict=True))
leaf_angle = dict(zip(leaf_keys, angles, strict=True))
leaf_xy = {key: np.array([np.cos(a), np.sin(a)]) for key, a in leaf_angle.items()}
group_angle = {g: np.angle(np.exp(1j * angles[leaves["group"].to_numpy() == g]).mean()) for g in groups}
group_xy = {g: GROUP_RADIUS * np.array([np.cos(a), np.sin(a)]) for g, a in group_angle.items()}

weights = links[WEIGHT].astype(float)
w_min, w_max = np.nanmin(weights), np.nanmax(weights)
w_span = w_max - w_min if w_max > w_min else 1.0

fig = go.Figure()
for (src, src_g, tgt, tgt_g), w in zip(
    links[[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP]].to_numpy(), weights, strict=True
):
    start, end = leaf_xy[(src_g, src)], leaf_xy[(tgt_g, tgt)]
    if src_g == tgt_g:
        ctrl = [start, group_xy[src_g], end]
    else:
        ctrl = [start, group_xy[src_g], np.zeros(2), group_xy[tgt_g], end]
    path = bspline_path(ctrl, BUNDLING)
    width = 0.8 if np.isnan(w) else 0.8 + 3.2 * (w - w_min) / w_span
    weight_text = "n/a" if np.isnan(w) else f"{w:g}"
    fig.add_trace(
        go.Scatter(
            x=path[:, 0],
            y=path[:, 1],
            mode="lines",
            line={
                "color": hex_to_rgba(group_color[src_g], LINK_ALPHA),
                "width": width,
                "shape": "linear",
                "simplify": False,
            },
            legendgroup=str(src_g),
            showlegend=False,
            hovertemplate=f"{src} → {tgt}<br>{WEIGHT}: {weight_text}<extra>{src_g}</extra>",
        )
    )

# Group arcs just outside the leaves
arc_r = 1.035
for g in groups:
    ga = angles[leaves["group"].to_numpy() == g]
    arc = np.linspace(ga.max() + 0.012, ga.min() - 0.012, 120)
    fig.add_trace(
        go.Scatter(
            x=arc_r * np.cos(arc),
            y=arc_r * np.sin(arc),
            mode="lines",
            line={"color": group_color[g], "width": 5, "simplify": False},
            name=str(g),
            legendgroup=str(g),
            hoverinfo="skip",
        )
    )

# Leaf dots on the circle
fig.add_trace(
    go.Scatter(
        x=np.cos(angles),
        y=np.sin(angles),
        mode="markers",
        marker={"size": 7, "color": [group_color[g] for g in leaves["group"]], "line": {"color": PAGE_BG, "width": 1}},
        text=[f"{leaf}<br>{g}" for leaf, g in zip(leaves["leaf"], leaves["group"], strict=True)],
        hovertemplate="%{text}<extra></extra>",
        showlegend=False,
    )
)

# Leaf names outside the circle, rotated to follow the radius; plotly rotates a label
# about its centre, so the centre sits half a (estimated) label length beyond the circle
data_per_px = 2 * AXIS_R / (CANVAS_PX - MARGIN_TOP - MARGIN_BOTTOM)
for (_, leaf), a in leaf_angle.items():
    deg = np.degrees(a)
    right = np.cos(a) >= 0
    label_len = sum(GLYPH_WIDTH.get(ch, 556) for ch in str(leaf)) / 1000 * LABEL_SIZE * data_per_px
    centre_r = 1 + LABEL_GAP + label_len / 2
    fig.add_annotation(
        x=centre_r * np.cos(a),
        y=centre_r * np.sin(a),
        text=str(leaf),
        textangle=-deg if right else 180 - deg,
        xanchor="center",
        yanchor="middle",
        showarrow=False,
        font={"size": LABEL_SIZE, "color": INK_SOFT},
    )

# Style
title = "edge-bundling-hierarchical · python · plotly · anyplot.ai"
subtitle = (
    f"Co-authored papers between {len(leaves)} research labs in {len(groups)} faculties"
    f" · {len(links)} links, coloured by the lead lab's faculty, width = {WEIGHT.lower()}"
)
fig.update_layout(
    autosize=False,
    width=CANVAS_PX,
    height=CANVAS_PX,
    margin={"l": 20, "r": 20, "t": MARGIN_TOP, "b": MARGIN_BOTTOM},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": f"{title}<br><span style='font-size:9px;color:{INK_SOFT}'>{subtitle}</span>",
        "font": {"size": round(16 * min(1.0, 67 / len(title))), "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.95,
        "yanchor": "top",
    },
    xaxis={"visible": False, "range": [-AXIS_R, AXIS_R], "scaleanchor": "y", "scaleratio": 1},
    yaxis={"visible": False, "range": [-AXIS_R, AXIS_R]},
    legend={
        "title": {"text": "Faculty", "font": {"size": 9, "color": INK}},
        "font": {"size": 9, "color": INK_SOFT},
        "bgcolor": "rgba(0,0,0,0)",
        "orientation": "v",
        "x": 0.0,
        "xanchor": "left",
        "tracegroupgap": 0,
        "y": 0.0,
        "yanchor": "bottom",
        "itemwidth": 30,
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
