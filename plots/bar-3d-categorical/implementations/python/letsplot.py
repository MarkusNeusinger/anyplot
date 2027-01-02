"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#C8C7C0" if THEME == "light" else "#3A3A35"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: cabinet projection, x3 = age-group axis, y3 = depth axis, z3 = value (scene units)
BW = 0.78  # bar width (x3 units; gap = 1 - BW)
BD = 0.62  # bar depth (y3 units)
DX = 0.62  # x shift per unit of y3 depth
DZ = 0.44  # upward shift per unit of y3 depth (about 33 degrees of elevation)
Z_SPAN = 1.6  # scene height of the value axis
ASPECT = 1.9  # width / height of the panel: one scene unit is equally long on both axes
FACE_RIGHT, FACE_LID = 0.60, 1.32  # brightness of the right face and the lid against the front face
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#F0EFE8"  # label colours on a lid, the same in both themes
TICK_LEN = 0.16  # length of a value-axis tick in scene units
CHAR_W = 0.10  # scene width of one text character at the label size

# Columns
AGE_GROUP = "Age Group"  # role: x_category
EDUCATION = "Education Level"  # role: y_category
SATISFACTION = "Satisfaction Score"  # role: value

# Data
np.random.seed(42)
age_groups = ["18–34", "35–49", "50–64", "65+"]
education_levels = ["High School", "Bachelor's", "Graduate"]  # first = furthest front
base_scores = {
    "High School": [6.1, 5.7, 5.4, 5.8],
    "Bachelor's": [7.0, 7.3, 6.8, 7.1],
    "Graduate": [7.7, 8.0, 7.5, 7.8],
}
df = pd.DataFrame(
    [
        {AGE_GROUP: age, EDUCATION: edu, SATISFACTION: round(base_scores[edu][ai] + np.random.uniform(-0.15, 0.15), 1)}
        for edu in education_levels
        for ai, age in enumerate(age_groups)
    ]
)

# Plot
x_cats = list(dict.fromkeys(df[AGE_GROUP].dropna()))
y_cats = list(dict.fromkeys(df[EDUCATION].dropna()))
NX, NY = len(x_cats), len(y_cats)
lookup = df.set_index([AGE_GROUP, EDUCATION])[SATISFACTION]

# Value axis: a round step (1, 2, 2.5, 5 times a power of ten) keeps it to about six ticks at any scale
v_max = float(df[SATISFACTION].max())
raw_step = v_max / 5
mag = 10 ** np.floor(np.log10(raw_step))
step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw_step * (1 - 1e-9))
z_max = float(np.ceil(v_max / step - 1e-9) * step)
z_ticks = [round(k * step, 10) for k in range(int(round(z_max / step)) + 1)]
ZS = Z_SPAN / z_max  # scene height per value unit
decimals = 1 if v_max < 100 else 0


def prj(x3, y3, z3):
    """Project a point of the 3D grid onto the page plane."""
    return (x3 + y3 * DX, z3 * ZS + y3 * DZ)


def shade(col, f):
    """Scale the brightness of a hex colour by f."""
    return "#" + "".join(f"{min(255, round(int(col[i : i + 2], 16) * f)):02X}" for i in (1, 3, 5))


