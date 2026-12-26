"""anyplot.ai
scatter-3d: 3D Scatter Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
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
SHADOW = "#8A8A82"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ELEVATION = 24  # viewing angle above the floor, degrees
AZIMUTH = 32  # the viewer stands at high x, low y, so that corner is nearest

# Columns: set these to your table's column names
X = "Long side (mm)"  # role: x
Y = "Middle side (mm)"  # role: y
Z = "Short side (mm)"  # role: z
ROCK = "Rock type"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("pebbles.csv")
rng = np.random.default_rng(7)
n_stones = 40
slate_long = rng.uniform(50, 89, n_stones)
granite_long = rng.uniform(40, 89, n_stones)
quartzite_long = rng.uniform(33, 80, n_stones)
slate_mid = slate_long * rng.uniform(0.68, 0.92, n_stones)
granite_mid = granite_long * rng.uniform(0.8, 0.95, n_stones)
quartzite_mid = quartzite_long * rng.uniform(0.62, 0.85, n_stones)
slate_short = rng.uniform(8, 16, n_stones)  # slate: a flat sheet
granite_short = granite_mid * rng.uniform(0.78, 0.95, n_stones)  # granite: nearly round
quartzite_short = quartzite_mid * rng.uniform(0.45, 0.72, n_stones)
raw = pd.DataFrame(
    {
        X: np.concatenate([slate_long, granite_long, quartzite_long]),
        Y: np.concatenate([slate_mid, granite_mid, quartzite_mid]),
        Z: np.concatenate([slate_short, granite_short, quartzite_short]),
    }
)
bounds = pd.DataFrame({X: (33, 89), Y: (22, 80), Z: (8, 70)}, index=["low", "high"])  # measured range of each side
fitted = bounds.loc["low"] + (raw - raw.min()) / (raw.max() - raw.min()) * (bounds.loc["high"] - bounds.loc["low"])
rock = pd.DataFrame({ROCK: np.repeat(["Slate", "Granite", "Quartzite"], n_stones)})
df = pd.concat([fitted.round(1), rock], axis=1)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
axes_cols = [X, Y, Z]
elev, azim = np.radians(ELEVATION), np.radians(AZIMUTH)

# One scale for all three axes: a round tick step from the widest range, the box edges on tick values
widest = (df[axes_cols].max() - df[axes_cols].min()).max()
mag = 10 ** np.floor(np.log10(widest / 4))
step = mag * next(m for m in (1, 2, 5, 10) if m >= widest / 4 / mag)
lo = np.floor(df[axes_cols].min() / step) * step
hi = np.ceil(df[axes_cols].max() / step) * step
scale = (hi - lo).max()
ext = (hi - lo) / scale  # box edge lengths in shared units
ticks = {c: np.arange(lo[c], hi[c] + step / 2, step) for c in axes_cols}
tick_n = {c: (ticks[c] - lo[c]) / scale for c in axes_cols}
ex, ey, ez = ext[X], ext[Y], ext[Z]


def project(x, y, z):
    """Map box coordinates to screen (u, v) and a depth where larger means farther."""
    x, y, z = x - ex / 2, y - ey / 2, z - ez / 2
    u = x * np.cos(azim) + y * np.sin(azim)
    w = y * np.cos(azim) - x * np.sin(azim)
    return u, z * np.cos(elev) + w * np.sin(elev), w * np.cos(elev) - z * np.sin(elev)


def segments(pairs):
    """Screen-space table of line segments between pairs of box points."""
    return pd.DataFrame([(*project(*a)[:2], *project(*b)[:2]) for a, b in pairs], columns=["u1", "v1", "u2", "v2"])


unit = (df[axes_cols] - lo) / scale
pts = df.copy()
pts["u"], pts["v"], pts["depth"] = project(unit[X], unit[Y], unit[Z])
pts["shadow_u"], pts["shadow_v"], _ = project(unit[X], unit[Y], 0)

# Faint grid on the floor and the two far walls (x = 0 and y = max)
grid_pairs = []
for tx in tick_n[X]:
    grid_pairs += [((tx, 0, 0), (tx, ey, 0)), ((tx, ey, 0), (tx, ey, ez))]
for ty in tick_n[Y]:
    grid_pairs += [((0, ty, 0), (ex, ty, 0)), ((0, ty, 0), (0, ty, ez))]
for tz in tick_n[Z]:
    grid_pairs += [((0, 0, tz), (0, ey, tz)), ((0, ey, tz), (ex, ey, tz))]
grid = segments(grid_pairs)
frame = segments(
    [
        ((0, 0, 0), (ex, 0, 0)),
        ((ex, 0, 0), (ex, ey, 0)),
        ((ex, ey, 0), (0, ey, 0)),
        ((0, ey, 0), (0, 0, 0)),
        ((0, 0, 0), (0, 0, ez)),
        ((0, ey, 0), (0, ey, ez)),
        ((ex, ey, 0), (ex, ey, ez)),
        ((0, 0, ez), (0, ey, ez)),
        ((0, ey, ez), (ex, ey, ez)),
    ]
)

# Tick values and titles stand outside the box, each beside its own edge
edges = {
    X: lambda t: (t, 0, 0),  # along the near floor edge
    Y: lambda t: (ex, t, 0),  # along the right floor edge
    Z: lambda t: (0, 0, t),  # up the left vertical edge
}
reach = {X: 58, Y: 58, Z: 60}  # distance of each title from its edge, in px
slide = {X: -12, Y: 12, Z: 0}  # shift of the end values along their edge, in px
angle = {X: 0, Y: 0, Z: 270}  # the vertical axis title reads upward
tick_frames, title_frames = [], []
for col in axes_cols:
    a, b = project(*edges[col](0))[:2], project(*edges[col](tick_n[col][-1]))[:2]
    direction = np.array([b[0] - a[0], b[1] - a[1]])
    normal = np.array([-direction[1], direction[0]]) / np.hypot(*direction)
    normal *= np.sign(normal @ np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]))  # point away from the box
    on_edge = np.array([project(*edges[col](t))[:2] for t in tick_n[col]])
    mid = project(*edges[col](tick_n[col][-1] / 2))[:2]
    tangent = direction / np.hypot(*direction) * slide[col]  # keeps end values apart where two edges meet
    tick_labels = pd.DataFrame({"text": [f"{t:g}" for t in ticks[col]], "u": on_edge[:, 0], "v": on_edge[:, 1]})
    tick_frames.append((tick_labels, normal * 24 + tangent, 0))
    title_frames.append((pd.DataFrame({"text": [col], "u": [mid[0]], "v": [mid[1]]}), normal * reach[col], angle[col]))

# Equal screen scale in u and v: the view is a little wider than tall once the title is placed
VIEW_RATIO = 0.93
u_all = np.concatenate([grid["u1"], grid["u2"]])
v_all = np.concatenate([grid["v1"], grid["v2"]])
half_u = (u_all.max() - u_all.min()) / 2 + 0.24
half_v = half_u * VIEW_RATIO
u_mid, v_mid = (u_all.max() + u_all.min()) / 2, (v_all.max() + v_all.min()) / 2
scale_u = alt.Scale(domain=[u_mid - half_u, u_mid + half_u], nice=False)
scale_v = alt.Scale(domain=[v_mid - half_v, v_mid + half_v - 0.04], nice=False)

x_enc = alt.X("u1:Q", scale=scale_u, axis=None)
y_enc = alt.Y("v1:Q", scale=scale_v, axis=None)
grid_layer = (
    alt.Chart(grid).mark_rule(color=INK, opacity=0.13, strokeWidth=0.8).encode(x=x_enc, y=y_enc, x2="u2:Q", y2="v2:Q")
)
frame_layer = (
    alt.Chart(frame)
    .mark_rule(color=INK_SOFT, opacity=0.55, strokeWidth=1.1)
    .encode(x=x_enc, y=y_enc, x2="u2:Q", y2="v2:Q")
)

shadow_layer = (
    alt.Chart(pts)
    .mark_circle(size=70, color=SHADOW, opacity=0.2)
    .encode(x=alt.X("shadow_u:Q", scale=scale_u, axis=None), y=alt.Y("shadow_v:Q", scale=scale_v, axis=None))
)

scatter = (
    alt.Chart(pts)
    .mark_circle(size=190, opacity=1, strokeWidth=0.8, stroke=PAGE_BG)
    .encode(
        x=alt.X("u:Q", scale=scale_u, axis=None),
        y=alt.Y("v:Q", scale=scale_v, axis=None),
        color=alt.Color(
            ROCK.translate(ESCAPE),
            type="nominal",
            title=ROCK,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=13, labelFontSize=12, orient="top-left", symbolSize=170, offset=2),
        ),
        order=alt.Order("depth:Q", sort="descending"),
        tooltip=[alt.Tooltip(c.translate(ESCAPE), title=c, format=".1f") for c in axes_cols]
        + [alt.Tooltip(ROCK.translate(ESCAPE), title=ROCK)],
    )
)

text_layers = [
    alt.Chart(frame_df)
    .mark_text(
        color=color,
        fontSize=size,
        fontWeight=weight,
        dx=push[0] * np.cos(np.radians(turn)) - push[1] * np.sin(np.radians(turn)),
        dy=-push[0] * np.sin(np.radians(turn)) - push[1] * np.cos(np.radians(turn)),
        angle=turn,
    )
    .encode(x=alt.X("u:Q", scale=scale_u, axis=None), y=alt.Y("v:Q", scale=scale_v, axis=None), text="text:N")
    for frames, color, size, weight in [(title_frames, INK, 13, "bold"), (tick_frames, INK_SOFT, 11, "normal")]
    for frame_df, push, turn in frames
]

chart = (
    alt.layer(grid_layer, frame_layer, shadow_layer, *text_layers, scatter)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="Beach Pebbles · scatter-3d · python · altair · anyplot.ai", fontSize=16, color=INK, anchor="middle"
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=6)
    .interactive()
)

# Save outputs
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad up to the canonical canvas
TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
w, h = img.size
if w > TW or h > TH:
    raise SystemExit(f"altair vl-convert produced {w}x{h}, exceeds target {TW}x{TH}")
if (w, h) != (TW, TH):
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - w) // 2, (TH - h) // 2))
    canvas.save(f"plot-{THEME}.png")
