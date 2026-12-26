"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file from shadowing the installed altair package (same filename as the library).
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not (p and os.path.abspath(p) == _here)]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
EDGE_COLOR = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per club in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Pupil A"  # role: source
TARGET = "Pupil B"  # role: target
SOURCE_CLUB = "Club A"  # role: source_group
TARGET_CLUB = "Club B"  # role: target_group
PUPIL = "Pupil"  # role: extra
CLUB = "Club"  # role: extra
FRIENDS = "Friends"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
# Friendships in one school class: one close group per club, a few pairs across clubs
rng = np.random.default_rng(7)
clubs = {
    "Football": ["Tom", "Leo", "Max", "Jonas", "Ben", "Noah", "Finn"],
    "Choir": ["Mia", "Lena", "Clara", "Ella", "Sofia", "Nora", "Ida"],
    "Theater": ["Hugo", "Zoe", "Emil", "Lotte", "Paul", "Rosa"],
    "Robotics": ["Kai", "Ravi", "Yuki", "Omar", "Eva", "Jan"],
}
core_pairs = {"Football": 12, "Choir": 11, "Theater": 8, "Robotics": 11}  # pairs inside each club's close group
edge_list = []
for club, members in clubs.items():
    has_edge_pupil = club != "Robotics"  # the last pupil of three clubs has just one friend
    core = members[:-1] if has_edge_pupil else members
    pairs = {(core[0], core[i]) for i in range(1, len(core))}  # a hub keeps the group connected
    while len(pairs) < core_pairs[club]:
        a, b = sorted(rng.choice(len(core), size=2, replace=False))
        pairs.add((core[a], core[b]))
    edge_list += sorted(pairs)
    if has_edge_pupil:
        edge_list.append((members[-1], core[0]))
edge_list += [("Leo", "Mia"), ("Clara", "Zoe"), ("Emil", "Kai"), ("Ravi", "Max"), ("Lotte", "Jonas")]
club_of = {pupil: club for club, members in clubs.items() for pupil in members}
df = pd.DataFrame(edge_list, columns=[SOURCE, TARGET])
df[SOURCE_CLUB] = df[SOURCE].map(club_of)
df[TARGET_CLUB] = df[TARGET].map(club_of)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
pupils = (
    pd.concat(
        [
            df[[SOURCE, SOURCE_CLUB]].set_axis([PUPIL, CLUB], axis=1),
            df[[TARGET, TARGET_CLUB]].set_axis([PUPIL, CLUB], axis=1),
        ]
    )
    .drop_duplicates(PUPIL)
    .reset_index(drop=True)
)
n = len(pupils)
index_of = {pupil: idx for idx, pupil in enumerate(pupils[PUPIL])}
src = df[SOURCE].map(index_of).to_numpy()
tgt = df[TARGET].map(index_of).to_numpy()
degree = np.bincount(np.concatenate([src, tgt]), minlength=n)

# Fruchterman-Reingold force-directed layout
layout_rng = np.random.default_rng(30)
positions = layout_rng.random((n, 2)) * 2 - 1
k = 0.5
iterations = 300
for iteration in range(iterations):
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)
    edge_diff = positions[src] - positions[tgt]
    edge_dist = np.maximum(np.linalg.norm(edge_diff, axis=1), 0.01)
    pull = (edge_dist / k)[:, None] * edge_diff
    np.subtract.at(displacement, src, pull)
    np.add.at(displacement, tgt, pull)
    # Lines push away the nodes they do not join, so no line runs behind another node
    seg = positions[tgt] - positions[src]
    t = np.clip(((positions[:, None, :] - positions[src][None]) * seg[None]).sum(axis=2) / (seg**2).sum(axis=1), 0, 1)
    away = positions[:, None, :] - (positions[src][None] + t[:, :, None] * seg[None])
    reach = np.maximum(np.linalg.norm(away, axis=2), 0.01)
    own = (np.arange(n)[:, None] == src[None]) | (np.arange(n)[:, None] == tgt[None])
    push = np.where(own | (reach > 0.45), 0, (0.45 - reach) / reach)
    displacement += 3 * (push[:, :, None] * away).sum(axis=1)
    step = np.linalg.norm(displacement, axis=1, keepdims=True)
    temperature = 0.15 * (1 - iteration / iterations)
    positions += displacement / np.maximum(step, 1e-9) * np.minimum(step, temperature)

# View in Vega pixels: x and y share one scale because the data units are those pixels.
# The numbers are the view that the 800 x 450 fit leaves beside the title and the legends.
VIEW_W, VIEW_H = 680, 390
MARGIN_X, MARGIN_Y = 62, 14
# Turn the widest direction of the layout to the horizontal, then scale both axes alike to fill the view
centred = positions - positions.mean(axis=0)
_, _, axes = np.linalg.svd(centred, full_matrices=False)
rotated = centred @ axes.T
span = rotated.max(axis=0) - rotated.min(axis=0)
unit = min((VIEW_W - 2 * MARGIN_X) / span[0], (VIEW_H - 2 * MARGIN_Y) / span[1])
px = (rotated - (rotated.max(axis=0) + rotated.min(axis=0)) / 2) * unit + [VIEW_W / 2, VIEW_H / 2]

# Node size: area grows with the number of friends
AREA_MIN, AREA_MAX = 110, 460
area = AREA_MIN + (degree - degree.min()) / max(degree.max() - degree.min(), 1) * (AREA_MAX - AREA_MIN)
radius = np.sqrt(area / np.pi) + 1

node_df = pd.DataFrame(
    {PUPIL: pupils[PUPIL], CLUB: pupils[CLUB], FRIENDS: degree, "x": px[:, 0], "y": px[:, 1], "area": area}
)

