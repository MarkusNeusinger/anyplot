"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-19
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 draws every barb
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants: barb notation and the on-screen size of a barb, in units of the longitude axis
CALM_KT = 2.5  # below this speed a station is calm: open circle, no staff
STAFF_LEN = 1.2  # one staff length for every barb, so feathers stay countable
FEATHER_STEP = 0.17  # distance between feathers along the staff
FULL_LEN = 0.45  # full barb (10 kt)
HALF_LEN = 0.23  # half barb (5 kt)
PENNANT_BASE = 0.3  # pennant (50 kt): base along the staff
PENNANT_SIZE = 650  # marker area of the pennant triangle, px²
VIEW_ASPECT = 2.7  # approximate width / height of the plotting area under autosize "fit"
VIEW_PX_W = 740  # approximate plotting-area width in chart pixels

# Columns: set these to your table's column names
LONGITUDE = "Longitude (°E)"  # role: x
LATITUDE = "Latitude (°N)"  # role: y
U_WIND = "Zonal wind u (kt)"  # role: u
V_WIND = "Meridional wind v (kt)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("winds.csv")
rng = np.random.default_rng(42)
grid_x, grid_y = np.meshgrid(np.arange(0, 17, 2.0), np.arange(0, 5, 2.0))
lon, lat = grid_x.ravel(), grid_y.ravel()
# Cyclonic flow around a low at (8, 2): winds strengthen with distance, calm in the centre
dx, dy = lon - 8.0, lat - 2.0
radius = np.hypot(dx, dy)
speed_kt = 60 * np.tanh(radius / 5) * (1 + rng.normal(0, 0.05, len(lon)))
turn = np.radians(rng.normal(0, 5, len(lon)))
safe_r = np.where(radius == 0, 1, radius)
u_kt = speed_kt * (-dy / safe_r * np.cos(turn) - dx / safe_r * np.sin(turn))
v_kt = speed_kt * (dx / safe_r * np.cos(turn) - dy / safe_r * np.sin(turn))
df = pd.DataFrame({LONGITUDE: lon, LATITUDE: lat, U_WIND: u_kt, V_WIND: v_kt})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
stations = df.dropna(subset=[U_WIND, V_WIND]).reset_index(drop=True)
stations["speed"] = np.hypot(stations[U_WIND], stations[V_WIND])
# Meteorological direction: the compass bearing the wind blows FROM, clockwise from north
stations["direction"] = np.degrees(np.arctan2(-stations[U_WIND], -stations[V_WIND])) % 360
calm = stations[stations["speed"] < CALM_KT]
windy = stations[stations["speed"] >= CALM_KT]

# Both axes share one scale per data unit, so a barb points where the wind data says it does
pad = STAFF_LEN + 0.4  # room for a barb that points outward from an edge station
y_mid = (df[LATITUDE].min() + df[LATITUDE].max()) / 2
y_half = (df[LATITUDE].max() - df[LATITUDE].min()) / 2 + pad
x_mid = (df[LONGITUDE].min() + df[LONGITUDE].max()) / 2
x_half = max(y_half * VIEW_ASPECT, (df[LONGITUDE].max() - df[LONGITUDE].min()) / 2 + pad)
x_lo, x_hi = x_mid - x_half, x_mid + x_half
y_half = x_half / VIEW_ASPECT

