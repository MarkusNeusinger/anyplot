""" anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.interpolate import BSpline


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BUNDLING = 0.85  # 0 = straight lines, 1 = curves pass exactly through the hierarchy
GROUP_RADIUS = 0.55  # radius of the group level of the hierarchy (leaves sit on radius 1)
GAP_SLOTS = 1.6  # empty leaf slots between two groups on the circle
CURVE_STEPS = 48  # sample points along each bundled curve
VIEW_ASPECT = 1.17  # view width / height once the title and the legends take their rows

# Columns: set these to your table's column names
SOURCE = "Citing topic"  # role: source
SOURCE_GROUP = "Citing subfield"  # role: source_group
TARGET = "Cited topic"  # role: target
TARGET_GROUP = "Cited subfield"  # role: target_group
WEIGHT = "Shared citations"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("citations.csv")
np.random.seed(42)
topics = {
    "Cosmology": [
        "CMB anisotropy",
        "Dark energy",
        "Inflation",
        "Baryon acoustics",
        "Dark matter halos",
        "Reionization",
        "Weak lensing",
        "Cosmic web",
    ],
    "Galaxies": [
        "Galaxy mergers",
        "AGN feedback",
        "Star formation",
        "Galactic dynamics",
        "Dwarf galaxies",
        "Quasars",
        "Galaxy clusters",
        "Spiral arms",
    ],
    "Stellar Physics": [
        "Stellar evolution",
        "Supernovae",
        "White dwarfs",
        "Asteroseismology",
        "Binary stars",
        "Stellar winds",
        "Red giants",
    ],
    "Planetary Science": [
        "Exoplanet transits",
        "Protoplanetary disks",
        "Planet atmospheres",
        "Radial velocity",
        "Hot Jupiters",
        "Habitable zones",
        "Debris disks",
    ],
    "High-Energy Astro": [
        "Gamma-ray bursts",
        "Black hole accretion",
        "Cosmic rays",
        "Gravitational waves",
        "Pulsars",
        "Neutron stars",
        "Magnetars",
        "Neutrinos",
    ],
    "Instrumentation": [
        "Adaptive optics",
        "Interferometry",
        "CCD detectors",
        "Spectrographs",
        "Radio arrays",
        "Space telescopes",
        "Sky surveys",
    ],
}
fields = list(topics)
# how often a subfield cites another one (rows cite, columns are cited)
affinity = np.array(
    [
        [3.0, 2.5, 0.3, 0.1, 1.2, 0.8],
        [2.5, 3.0, 1.0, 0.2, 1.5, 0.8],
        [0.3, 1.0, 3.0, 1.8, 2.0, 0.6],
        [0.1, 0.2, 1.8, 3.0, 0.2, 1.4],
        [1.0, 1.5, 2.2, 0.2, 3.0, 0.9],
        [0.9, 0.9, 0.6, 1.4, 1.0, 1.5],
    ]
)
pair_prob = affinity / affinity.sum()
rows = []
seen = set()
while len(rows) < 190:
    i, j = np.unravel_index(np.random.choice(pair_prob.size, p=pair_prob.ravel()), pair_prob.shape)
    citing = np.random.choice(topics[fields[i]])
    cited = np.random.choice(topics[fields[j]])
    if citing == cited or (citing, cited) in seen:
        continue
    seen.add((citing, cited))
    rows.append((citing, fields[i], cited, fields[j], int(np.random.choice([1, 1, 1, 2, 2, 3, 4, 6]))))
df = pd.DataFrame(rows, columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP, WEIGHT])

# Plot: reads only df and the constants above
links = df.dropna(subset=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP]).reset_index(drop=True)
leaves = (
    pd.concat(
        [
            links[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
            links[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
        ]
    )
    .astype(str)
    .drop_duplicates("leaf")
)
groups = list(dict.fromkeys(leaves["group"]))
leaves = leaves.assign(order=leaves["group"].map({g: k for k, g in enumerate(groups)})).sort_values(
    "order", kind="stable"
)

# Leaf angles: groups side by side on the circle, with a gap before each group
slot = np.arange(len(leaves)) + GAP_SLOTS * leaves["order"].to_numpy()
theta = np.pi / 2 - 2 * np.pi * slot / (len(leaves) + GAP_SLOTS * len(groups))
leaves = leaves.assign(theta=theta, x=np.cos(theta), y=np.sin(theta)).set_index("leaf")
group_theta = leaves.groupby("group", sort=False)["theta"].mean()
group_xy = {g: GROUP_RADIUS * np.array([np.cos(t), np.sin(t)]) for g, t in group_theta.items()}

# Bundled curves: B-spline through leaf, group, center, group, leaf, straightened by BUNDLING
curve_rows = []
weights = pd.to_numeric(links[WEIGHT], errors="coerce")
for link_id, link in links.iterrows():
    src, dst = leaves.loc[str(link[SOURCE])], leaves.loc[str(link[TARGET])]
    start, end = src[["x", "y"]].to_numpy(float), dst[["x", "y"]].to_numpy(float)
    if src["group"] == dst["group"]:
        path = [start, group_xy[src["group"]], end]
    else:
        path = [start, group_xy[src["group"]], np.zeros(2), group_xy[dst["group"]], end]
    ctrl = np.array(path)
    straight = start + np.linspace(0, 1, len(ctrl))[:, None] * (end - start)
    ctrl = BUNDLING * ctrl + (1 - BUNDLING) * straight
    degree = min(3, len(ctrl) - 1)
    knots = np.concatenate([np.zeros(degree), np.linspace(0, 1, len(ctrl) - degree + 1), np.ones(degree)])
    points = BSpline(knots, ctrl, degree)(np.linspace(0, 1, CURVE_STEPS))
    for step, (px, py) in enumerate(points):
        curve_rows.append(
            {
                "link": link_id,
                "step": step,
                "x": px,
                "y": py,
                "group": src["group"],
                "source": link[SOURCE],
                "target": link[TARGET],
                "weight": weights[link_id],
            }
        )
curves = pd.DataFrame(curve_rows)

# Group arcs just outside the leaves, and the leaf labels rotated along the radius
arc_rows = []
for group, members in leaves.groupby("group", sort=False):
    for t in np.linspace(members["theta"].max() + 0.02, members["theta"].min() - 0.02, 30):
        arc_rows.append({"group": group, "x": 1.035 * np.cos(t), "y": 1.035 * np.sin(t), "t": t})
arcs = pd.DataFrame(arc_rows)

labels = leaves.reset_index()
degrees = np.degrees(labels["theta"])
right_side = np.cos(labels["theta"]) >= 0
labels = labels.assign(
    lx=1.07 * labels["x"],
    ly=1.07 * labels["y"],
    angle=np.where(right_side, -degrees, 180 - degrees),
    side=np.where(right_side, "right", "left"),
)

# Square view: the domain leaves room for the longest leaf name outside the circle
reach = 1.1 + 0.028 * labels["leaf"].str.len().max()
x_scale = alt.Scale(domain=[-reach * VIEW_ASPECT, reach * VIEW_ASPECT], nice=False)
y_scale = alt.Scale(domain=[-reach, reach], nice=False)
no_axis = {"axis": None}
# Width key: lightest, middle and heaviest weight, so it fits in one row next to the group legend
weight_keys = sorted({round(float(w), 1) for w in np.linspace(weights.min(), weights.max(), 3)})
color = alt.Color(
    "group:N",
    title=SOURCE_GROUP,
    scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE),
    legend=alt.Legend(columns=2, symbolStrokeWidth=4),
)

bundles = (
    alt.Chart(curves)
    .mark_line(opacity=0.38, strokeCap="round", interpolate="linear")
    .encode(
        x=alt.X("x:Q", scale=x_scale, **no_axis),
        y=alt.Y("y:Q", scale=y_scale, **no_axis),
        detail="link:N",
        order="step:Q",
        color=color,
        strokeWidth=alt.StrokeWidth(
            "weight:Q",
            title=WEIGHT,
            scale=alt.Scale(range=[0.6, 3.2]),
            legend=alt.Legend(
                columns=len(weight_keys), values=weight_keys, columnPadding=30, symbolStrokeColor=INK_SOFT
            ),
        ),
        tooltip=[
            alt.Tooltip("source:N", title=SOURCE),
            alt.Tooltip("target:N", title=TARGET),
            alt.Tooltip("weight:Q", title=WEIGHT),
        ],
    )
)

group_arcs = (
    alt.Chart(arcs)
    .mark_line(strokeWidth=4.5, strokeCap="round")
    .encode(
        x=alt.X("x:Q", scale=x_scale, **no_axis),
        y=alt.Y("y:Q", scale=y_scale, **no_axis),
        detail="group:N",
        order=alt.Order("t:Q", sort="descending"),
        color=color,
    )
)

leaf_dots = (
    alt.Chart(labels)
    .mark_circle(size=28, opacity=1, stroke=PAGE_BG, strokeWidth=0.6)
    .encode(
        x=alt.X("x:Q", scale=x_scale, **no_axis),
        y=alt.Y("y:Q", scale=y_scale, **no_axis),
        color=color,
        tooltip=[alt.Tooltip("leaf:N", title=SOURCE), alt.Tooltip("group:N", title=SOURCE_GROUP)],
    )
)

leaf_labels = [
    alt.Chart(labels[labels["side"] == side])
    .mark_text(align=align, baseline="middle", fontSize=10, color=INK_SOFT)
    .encode(
        x=alt.X("lx:Q", scale=x_scale, **no_axis),
        y=alt.Y("ly:Q", scale=y_scale, **no_axis),
        text="leaf:N",
        angle=alt.Angle("angle:Q", scale=None),
    )
    for side, align in (("right", "left"), ("left", "right"))
]

title = "Citations between Astronomy Topics · edge-bundling-hierarchical · python · altair · anyplot.ai"
chart = (
    alt.layer(bundles, group_arcs, leaf_dots, *leaf_labels)
    .properties(
        width=600,
        height=600,
        background=PAGE_BG,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title)))),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK, anchor="middle", fontWeight="normal")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        cornerRadius=4,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        orient="bottom",
        titleOrient="left",
        symbolType="stroke",
        symbolSize=300,
        symbolOpacity=1,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
