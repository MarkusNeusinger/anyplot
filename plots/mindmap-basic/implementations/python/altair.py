""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import math
import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per main branch, in sibling order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout in view pixels of the fitted 800 x 450 chart (title takes the rest)
VIEW_W, VIEW_H = 780, 395
GAP_ROOT, GAP_NODE = 24, 18  # horizontal room for the curve into a node
BRANCH_GAP = 0.6  # extra slots between neighbouring main branches
CURVE_STEPS = 28

# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent
LABEL = "Label"  # role: label
SIBLING_ORDER = "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("ideas.csv")
rows = [
    ("wetland", "", "Wetland restoration", None),
    ("plants", "wetland", "Plants", 1),
    ("sedges", "plants", "Native sedges", 1),
    ("invasives", "plants", "Remove invasives", 2),
    ("loosestrife", "invasives", "Loosestrife", 1),
    ("canary_grass", "invasives", "Reed canary grass", 2),
    ("seed_bank", "plants", "Seed bank", 3),
    ("wildlife", "wetland", "Wildlife", 2),
    ("nesting", "wildlife", "Nesting birds", 1),
    ("herons", "nesting", "Herons", 1),
    ("warblers", "nesting", "Reed warblers", 2),
    ("amphibians", "wildlife", "Amphibians", 2),
    ("dragonflies", "wildlife", "Dragonflies", 3),
    ("otters", "wildlife", "Otters", 4),
    ("water", "wetland", "Water", 3),
    ("water_table", "water", "Raise water table", 1),
    ("ditches", "water", "Clear ditches", 2),
    ("quality", "water", "Quality tests", 3),
    ("nitrate", "quality", "Nitrate", 1),
    ("oxygen", "quality", "Oxygen", 2),
    ("soil", "wetland", "Soil", 4),
    ("peat", "soil", "Peat depth", 1),
    ("erosion", "soil", "Erosion control", 2),
    ("threats", "wetland", "Threats", 5),
    ("runoff", "threats", "Farm runoff", 1),
    ("drought", "threats", "Drought", 2),
    ("disturbance", "threats", "Disturbance", 3),
    ("dogs", "disturbance", "Dogs off leash", 1),
    ("boats", "disturbance", "Boats", 2),
    ("monitoring", "wetland", "Monitoring", 6),
    ("bird_counts", "monitoring", "Bird counts", 1),
    ("camera_traps", "monitoring", "Camera traps", 2),
    ("drones", "monitoring", "Drone surveys", 3),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])
df[SIBLING_ORDER] = df[SIBLING_ORDER].astype("Int64")

# Plot: reads only df and the constants above
ids = df[NODE].astype("string").fillna("").str.strip()
raw_parent = df[PARENT].astype("string").fillna("").str.strip()
root_id = ids[raw_parent == ""].iloc[0] if (raw_parent == "").any() else ids.iloc[0]
parent = raw_parent.where(raw_parent.isin(set(ids)) & (raw_parent != ids), root_id)  # orphans join the root
parent[ids == root_id] = ""
tree = pd.DataFrame(
    {
        "id": ids,
        "parent": parent,
        "label": df[LABEL].astype("string").fillna(ids),
        "order": pd.to_numeric(df[SIBLING_ORDER], errors="coerce").astype(float),
        "row": np.arange(len(df)),
    }
).drop_duplicates("id")
ordered = tree.sort_values(["order", "row"], na_position="last", kind="stable")
children = {pid: list(g["id"]) for pid, g in ordered.groupby("parent", sort=False)}
label_of = dict(zip(tree["id"], tree["label"], strict=True))
parent_of = dict(zip(tree["id"], tree["parent"], strict=True))

# Split the main branches over both sides, clockwise: right side top to bottom, left side bottom to top
mains = children.get(root_id, [])
n_right = math.ceil(len(mains) / 2)
sides = {1: mains[:n_right], -1: mains[n_right:][::-1]}

# Walk each side top to bottom: leaves get consecutive slots, parents sit between their children
info, slot_of = {}, {}
side_slots = {}
for sign, branches in sides.items():
    slot = 0.0
    for b_index, main in enumerate(branches):
        if b_index:
            slot += BRANCH_GAP
        stack, preorder = [(main, 1)], []
        while stack:
            node, depth = stack.pop()
            if node in info:
                continue
            info[node] = {"depth": depth, "side": sign, "branch": main}
            preorder.append(node)
            kids = children.get(node, [])
            if not kids:
                slot_of[node] = slot
                slot += 1
            stack.extend((kid, depth + 1) for kid in reversed(kids))
        for node in reversed(preorder):
            kids = [k for k in children.get(node, []) if k in slot_of]
            if kids:
                slot_of[node] = (slot_of[kids[0]] + slot_of[kids[-1]]) / 2
            slot_of.setdefault(node, slot)
    side_slots[sign] = slot

# Sizes by depth: text and lines get smaller toward the outside
depths = range(1, len(tree) + 1)
font_of = {d: max(11.0, 14.0 - 2.5 * (d - 1)) for d in depths}
width_of = {d: max(1.2, 6.5 * 0.52 ** (d - 1)) for d in depths}
root_font = 15.0
root_half_w = len(label_of[root_id]) * root_font * 0.30 + 14
root_half_h = root_font * 0.9 + 4