# Edge segments (long-form, two rows per edge)
edge_df = pd.DataFrame(
    {
        "edge_id": np.repeat(np.arange(len(df)), 2),
        "x": np.column_stack([px[src, 0], px[tgt, 0]]).ravel(),
        "y": np.column_stack([px[src, 1], px[tgt, 1]]).ravel(),
        "order": np.tile([0, 1], len(df)),
    }
)

# Every name sits right beside its node: try eighteen directions around it and keep the one
# that touches the fewest other nodes, names and lines, preferring the side facing away from the club
LABEL_SIZE = 12
along = np.linspace(0, 1, 40)[None, :, None]
edge_points = (px[src][:, None, :] * (1 - along) + px[tgt][:, None, :] * along).reshape(-1, 2)
edge_owner = np.repeat(np.arange(len(df)), 40)
club_centre = node_df.groupby(CLUB)[["x", "y"]].transform("mean").to_numpy()
text_w = node_df[PUPIL].str.len().to_numpy() * LABEL_SIZE * 0.6 + 4
text_h = LABEL_SIZE * 1.25
angles = np.radians(np.arange(0, 360, 20))
placed = []
label_xy = np.zeros((n, 2))
for i in np.argsort(-degree):
    outward = np.arctan2(*(px[i] - club_centre[i])[::-1])
    best = None
    for angle in angles:
        direction = np.array([np.cos(angle), np.sin(angle)])
        anchor = px[i] + direction * (radius[i] + 2)
        centre = anchor + direction * [text_w[i] / 2, text_h / 2]
        lo, hi = centre - [text_w[i] / 2, text_h / 2], centre + [text_w[i] / 2, text_h / 2]
        gap = np.maximum(np.maximum(lo - px, px - hi), 0)
        hits = (np.hypot(gap[:, 0], gap[:, 1]) < radius + 1).sum()
        in_box = ((edge_points >= lo - 1) & (edge_points <= hi + 1)).all(axis=1)
        crossed = np.unique(edge_owner[in_box]).size
        overlaps = sum(
            not (hi[0] < o_lo[0] or lo[0] > o_hi[0] or hi[1] < o_lo[1] or lo[1] > o_hi[1]) for o_lo, o_hi in placed
        )
        outside = (lo < [0, 0]).any() or (hi > [VIEW_W, VIEW_H]).any()
        turn = abs((angle - outward + np.pi) % (2 * np.pi) - np.pi)
        score = hits * 10 + overlaps * 10 + crossed * 12 + outside * 50 + turn
        if best is None or score < best[0]:
            best = (score, centre, lo, hi)
    label_xy[i] = best[1]
    placed.append((best[2], best[3]))
label_df = node_df.assign(x=label_xy[:, 0], y=label_xy[:, 1])

X_SCALE = alt.Scale(domain=[0, VIEW_W], nice=False)
Y_SCALE = alt.Scale(domain=[0, VIEW_H], nice=False)

# Edges layer: thin and quiet so the groups show
edges_chart = (
    alt.Chart(edge_df)
    .mark_line(strokeWidth=1.3, opacity=0.5)
    .encode(
        x=alt.X("x:Q", axis=None, scale=X_SCALE),
        y=alt.Y("y:Q", axis=None, scale=Y_SCALE),
        detail="edge_id:N",
        order="order:O",
        color=alt.value(EDGE_COLOR),
    )
)

# Nodes layer: size is the number of friends, color is the club
nodes_chart = (
    alt.Chart(node_df)
    .mark_circle(stroke=PAGE_BG, strokeWidth=1.8, opacity=1)
    .encode(
        x=alt.X("x:Q", axis=None, scale=X_SCALE),
        y=alt.Y("y:Q", axis=None, scale=Y_SCALE),
        size=alt.Size(
            FRIENDS.translate(ESCAPE),
            type="quantitative",
            title=FRIENDS,
            scale=alt.Scale(type="linear", zero=False, domain=[degree.min(), degree.max()], range=[AREA_MIN, AREA_MAX]),
            legend=alt.Legend(
                titleFontSize=12,
                labelFontSize=12,
                symbolFillColor=INK_SOFT,
                values=np.unique(np.linspace(degree.min(), degree.max(), 4).round()).tolist(),
            ),
        ),
        color=alt.Color(
            CLUB.translate(ESCAPE),
            type="nominal",
            title=CLUB,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=12, labelFontSize=12, symbolSize=140),
        ),
        tooltip=[
            alt.Tooltip(PUPIL.translate(ESCAPE), type="nominal", title=PUPIL),
            alt.Tooltip(CLUB.translate(ESCAPE), type="nominal", title=CLUB),
            alt.Tooltip(FRIENDS.translate(ESCAPE), type="quantitative", title=FRIENDS),
        ],
    )
)

# Names: a page-colored halo layer under the ink layer keeps them readable where lines pass
name_encoding = {
    "x": alt.X("x:Q", axis=None, scale=X_SCALE),
    "y": alt.Y("y:Q", axis=None, scale=Y_SCALE),
    "text": alt.Text(PUPIL.translate(ESCAPE), type="nominal"),
}
name_halo = (
    alt.Chart(label_df)
    .mark_text(fontSize=LABEL_SIZE, fontWeight="bold", color=PAGE_BG, stroke=PAGE_BG, strokeWidth=4, strokeOpacity=0.9)
    .encode(**name_encoding)
)
names = alt.Chart(label_df).mark_text(fontSize=LABEL_SIZE, fontWeight="bold", color=INK).encode(**name_encoding)

chart = (
    alt.layer(edges_chart, nodes_chart, name_halo, names)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "network-force-directed · python · altair · anyplot.ai",
            subtitle="Each line joins two pupils who name each other as friends",
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8, cornerRadius=4
    )
)

# Save PNG (3200 x 1800) and the interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
