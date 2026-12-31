"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import importlib
import os
import sys

import numpy as np
import pandas as pd


# This file is named plotnine.py, which shadows the plotnine library.
# Remove the script directory before importing the library.
_here = os.path.dirname(os.path.abspath(__file__))
if _here in sys.path:
    sys.path.remove(_here)
del _here

_pn = importlib.import_module("plotnine")
aes = _pn.aes
annotate = _pn.annotate
coord_fixed = _pn.coord_fixed
element_blank = _pn.element_blank
element_line = _pn.element_line
element_rect = _pn.element_rect
element_text = _pn.element_text
geom_point = _pn.geom_point
geom_polygon = _pn.geom_polygon
geom_rect = _pn.geom_rect
geom_segment = _pn.geom_segment
geom_text = _pn.geom_text
ggplot = _pn.ggplot
labs = _pn.labs
scale_x_continuous = _pn.scale_x_continuous
scale_y_continuous = _pn.scale_y_continuous
theme = _pn.theme
theme_minimal = _pn.theme_minimal
del _pn

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
LONGITUDE = "Longitude (°E)"  # role: x
LATITUDE = "Latitude (°N)"  # role: y
U_WIND = "Zonal wind u (kt)"  # role: u
V_WIND = "Meridional wind v (kt)"  # role: v

# Constants
CALM_KT = 2.5  # winds below this speed are drawn as an open circle

# Data: replace this block with your own table, for example df = pd.read_csv("winds.csv")
xx, yy = np.meshgrid(np.linspace(0, 10, 6), np.linspace(0, 8, 5))
# A cyclonic circulation around one low: speed rises smoothly to a ring of strong wind and fades
# outward, with a weak steady drift on top
low_x, low_y, ring, peak = 6.1, 3.9, 2.4, 60
dx, dy = xx.flatten() - low_x, yy.flatten() - low_y
r = np.hypot(dx, dy)
speed_field = peak * (r / ring) * np.exp(0.5 * (1 - (r / ring) ** 2))
u = -dy / np.maximum(r, 1e-9) * speed_field + 3
v = dx / np.maximum(r, 1e-9) * speed_field + 1
df = pd.DataFrame({LONGITUDE: xx.flatten(), LATITUDE: yy.flatten(), U_WIND: u, V_WIND: v})

# Plot: reads only df and the constants above
x = df[LONGITUDE].to_numpy()
y = df[LATITUDE].to_numpy()
u = df[U_WIND].to_numpy()
v = df[V_WIND].to_numpy()
x_span = np.nanmax(x) - np.nanmin(x)
y_span = np.nanmax(y) - np.nanmin(y)
spacing = np.min(np.diff(np.unique(x[~np.isnan(x)])))  # station spacing in data units

# Barb geometry in data units: one staff length for every station, at most half the station spacing
staff_len = 0.36 * spacing
feather_gap = 0.09 * spacing  # distance between neighbouring feathers along the staff
full_len = 0.16 * spacing
half_len = 0.085 * spacing
pennant_base = 0.10 * spacing
lean = 0.5  # share of a feather that leans outward, away from the station

# The key sits right of the stations. Its rows reuse the station geometry: each row is a
# station with a west wind of the given speed, so the key marks are drawn exactly as on the map
key_left = np.nanmax(x) + 0.7 * spacing
key_width = 3.4 * spacing
key_step = 0.75 * spacing
key_y0 = np.nanmin(y) + 0.5 * y_span + 1.5 * key_step
key_rows = [
    (key_left + 0.5 * spacing + staff_len, key_y0 - (k + 1) * key_step, kt) for k, kt in enumerate([0, 5, 10, 50])
]
key_labels = [f"Calm (< {CALM_KT} kt)", "Half barb = 5 kt", "Full barb = 10 kt", "Pennant = 50 kt"]

stations = list(zip(x, y, u, v, strict=True)) + [(kx, ky, kt, 0.0) for kx, ky, kt in key_rows]