# Horizontal positions: a node's underline starts after its curve and is as long as its label
slot_px = min(30.0, (VIEW_H - 24) / max(1.0, max(side_slots.values(), default=1.0)))
for node in sorted(info, key=lambda n: info[n]["depth"]):
    rec = info[node]
    depth, sign = rec["depth"], rec["side"]
    text_w = len(label_of[node]) * font_of[depth] * (0.58 if depth == 1 else 0.52) + 6
    rec["x0"] = root_half_w + GAP_ROOT if depth == 1 else info[parent_of[node]]["x1"] + GAP_NODE
    rec["x1"] = rec["x0"] + text_w
    rec["y"] = (side_slots[sign] - 1) / 2 * slot_px - slot_of[node] * slot_px

# Fit the layout into the view: one unit stays one pixel unless the tree is too large
half_x = max((r["x1"] for r in info.values()), default=root_half_w) + 8
half_y = max((abs(r["y"]) for r in info.values()), default=root_half_h) + 20
k = max(1.0, half_x / (VIEW_W / 2), half_y / (VIEW_H / 2))
x_dom = [-VIEW_W / 2 * k, VIEW_W / 2 * k]
y_dom = [-VIEW_H / 2 * k, VIEW_H / 2 * k]

# Each edge is a smooth cubic curve from the parent's end into the child, then the child's underline
t = np.linspace(0, 1, CURVE_STEPS)
paths, labels = [], []
branch_names = [label_of[m] for m in mains]
for node, rec in info.items():
    sign, depth = rec["side"], rec["depth"]
    if depth == 1:
        sx, sy = root_half_w * 0.5, 0.0
    else:
        par = info[parent_of[node]]
        sx, sy = par["x1"], par["y"]
    ex, ey = rec["x0"], rec["y"]
    dx = ex - sx
    bx = (1 - t) ** 3 * sx + 3 * (1 - t) ** 2 * t * (sx + dx * 0.55) + 3 * (1 - t) * t**2 * (ex - dx * 0.55) + t**3 * ex
    by = (1 - t) ** 3 * sy + 3 * (1 - t) ** 2 * t * sy + 3 * (1 - t) * t**2 * ey + t**3 * ey
    xs = np.append(bx, rec["x1"]) * sign
    ys = np.append(by, ey)
    paths.append(
        pd.DataFrame(
            {
                "x": xs,
                "y": ys,
                "step": np.arange(len(xs)),
                "edge": node,
                "branch": label_of[rec["branch"]],
                "width": width_of[depth],
                "idea": label_of[node],
            }
        )
    )
    labels.append(
        {
            "x": (rec["x0"] + 4) * sign,
            "y": ey,
            "label": label_of[node],
            "branch": label_of[rec["branch"]],
            "depth": depth,
            "side": sign,
            "size": font_of[depth] / k,
        }
    )
edges = pd.concat(paths, ignore_index=True) if paths else pd.DataFrame(columns=["x", "y", "step", "edge", "branch"])
label_df = pd.DataFrame(labels, columns=["x", "y", "label", "branch", "depth", "side", "size"])

x_scale = alt.Scale(domain=x_dom, nice=False, zero=False)
y_scale = alt.Scale(domain=y_dom, nice=False, zero=False)
x_enc = alt.X("x", type="quantitative", axis=None, scale=x_scale)
y_enc = alt.Y("y", type="quantitative", axis=None, scale=y_scale)
branch_color = alt.Color(
    "branch",
    type="nominal",
    legend=None,
    sort=branch_names,
    scale=alt.Scale(domain=branch_names, range=IMPRINT_PALETTE),
)

lines = (
    alt.Chart(edges)
    .mark_line(strokeCap="round", strokeJoin="round", interpolate="linear")
    .encode(
        x=x_enc,
        y=y_enc,
        detail="edge:N",
        order="step:Q",
        color=branch_color,
        strokeWidth=alt.StrokeWidth("width", type="quantitative", scale=None),
        tooltip=[alt.Tooltip("idea", title=LABEL), alt.Tooltip("branch", title="Main branch")],
    )
)

text_layers = []
for sign, align in ((1, "left"), (-1, "right")):
    for is_main in (True, False):
        part = label_df[(label_df["side"] == sign) & ((label_df["depth"] == 1) == is_main)]
        text_layers.append(
            alt.Chart(part)
            .mark_text(align=align, baseline="bottom", dy=-4 / k, color=INK, fontWeight="bold" if is_main else "normal")
            .encode(
                x=x_enc,
                y=y_enc,
                text="label:N",
                size=alt.Size("size", type="quantitative", scale=None),
                tooltip=[alt.Tooltip("label", title=LABEL), alt.Tooltip("branch", title="Main branch")],
            )
        )

root_df = pd.DataFrame(
    {
        "x": [-root_half_w],
        "x2": [root_half_w],
        "y": [-root_half_h],
        "y2": [root_half_h],
        "cx": [0.0],
        "cy": [0.0],
        "label": [label_of[root_id]],
    }
)
root_box = (
    alt.Chart(root_df)
    .mark_rect(cornerRadius=14 / k, fill=INK, stroke=INK)
    .encode(x=x_enc, x2="x2", y=y_enc, y2="y2", tooltip=[alt.Tooltip("label", title=LABEL)])
)
root_text = (
    alt.Chart(root_df)
    .mark_text(fontSize=root_font / k, fontWeight="bold", color=PAGE_BG, baseline="middle")
    .encode(
        x=alt.X("cx", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("cy", type="quantitative", scale=y_scale, axis=None),
        text="label:N",
    )
)

chart = (
    alt.layer(lines, *text_layers, root_box, root_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "mindmap-basic · python · altair · anyplot.ai", fontSize=16, fontWeight="normal", anchor="middle"
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
)

# Save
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
