"""anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "District A"  # role: source
TARGET = "District B"  # role: target
WEIGHT = "Passengers"  # role: weight
SOURCE_GROUP = "District A type"  # role: source_group
TARGET_GROUP = "District B type"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("bus_trips.csv")
type_of = {
    "Old Market": "Center",
    "Crown Square": "Center",
    "Harbor Gate": "Center",
    "Mill Campus": "Work and study",
    "Tech Park": "Work and study",
    "Rail Yards": "Work and study",
    "Hospital Row": "Work and study",
    "North Works": "Work and study",
    "Elm Hill": "Housing",
    "Birchfield": "Housing",
    "Lakeside": "Housing",
    "Orchard Way": "Housing",
    "Westmere": "Housing",
    "Kestrel Heights": "Housing",
    "Southgate": "Housing",
}
edges = [
    ("Elm Hill", "Old Market", 5200),
    ("Birchfield", "Mill Campus", 4700),
    ("Lakeside", "Crown Square", 3900),
    ("Orchard Way", "Tech Park", 3300),
    ("Westmere", "Old Market", 2100),
    ("Kestrel Heights", "North Works", 2600),
    ("Southgate", "Harbor Gate", 1800),
    ("Old Market", "Crown Square", 3600),
    ("Old Market", "Harbor Gate", 1400),
    ("Crown Square", "Harbor Gate", 950),
    ("Old Market", "Mill Campus", 2400),
    ("Crown Square", "Tech Park", 1700),
    ("Harbor Gate", "Rail Yards", 1250),
    ("Mill Campus", "Tech Park", 780),
    ("Mill Campus", "Hospital Row", 640),
    ("Tech Park", "Rail Yards", 520),
    ("Rail Yards", "North Works", 900),
    ("Hospital Row", "Crown Square", 1100),
    ("Elm Hill", "Birchfield", 420),
    ("Birchfield", "Lakeside", 350),
    ("Lakeside", "Orchard Way", 290),
    ("Westmere", "Elm Hill", 610),
    ("Southgate", "Kestrel Heights", 330),
    ("Kestrel Heights", "Rail Yards", 480),
    ("Westmere", "Hospital Row", 1300),
    ("Orchard Way", "Crown Square", 560),
    ("Southgate", "Rail Yards", 250),
    ("Birchfield", "Old Market", 880),
]
df = pd.DataFrame(edges, columns=[SOURCE, TARGET, WEIGHT])
df[SOURCE_GROUP] = df[SOURCE].map(type_of)
df[TARGET_GROUP] = df[TARGET].map(type_of)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TOTAL = "Total passengers"
REGION = "District type"
NODE = "District"
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis([NODE, REGION], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis([NODE, REGION], axis=1),
    ]
)
nodes = ends.drop_duplicates(NODE).reset_index(drop=True)
regions = list(dict.fromkeys(nodes[REGION]))
names = list(nodes[NODE])
index = {name: i for i, name in enumerate(names)}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
w = df[WEIGHT].to_numpy(dtype=float)
n = len(names)

# Weighted degree: sum of the weights of every edge at a node
strength = np.zeros(n)
np.add.at(strength, src, w)
np.add.at(strength, tgt, w)

# Drawing area in view pixels, used to judge distances between nodes, edges and labels
PLOT_W, PLOT_H = 660.0, 395.0
X_SPAN, Y_SPAN = 1.35, 1.2
node_r = np.sqrt((150 + (strength - strength.min()) / np.ptp(strength) * 750) / np.pi)
scale_px = np.array([PLOT_W / (2 * X_SPAN), PLOT_H / (2 * Y_SPAN)])
w_rel = w / np.nanmax(w)
steps = 200
k = 0.3

best_cost, pos = np.inf, None
for seed in range(40):
    # Force-directed layout (Fruchterman-Reingold), attraction scaled by edge weight
    cand = np.random.default_rng(seed).random((n, 2)) * 2 - 1
    for it in range(steps):
        delta = cand[:, None, :] - cand[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
        disp = ((delta / dist[..., None]) * (k * k / dist)[..., None]).sum(axis=1)
        for s, t, wr in zip(src, tgt, w_rel, strict=True):
            d = cand[s] - cand[t]
            dd = max(np.linalg.norm(d), 0.01)
            pull = (d / dd) * dd * dd / k * (0.25 + 0.5 * wr)
            disp[s] -= pull
            disp[t] += pull
        length = np.maximum(np.linalg.norm(disp, axis=1), 0.01)
        temp = 0.1 * (1 - it / steps)
        cand += (disp / length[:, None]) * np.minimum(length, temp)[:, None]
        cand = np.clip(cand, -1, 1)
    cand = (cand - cand.min(axis=0)) / np.ptp(cand, axis=0) * 2 - 1
    px = cand * scale_px
    # Penalty: an edge passing behind a node it does not join, or two touching nodes
    cost = 0.0
    for s, t in zip(src, tgt, strict=True):
        seg = px[t] - px[s]
        frac = np.clip(((px - px[s]) @ seg) / (seg @ seg), 0, 1)
        gap = np.linalg.norm(px - (px[s] + frac[:, None] * seg), axis=1) - node_r - 5
        gap[[s, t]] = 1
        cost += 10 * (gap < 0).sum()
    pair_gap = np.linalg.norm(px[:, None] - px[None, :], axis=2) - node_r[:, None] - node_r[None, :] - 8
    cost += 10 * (np.triu(pair_gap < 0, 1)).sum()
    if cost < best_cost:
        best_cost, pos = cost, cand
px = pos * scale_px

# Label placement: each name beside its node, away from nodes, edges and other labels
FONT_PX = 11
placed = []
label_xy = np.zeros((n, 2))
sample = np.concatenate(
    [px[s] + (px[t] - px[s]) * f for s, t in zip(src, tgt, strict=True) for f in [np.linspace(0, 1, 60)[:, None]]]
).reshape(-1, 2)
edge_pad = np.repeat(1 + 6 * w_rel, 60)
for i in np.argsort(-strength):
    half_w = len(str(names[i])) * FONT_PX * 0.27 + 2
    half_h = FONT_PX * 0.5 + 2
    best = (np.inf, px[i])
    for angle in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        for gap in (5, 12):
            reach = node_r[i] + gap
            centre = px[i] + np.array([np.cos(angle) * (reach + half_w), -np.sin(angle) * (reach + half_h)])
            near = np.abs(sample - centre) < np.array([half_w, half_h])[None, :] + edge_pad[:, None] / 2
            cost = near.all(axis=1).sum() * 40
            dx = np.maximum(np.abs(px - centre) - np.array([half_w, half_h]), 0)
            cost += 50 * ((np.linalg.norm(dx, axis=1) < node_r + 2).sum() - 0)
            for c, hw in placed:
                cost += 50 * float(np.all(np.abs(c - centre) < np.array([hw + half_w, half_h * 2])))
            out = max(0, half_w - centre[0] - PLOT_W / 2 + 0) + max(0, centre[0] + half_w - PLOT_W / 2)
            out += max(0, centre[1] + half_h - PLOT_H / 2) + max(0, -centre[1] + half_h - PLOT_H / 2)
            cost += 5 * out + gap * 0.05 + abs(np.sin(angle)) * 0.5
            if cost < best[0]:
                best = (cost, centre)
    label_xy[i] = best[1]
    placed.append((best[1], half_w))
label_xy = label_xy / scale_px

node_df = pd.DataFrame(
    {
        NODE: names,
        REGION: nodes[REGION],
        TOTAL: strength,
        "x": pos[:, 0],
        "y": pos[:, 1],
        "lx": label_xy[:, 0],
        "ly": label_xy[:, 1],
    }
)
# One drawn edge per district pair: both directions summed
pair = (
    pd.DataFrame({"a": np.minimum(src, tgt), "b": np.maximum(src, tgt), WEIGHT: w})
    .groupby(["a", "b"], as_index=False)
    .sum()
)
edge_df = pd.DataFrame(
    {
        SOURCE: [names[a] for a in pair["a"]],
        TARGET: [names[b] for b in pair["b"]],
        WEIGHT: pair[WEIGHT],
        "x": pos[pair["a"], 0],
        "y": pos[pair["a"], 1],
        "x2": pos[pair["b"], 0],
        "y2": pos[pair["b"], 1],
    }
)

x_scale = alt.Scale(domain=[-X_SPAN, X_SPAN])
y_scale = alt.Scale(domain=[-Y_SPAN, Y_SPAN])
legend_style = {"titleFontSize": 12, "labelFontSize": 11, "offset": 6, "padding": 6}

edge_layer = (
    alt.Chart(edge_df)
    .mark_rule(opacity=0.45, strokeCap="round")
    .encode(
        x=alt.X("x", type="quantitative", axis=None, scale=x_scale),
        y=alt.Y("y", type="quantitative", axis=None, scale=y_scale),
        x2="x2",
        y2="y2",
        strokeWidth=alt.StrokeWidth(
            WEIGHT.translate(ESCAPE),
            type="quantitative",
            title=WEIGHT,
            scale=alt.Scale(domain=[float(edge_df[WEIGHT].min()), float(edge_df[WEIGHT].max())], range=[1, 7]),
            legend=alt.Legend(**legend_style, symbolStrokeColor=INK_SOFT, symbolType="stroke"),
        ),
        color=alt.value(INK_SOFT),
        tooltip=[
            alt.Tooltip(SOURCE.translate(ESCAPE), title=SOURCE),
            alt.Tooltip(TARGET.translate(ESCAPE), title=TARGET),
            alt.Tooltip(WEIGHT.translate(ESCAPE), title=WEIGHT, format=","),
        ],
    )
)

node_layer = (
    alt.Chart(node_df)
    .mark_circle(stroke=INK_SOFT, strokeWidth=1, opacity=1)
    .encode(
        x=alt.X("x", type="quantitative", axis=None, scale=x_scale),
        y=alt.Y("y", type="quantitative", axis=None, scale=y_scale),
        size=alt.Size(
            TOTAL.translate(ESCAPE),
            type="quantitative",
            title="Total passengers",
            scale=alt.Scale(domain=[float(strength.min()), float(strength.max())], range=[150, 900]),
            legend=alt.Legend(**legend_style, symbolFillColor=INK_SOFT),
        ),
        color=alt.Color(
            REGION.translate(ESCAPE),
            type="nominal",
            title=REGION,
            sort=None,
            scale=alt.Scale(domain=regions, range=IMPRINT_PALETTE),
            legend=alt.Legend(**legend_style, symbolSize=200),
        ),
        tooltip=[alt.Tooltip(NODE.translate(ESCAPE), title=NODE), alt.Tooltip(REGION.translate(ESCAPE), title=REGION)],
    )
)

label_encoding = {
    "x": alt.X("lx", type="quantitative", axis=None, scale=x_scale),
    "y": alt.Y("ly", type="quantitative", axis=None, scale=y_scale),
    "text": alt.Text(NODE.translate(ESCAPE), type="nominal"),
}
halo_layer = (
    alt.Chart(node_df)
    .mark_text(
        fontSize=11, fontWeight="bold", align="center", color=PAGE_BG, stroke=PAGE_BG, strokeWidth=4, strokeOpacity=0.9
    )
    .encode(**label_encoding)
)
label_layer = (
    alt.Chart(node_df).mark_text(fontSize=11, fontWeight="bold", align="center", color=INK).encode(**label_encoding)
)

chart = (
    (edge_layer + node_layer + halo_layer + label_layer)
    .resolve_scale(size="independent", strokeWidth="independent", color="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "Weekday bus passengers · network-weighted · python · altair · anyplot.ai",
            fontSize=15,
            anchor="middle",
            color=INK,
            subtitle="Edge thickness shows bilateral passengers; node size shows total passengers",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