staffs, barbs, pennants = [], [], []
for i, st in windy.iterrows():
    ux, uy = -st[U_WIND] / st["speed"], -st[V_WIND] / st["speed"]  # unit vector toward the wind source
    lx, ly = -uy, ux  # left of the staff: the side all feathers go on (Northern Hemisphere)
    x0, y0 = st[LONGITUDE], st[LATITUDE]
    staffs.append({"id": i, "x": x0, "y": y0, "x2": x0 + ux * STAFF_LEN, "y2": y0 + uy * STAFF_LEN})

    # Round to the nearest 5 kt, then read off pennants (50), full barbs (10) and a half barb (5)
    fives = int(round(st["speed"] / 5))
    n_pennant, n_full, n_half = fives // 10, fives % 10 // 2, fives % 2
    pos = STAFF_LEN  # distance of the next feather from the station, starting at the tip
    for _k in range(n_pennant):
        mid = pos - PENNANT_BASE / 2
        cx, cy = x0 + ux * mid, y0 + uy * mid
        # Triangle centred half its height off the staff, apex pointing to the left of the staff
        pennants.append({"x": cx + lx * 0.12, "y": cy + ly * 0.12, "angle": np.degrees(np.arctan2(lx, ly)) % 360})
        pos -= PENNANT_BASE + 0.05
    for _ in range(n_full):
        bx, by = x0 + ux * pos, y0 + uy * pos
        barbs.append({"id": i, "x": bx, "y": by, "x2": bx + lx * FULL_LEN, "y2": by + ly * FULL_LEN})
        pos -= FEATHER_STEP
    if n_half:
        pos -= FEATHER_STEP if fives == 1 else 0  # a lone half barb sits one step in from the tip
        bx, by = x0 + ux * pos, y0 + uy * pos
        barbs.append({"id": i, "x": bx, "y": by, "x2": bx + lx * HALF_LEN, "y2": by + ly * HALF_LEN})

staff_df = pd.DataFrame(staffs)
barb_df = pd.DataFrame(barbs)
pennant_df = pd.DataFrame(pennants)

x_axis = alt.X(
    "x:Q",
    title=LONGITUDE,
    scale=alt.Scale(domain=[x_lo, x_hi], nice=False),
    axis=alt.Axis(values=sorted(df[LONGITUDE].unique())),
)
y_axis = alt.Y(
    "y:Q",
    title=LATITUDE,
    scale=alt.Scale(domain=[y_mid - y_half, y_mid + y_half], nice=False),
    axis=alt.Axis(values=sorted(df[LATITUDE].unique())),
)

staff = (
    alt.Chart(staff_df)
    .mark_rule(strokeWidth=2.2, color=BRAND, strokeCap="round")
    .encode(x=x_axis, y=y_axis, x2="x2:Q", y2="y2:Q")
)
feathers = (
    alt.Chart(barb_df)
    .mark_rule(strokeWidth=2.2, color=BRAND, strokeCap="round")
    .encode(x=x_axis, y=y_axis, x2="x2:Q", y2="y2:Q")
)
flags = (
    alt.Chart(pennant_df)
    .mark_point(shape="triangle", filled=True, size=PENNANT_SIZE, color=BRAND, opacity=1)
    .encode(x=x_axis, y=y_axis, angle=alt.Angle("angle:Q", scale=None))
)
calm_circles = (
    alt.Chart(calm)
    .mark_point(shape="circle", filled=False, size=420, opacity=1, stroke=BRAND, strokeWidth=2.5)
    .encode(
        x=alt.X(LONGITUDE.translate(ESCAPE), type="quantitative", title=LONGITUDE),
        y=alt.Y(LATITUDE.translate(ESCAPE), type="quantitative", title=LATITUDE),
    )
)
hover = (
    alt.Chart(stations)
    .mark_point(size=500, opacity=0, color=BRAND)
    .encode(
        x=alt.X(LONGITUDE.translate(ESCAPE), type="quantitative", title=LONGITUDE),
        y=alt.Y(LATITUDE.translate(ESCAPE), type="quantitative", title=LATITUDE),
        tooltip=[
            alt.Tooltip(LONGITUDE.translate(ESCAPE), type="quantitative", format=".1f"),
            alt.Tooltip(LATITUDE.translate(ESCAPE), type="quantitative", format=".1f"),
            alt.Tooltip("speed:Q", title="Wind speed (kt)", format=".1f"),
            alt.Tooltip("direction:Q", title="Direction from (°)", format=".0f"),
        ],
    )
)

chart = (
    alt.layer(staff, feathers, flags, calm_circles, hover)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="windbarb-basic · python · altair · anyplot.ai",
            subtitle="Half barb = 5 kt  |  Full barb = 10 kt  |  Triangle = 50 kt  |  Open circle = calm (< 2.5 kt)",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT, fontSize=17, subtitleFontSize=12)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