def lum(col):
    """Relative luminance of a hex colour."""
    lin = [
        (c / 255 / 12.92) if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
        for c in (int(col[i : i + 2], 16) for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ink_on(col):
    """The label colour that has the higher contrast against the hex colour col."""
    ratio = {t: (max(lum(col), lum(t)) + 0.05) / (min(lum(col), lum(t)) + 0.05) for t in (DARK_TEXT, LIGHT_TEXT)}
    return max(ratio, key=ratio.get)


# Base-plane grid: one line per cell boundary
seg_rows = []
for xi in range(NX + 1):
    p0, p1 = prj(xi, 0, 0), prj(xi, NY, 0)
    seg_rows.append({"x": p0[0], "y": p0[1], "xend": p1[0], "yend": p1[1]})
for yi in range(NY + 1):
    p0, p1 = prj(0, yi, 0), prj(NX, yi, 0)
    seg_rows.append({"x": p0[0], "y": p0[1], "xend": p1[0], "yend": p1[1]})
df_seg = pd.DataFrame(seg_rows)

# Value axis with ticks
ax0, ax1 = prj(0, 0, 0), prj(0, 0, z_max)
z_segs = [{"x": ax0[0], "y": ax0[1], "xend": ax1[0], "yend": ax1[1]}]
ztick_rows = []
for zt in z_ticks:
    pt = prj(0, 0, zt)
    z_segs.append({"x": pt[0], "y": pt[1], "xend": pt[0] - TICK_LEN, "yend": pt[1]})
    ztick_rows.append({"x": pt[0] - TICK_LEN - 0.07, "y": pt[1], "label": f"{zt:,g}"})
df_zsegs = pd.DataFrame(z_segs)
df_zticks = pd.DataFrame(ztick_rows)
df_ztitle = pd.DataFrame([{"x": ax0[0] - 0.85, "y": (ax0[1] + ax1[1]) / 2, "label": SATISFACTION}])

# Category labels along the front edge and beside each depth row, with the axis titles
df_xlbl = pd.DataFrame(
    [{"x": prj(ai + 0.5, 0, 0)[0], "y": ax0[1] - 0.2, "label": age} for ai, age in enumerate(x_cats)]
)
df_xtitle = pd.DataFrame([{"x": prj(NX / 2, 0, 0)[0], "y": ax0[1] - 0.62, "label": AGE_GROUP}])
df_ylbl = pd.DataFrame(
    [
        {"x": prj(NX, ei + BD / 2, 0)[0] + 0.15, "y": prj(NX, ei + BD / 2, 0)[1], "label": edu}
        for ei, edu in enumerate(y_cats)
    ]
)
df_ytitle = pd.DataFrame(
    [{"x": prj(NX, NY - 1 + BD / 2, 0)[0] + 0.15, "y": prj(NX, NY - 1 + BD / 2, 0)[1] + 0.4, "label": EDUCATION}]
)

# Bar polygons (painter's order: back to front) and value labels on the lids
poly_rows, val_rows = [], []
for ei in range(NY - 1, -1, -1):
    c0 = IMPRINT_PALETTE[ei % len(IMPRINT_PALETTE)]
    lid_col = shade(c0, FACE_LID)
    for ai in range(NX):
        h = lookup.get((x_cats[ai], y_cats[ei]), np.nan)
        if pd.isna(h):
            continue
        x0, x1, y0, y1 = ai + (1 - BW) / 2, ai + (1 + BW) / 2, ei, ei + BD
        corner = {
            "bfl": prj(x0, y0, 0),
            "bfr": prj(x1, y0, 0),
            "bbr": prj(x1, y1, 0),
            "tfl": prj(x0, y0, h),
            "tfr": prj(x1, y0, h),
            "tbl": prj(x0, y1, h),
            "tbr": prj(x1, y1, h),
        }
        faces = [
            ([corner["bfl"], corner["bfr"], corner["tfr"], corner["tfl"]], c0),  # front
            ([corner["bfr"], corner["bbr"], corner["tbr"], corner["tfr"]], shade(c0, FACE_RIGHT)),  # right
            ([corner["tfl"], corner["tfr"], corner["tbr"], corner["tbl"]], lid_col),  # lid
        ]
        tip = f"{x_cats[ai]}, {y_cats[ei]}, {h:,.{decimals}f}"
        for pts, fill_col in faces:
            gid = str(len(poly_rows) // 4)
            poly_rows.extend({"x": px, "y": py, "g": gid, "fill": fill_col, "tip": tip} for px, py in pts)
        cx, cy = prj(x0 + BW / 2, y0 + BD / 2, h)
        val_rows.append({"x": cx, "y": cy, "label": f"{h:,.{decimals}f}", "ink": ink_on(lid_col)})
df_poly = pd.DataFrame(poly_rows)
df_vals = pd.DataFrame(val_rows)

# Legend in one row above the bars
leg_y = max(df_poly["y"].max(), ax1[1]) + 0.32
leg_title_w = CHAR_W * len(EDUCATION) + 0.35
leg_rows, leg_x = [], 0.1 + leg_title_w
for ei, edu in enumerate(y_cats):
    leg_rows.append({"x": leg_x, "label": edu, "fill": IMPRINT_PALETTE[ei % len(IMPRINT_PALETTE)]})
    leg_x += 0.3 + CHAR_W * len(edu) + 0.2
df_leg = pd.DataFrame(leg_rows)
df_lrect = pd.DataFrame(
    {"xmin": df_leg["x"], "xmax": df_leg["x"] + 0.2, "ymin": leg_y - 0.1, "ymax": leg_y + 0.1, "fill": df_leg["fill"]}
)
df_ltitle = pd.DataFrame([{"x": 0.1, "y": leg_y, "label": EDUCATION}])

# Panel limits: the scene centred, widened to the panel's aspect so one unit is as long on x as on y
x_lo = ax0[0] - 1.15
x_hi = max(
    df_ylbl["x"].max() + CHAR_W * max(len(e) for e in y_cats), df_ytitle["x"].max() + CHAR_W * len(EDUCATION), leg_x
)
y_lo = ax0[1] - 0.8
y_hi = leg_y + 0.3
span_x = max(x_hi - x_lo, (y_hi - y_lo) * ASPECT)
span_y = span_x / ASPECT
x_mid, y_mid = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2

plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=df_seg, color=GRID_COLOR, size=0.6, tooltips="none"
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=df_zsegs, color=INK_SOFT, size=0.6, tooltips="none"
    )
    + geom_polygon(
        aes(x="x", y="y", group="g", fill="fill"),
        data=df_poly,
        color=PAGE_BG,
        size=0.2,
        tooltips=layer_tooltips().line("@tip"),
    )
    + scale_fill_identity()
    + geom_text(aes(x="x", y="y", label="label"), data=df_zticks, size=5.5, color=INK_SOFT, hjust=1)
    + geom_text(aes(x="x", y="y", label="label"), data=df_xlbl, size=6, color=INK_SOFT, vjust=1)
    + geom_text(aes(x="x", y="y", label="label"), data=df_xtitle, size=7, color=INK, vjust=1)
    + geom_text(aes(x="x", y="y", label="label"), data=df_ztitle, size=7, color=INK, angle=90)
    + geom_text(aes(x="x", y="y", label="label"), data=df_ylbl, size=6, color=INK_SOFT, hjust=0)
    + geom_text(aes(x="x", y="y", label="label"), data=df_ytitle, size=7, color=INK, hjust=0, vjust=0)
    + geom_text(aes(x="x", y="y", label="label", color="ink"), data=df_vals, size=5.5, fontface="bold")
    + scale_color_identity()
    + geom_text(aes(x="x", y="y", label="label"), data=df_ltitle, size=7, color=INK, hjust=0, fontface="bold")
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
        data=df_lrect,
        color="transparent",
        size=0,
        tooltips="none",
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=df_leg.assign(x=df_leg["x"] + 0.3, y=leg_y),
        size=6,
        color=INK_SOFT,
        hjust=0,
    )
    + labs(title="bar-3d-categorical · python · letsplot · anyplot.ai")
    + scale_x_continuous(limits=[x_mid - span_x / 2, x_mid + span_x / 2], expand=[0, 0])
    + scale_y_continuous(limits=[y_mid - span_y / 2, y_mid + span_y / 2], expand=[0, 0])
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=18, hjust=0.5),
        plot_margin=[10, 20, 10, 20],
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
