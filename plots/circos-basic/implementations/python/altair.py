""" anyplot.ai
circos-basic: Circos Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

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

# Imprint palette: all eight positions, one per module in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source module"  # role: source
TARGET = "Target module"  # role: target
VALUE = "Dependencies"  # role: value
SOURCE_SIZE = "Source module size"  # role: segment_size
TARGET_SIZE = "Target module size"  # role: extra
SOURCE_TRACK = "Activity"  # role: track_data
TARGET_TRACK = "Target activity"  # role: extra

# Data: replace with your own edge list (source, target, value) that also carries each end's
# segment size and inner-track value
np.random.seed(42)
sizes = dict(
    zip(
        ["Core", "API", "Database", "Auth", "Cache", "Queue", "Logger", "Config"],
        [25, 20, 18, 15, 12, 10, 8, 6],
        strict=True,
    )
)
tracks = dict(zip(sizes, np.random.uniform(0.3, 1.0, len(sizes)), strict=True))
df = pd.DataFrame(
    [
        ("Core", "API", 15),
        ("Core", "Database", 12),
        ("Core", "Logger", 8),
        ("API", "Auth", 10),
        ("API", "Cache", 8),
        ("Database", "Cache", 6),
        ("Database", "Logger", 5),
        ("Auth", "Logger", 4),
        ("Queue", "Logger", 7),
        ("Queue", "Database", 5),
        ("Config", "Core", 9),
        ("Config", "Logger", 3),
        ("Cache", "Logger", 4),
        ("API", "Queue", 6),
    ],
    columns=[SOURCE, TARGET, VALUE],
)
df[SOURCE_SIZE] = df[SOURCE].map(sizes)
df[TARGET_SIZE] = df[TARGET].map(sizes)
df[SOURCE_TRACK] = df[SOURCE].map(tracks)
df[TARGET_TRACK] = df[TARGET].map(tracks)

# Plot: geometry is derived from df
# One row per module (largest first), collected from both ends of every edge
ends = [(SOURCE, SOURCE_SIZE, SOURCE_TRACK), (TARGET, TARGET_SIZE, TARGET_TRACK)]
nodes = (
    pd.concat([df[list(cols)].set_axis(["segment", "size", "track"], axis=1) for cols in ends])
    .drop_duplicates("segment")
    .sort_values("size", ascending=False, kind="stable")
    .reset_index(drop=True)
)
names = list(nodes["segment"])
n_seg = len(names)
colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(names)}
edges = df.dropna(subset=[SOURCE, TARGET, VALUE]).reset_index(drop=True)
edges[VALUE] = edges[VALUE].astype(float)
nodes["track"] = nodes["track"].astype(float).clip(0, 1)  # full bar = 1.0

# Inner view in pixels (equal scale on both axes, so circles stay round)
W, H = 580, 560
cx, cy = W / 2, 305
r_out, r_ring = 208, 188
r_track_out, r_track_in = 182, 148
r_ribbon = 142

# Arc of each module: length follows its size, separated by even gaps, clockwise from the top
gap = 0.05
spans = (nodes["size"] / nodes["size"].sum()).to_numpy() * (2 * np.pi - gap * n_seg)
arcs = {}
angle = np.pi / 2
for name, span in zip(names, spans, strict=True):
    arcs[name] = (angle, angle - span)  # (start, end)
    angle -= span + gap
mids = {name: np.mean(arc) for name, arc in arcs.items()}

# One width scale for every ribbon end: the busiest module (most dependencies per arc length) fills its arc
total_dep = pd.concat([edges.groupby(SOURCE)[VALUE].sum(), edges.groupby(TARGET)[VALUE].sum()]).groupby(level=0).sum()
rad_per_dep = min((arcs[n][0] - arcs[n][1]) / total_dep[n] for n in total_dep.index)

# Ribbon ends lie side by side inside the module's arc, ordered so neighbouring ribbons do not cross at the ends
slots = {}
for name in names:
    own = [(i, r[TARGET], "source") for i, r in edges.iterrows() if r[SOURCE] == name]
    own += [(i, r[SOURCE], "target") for i, r in edges.iterrows() if r[TARGET] == name]
    own.sort(key=lambda e: (mids[name] - mids[e[1]]) % (2 * np.pi), reverse=True)
    used = sum(edges.loc[i, VALUE] for i, _, _ in own) * rad_per_dep
    cursor = arcs[name][0] - ((arcs[name][0] - arcs[name][1]) - used) / 2
    for i, _, role in own:
        slots[(i, role)] = (cursor, cursor - edges.loc[i, VALUE] * rad_per_dep)
        cursor = slots[(i, role)][1]

# Outer ring, the full-scale track background and the inner bars (activity index, full bar = 1.0)
band_rows = []
for name, val in zip(names, nodes["track"], strict=True):
    th = np.linspace(arcs[name][1], arcs[name][0], 40)
    bands = [
        ("ring", r_ring, r_out),
        ("track_bg", r_track_in, r_track_out),
        ("track", r_track_in, r_track_in + (r_track_out - r_track_in) * val),
    ]
    for kind, r_low, r_high in bands:
        band_rows.append(
            pd.DataFrame(
                {
                    "kind": kind,
                    "segment": name,
                    "color": colors[name],
                    "x": np.concatenate([cx + r_high * np.cos(th), cx + r_low * np.cos(th[::-1])]),
                    "y": np.concatenate([cy + r_high * np.sin(th), cy + r_low * np.sin(th[::-1])]),
                    "order": np.arange(2 * len(th)),
                }
            )
        )
band_df = pd.concat(band_rows)

# Ribbons: one per connection, as wide at the target as at the source
centre = np.array([cx, cy])
t = np.linspace(0, 1, 30)[:, None]
ribbon_parts = []
for i, row in edges.iterrows():
    (s_a, s_b), (t_a, t_b) = slots[(i, "source")], slots[(i, "target")]
    s_th, t_th = np.linspace(s_a, s_b, 8), np.linspace(t_a, t_b, 8)
    s_pts = np.c_[cx + r_ribbon * np.cos(s_th), cy + r_ribbon * np.sin(s_th)]
    t_pts = np.c_[cx + r_ribbon * np.cos(t_th), cy + r_ribbon * np.sin(t_th)]
    out_curve = (1 - t) ** 2 * s_pts[-1] + 2 * (1 - t) * t * centre + t**2 * t_pts[0]
    back_curve = (1 - t) ** 2 * t_pts[-1] + 2 * (1 - t) * t * centre + t**2 * s_pts[0]
    pts = np.vstack([s_pts, out_curve, t_pts, back_curve])
    ribbon_parts.append(
        pd.DataFrame(
            {
                "ribbon": str(i),
                "source": row[SOURCE],
                "target": row[TARGET],
                "value": row[VALUE],
                "color": colors[row[SOURCE]],
                "x": pts[:, 0],
                "y": pts[:, 1],
                "order": np.arange(len(pts)),
            }
        )
    )
ribbons_df = pd.concat(ribbon_parts)

# Module names beside their arcs, pushed out by half the text extent so they never touch the ring
label_df = pd.DataFrame(
    {
        "segment": names,
        "x": [
            cx
            + (r_out + 12) * np.cos(mids[n])
            + np.cos(mids[n]) * (0.5 * 7.6 * len(n) * abs(np.cos(mids[n])) + 7 * abs(np.sin(mids[n])))
            for n in names
        ],
        "y": [
            cy
            + (r_out + 12) * np.sin(mids[n])
            + np.sin(mids[n]) * (0.5 * 7.6 * len(n) * abs(np.cos(mids[n])) + 7 * abs(np.sin(mids[n])))
            for n in names
        ],
    }
)
caption = "Ribbon width: dependencies · arc length: module size · inner bar: activity index, full bar = 1.0"
caption_df = pd.DataFrame({"x": [cx], "y": [22], "text": [caption]})

x_enc = alt.X("x:Q", scale=alt.Scale(domain=[0, W]), axis=None)
y_enc = alt.Y("y:Q", scale=alt.Scale(domain=[0, H]), axis=None)
color_enc = alt.Color("color:N", scale=None, legend=None)

ribbon_chart = (
    alt.Chart(ribbons_df)
    .mark_line(filled=True, opacity=0.55, strokeWidth=0)
    .encode(
        x=x_enc,
        y=y_enc,
        color=color_enc,
        detail="ribbon:N",
        order="order:Q",
        tooltip=[
            alt.Tooltip("source:N", title=SOURCE),
            alt.Tooltip("target:N", title=TARGET),
            alt.Tooltip("value:Q", title=VALUE),
        ],
    )
)
ring_chart = (
    alt.Chart(band_df[band_df["kind"] == "ring"])
    .mark_line(filled=True, strokeWidth=0.6, stroke=INK_SOFT)
    .encode(x=x_enc, y=y_enc, color=color_enc, detail="segment:N", order="order:Q")
)
track_bg_chart = (
    alt.Chart(band_df[band_df["kind"] == "track_bg"])
    .mark_line(filled=True, strokeWidth=0.6, stroke=INK_SOFT, fill=ELEVATED_BG)
    .encode(x=x_enc, y=y_enc, detail="segment:N", order="order:Q")
)
track_chart = (
    alt.Chart(band_df[band_df["kind"] == "track"])
    .mark_line(filled=True, strokeWidth=0.8, stroke=INK_SOFT)
    .encode(x=x_enc, y=y_enc, color=color_enc, detail="segment:N", order="order:Q")
)
label_chart = (
    alt.Chart(label_df).mark_text(fontSize=13, fontWeight="bold", color=INK).encode(x=x_enc, y=y_enc, text="segment:N")
)
caption_chart = (
    alt.Chart(caption_df)
    .mark_text(fontSize=11, color=INK_SOFT, baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text:N")
)

TITLE = "circos-basic · python · altair · anyplot.ai"
chart = (
    alt.layer(track_bg_chart, track_chart, ring_chart, ribbon_chart, label_chart, caption_chart)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(text=TITLE, fontSize=16, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the 2400 x 2400 square canvas
TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TW or img.height > TH:
    raise SystemExit(f"altair rendered {img.width}x{img.height}, larger than {TW}x{TH}; shrink W and H")
canvas = Image.new("RGB", (TW, TH), PAGE_BG)
canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
canvas.save(f"plot-{THEME}.png")