staff_records, barb_records, pennant_records, calm_records = [], [], [], []
for i, (px0, py0, ui, vi) in enumerate(stations):
    speed = np.hypot(ui, vi)
    if np.isnan(speed):
        continue
    if speed < CALM_KT:
        calm_records.append({"x": px0, "y": py0})
        continue

    # The staff points to where the wind comes from, so against the wind vector
    sx, sy = -ui / speed, -vi / speed
    # Feathers sit on the left when looking the way the wind blows, leaning outward along the staff
    nx, ny = sy, -sx
    tip_x, tip_y = px0 + sx * staff_len, py0 + sy * staff_len
    staff_records.append({"x": px0, "y": py0, "xend": tip_x, "yend": tip_y})

    # Speed rounded to the nearest 5 kt: pennants of 50, full barbs of 10, one half barb of 5
    knots = int(np.floor(speed / 5 + 0.5)) * 5
    n_pennant, rest = divmod(knots, 50)
    n_full, n_half = rest // 10, (rest % 10) // 5
    back = 0.0  # distance of the next feather from the staff tip
    for j in range(n_pennant):
        ax, ay = tip_x - sx * back, tip_y - sy * back
        bx, by = ax - sx * pennant_base, ay - sy * pennant_base
        group = f"{i}_{j}"
        for order, (qx, qy) in enumerate([(bx, by), (ax + nx * full_len, ay + ny * full_len), (ax, ay)]):
            pennant_records.append({"x": qx, "y": qy, "group": group, "order": order})
        back += pennant_base + feather_gap
    for j in range(n_full + n_half):
        length = full_len if j < n_full else half_len
        if j == 0 and n_pennant == 0 and n_full == 0:
            back = feather_gap  # a lone half barb stands in from the tip
        ax, ay = tip_x - sx * back, tip_y - sy * back
        dx, dy = lean * sx + (1 - lean**2) ** 0.5 * nx, lean * sy + (1 - lean**2) ** 0.5 * ny
        barb_records.append({"x": ax, "y": ay, "xend": ax + dx * length, "yend": ay + dy * length})
        back += feather_gap

staff_df = pd.DataFrame(staff_records, columns=["x", "y", "xend", "yend"])
barb_df = pd.DataFrame(barb_records, columns=["x", "y", "xend", "yend"])
pennant_df = pd.DataFrame(pennant_records, columns=["x", "y", "group", "order"])
calm_df = pd.DataFrame(calm_records, columns=["x", "y"])

# Axis limits enclose every station mark and the key, so nothing is dropped at the border
x_lo = min(np.nanmin(x), staff_df["xend"].min(), barb_df["xend"].min(), pennant_df["x"].min()) - 0.1 * spacing
x_hi = key_left + key_width
y_lo = min(np.nanmin(y), staff_df["yend"].min(), barb_df["yend"].min(), pennant_df["y"].min()) - 0.1 * spacing
y_hi = max(np.nanmax(y), staff_df["yend"].max(), barb_df["yend"].max(), pennant_df["y"].max()) + 0.1 * spacing

key_text = pd.DataFrame(
    {"x": [kx + 0.45 * spacing for kx, _, _ in key_rows], "y": [ky for _, ky, _ in key_rows], "label": key_labels}
)
key_box = pd.DataFrame(
    {
        "xmin": [key_left],
        "xmax": [key_left + key_width],
        "ymin": [key_y0 - 4 * key_step - 0.5 * key_step],
        "ymax": [key_y0 + 0.9 * key_step],
    }
)

plot = (
    ggplot()
    + geom_rect(
        data=key_box,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=ELEVATED_BG,
        color=INK_SOFT,
        size=0.3,
    )
    + geom_segment(data=staff_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=BRAND, size=1.2)
    + geom_segment(data=barb_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=BRAND, size=1.2)
    + geom_polygon(data=pennant_df, mapping=aes(x="x", y="y", group="group"), fill=BRAND, color=BRAND, size=0.5)
    + geom_point(data=staff_df, mapping=aes(x="x", y="y"), color=BRAND, size=1.5)
    + geom_point(data=calm_df, mapping=aes(x="x", y="y"), color=BRAND, fill=ELEVATED_BG, size=3.5, stroke=1.0)
    + geom_text(data=key_text, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=9, ha="left")
    + annotate(
        "text",
        x=key_left + 0.2 * spacing,
        y=key_y0 + 0.4 * key_step,
        label="Wind Barb Key",
        color=INK,
        size=9,
        ha="left",
        fontweight="bold",
    )
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(x_lo, x_hi), breaks=np.arange(np.nanmin(x), np.nanmax(x) + 1e-9, spacing))
    + scale_y_continuous(limits=(y_lo, y_hi), breaks=np.arange(np.nanmin(y), np.nanmax(y) + 1e-9, spacing))
    + labs(x=LONGITUDE, y=LATITUDE, title="windbarb-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        axis_line=element_line(color=INK_SOFT),
        text=element_text(size=7, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        panel_grid_major=element_line(color=INK_SOFT, size=0.3, alpha=0.12),
        panel_grid_minor=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, verbose=False)
