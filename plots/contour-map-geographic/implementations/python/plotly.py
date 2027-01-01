"""anyplot.ai
contour-map-geographic: Contour Lines on Geographic Map
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-27
"""

import json
import os
import sys
import urllib.request


# Remove the script's own directory from sys.path so the sibling matplotlib.py
# implementation file does not shadow the system matplotlib package.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p and os.path.abspath(p) != _here]

import matplotlib
import pandas as pd


matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from matplotlib.path import Path
from matplotlib.transforms import Bbox
from plotly.colors import sample_colorscale


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LAND_COLOR = "#D8D3BB" if THEME == "light" else "#2A2A25"
COAST_COLOR = "#7A7A72" if THEME == "light" else "#8A8A82"

# Imprint sequential ramp for filled fields (colored cells fill the plot)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
STEP = 2  # contour interval in °C: one filled band and one isoline per step
LABEL_EVERY = 4  # value labels on every second isoline
NE_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"  # Natural Earth, public domain
)

# Columns: set these to your table's column names
LAT = "Latitude (°N)"  # role: lat
LON = "Longitude (°E)"  # role: lon
TEMP = "Sea surface temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sst_grid.csv")
# Simulated North Atlantic sea surface temperature on a regular grid, 68° W to 8° E and 30° to 61° N
lon_grid, lat_grid = np.meshgrid(np.linspace(-68, 8, 77), np.linspace(30, 61, 63))
base_temp = 20 - 0.5 * (lat_grid - 30)
gulf_stream = 3 * np.exp(-((lon_grid + 30) ** 2) / 400)
variation = 2 * np.sin(lat_grid / 5) * np.cos(lon_grid / 8)
df = pd.DataFrame({LAT: lat_grid.ravel(), LON: lon_grid.ravel(), TEMP: (base_temp + gulf_stream + variation).ravel()})

# Plot
grid = df.pivot_table(index=LAT, columns=LON, values=TEMP)
lat_range, lon_range = grid.index.to_numpy(), grid.columns.to_numpy()
frame_lat, frame_lon = (lat_range[0], lat_range[-1]), (lon_range[0], lon_range[-1])
t_min = np.floor(df[TEMP].min() / STEP) * STEP
t_max = np.ceil(df[TEMP].max() / STEP) * STEP
levels = np.arange(t_min, t_max + STEP, STEP)
n_bands = len(levels) - 1

# One colour per band, sampled at the band's mid value: the same colours on the map and on the colour bar
band_colors = sample_colorscale(SEQ_FIELDS, list((levels[:-1] + STEP / 2 - t_min) / (t_max - t_min)))
stepped_scale = [[edge, c] for i, c in enumerate(band_colors) for edge in (i / n_bands, (i + 1) / n_bands)]

# Contour paths, computed off-screen with matplotlib (plotly has no geographic contour trace)
_fig, _ax = plt.subplots()
# The grid gets one extra ring of cells so the bands run past the frame edge and leave no seam
pad_lon = np.r_[2 * lon_range[0] - lon_range[1], lon_range, 2 * lon_range[-1] - lon_range[-2]]
pad_lat = np.r_[2 * lat_range[0] - lat_range[1], lat_range, 2 * lat_range[-1] - lat_range[-2]]
pad_val = np.pad(grid.to_numpy(), 1, mode="edge")
cs_fill = _ax.contourf(pad_lon, pad_lat, pad_val, levels=levels)
cs_line = _ax.contour(pad_lon, pad_lat, pad_val, levels=levels)
plt.close("all")


# Natural Earth land polygons and country borders, clipped to the frame plus a margin
def load_ne(name):
    with urllib.request.urlopen(NE_URL + name + ".geojson", timeout=60) as resp:
        return json.load(resp)["features"]


clip_box = Bbox([[frame_lon[0] - 2, frame_lat[0] - 2], [frame_lon[1] + 2, frame_lat[1] + 2]])
land_rings = []
for feat in load_ne("ne_50m_land"):
    geom = feat["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        ring = np.asarray(poly[0])
        if ring[:, 0].max() < clip_box.x0 or ring[:, 0].min() > clip_box.x1:
            continue
        if ring[:, 1].max() < clip_box.y0 or ring[:, 1].min() > clip_box.y1:
            continue
        land_rings += Path(ring).clip_to_bbox(clip_box).to_polygons(closed_only=True)

border_lines = []
for feat in load_ne("ne_50m_admin_0_boundary_lines_land"):
    geom = feat["geometry"]
    lines = geom["coordinates"] if geom["type"] == "MultiLineString" else [geom["coordinates"]]
    for line in lines:
        border_lines += Path(np.asarray(line)).clip_to_bbox(clip_box).to_polygons(closed_only=False)

land_paths = [Path(r) for r in land_rings]


def on_land(lon, lat):
    return any(p.contains_point((lon, lat)) for p in land_paths)


fig = go.Figure()

# Filled bands, opaque. Plotly's geo fill='toself' picks the interior from the ring's
# winding order, so every ring is normalised to clockwise (negative shoelace area).
for i, segs in enumerate(cs_fill.allsegs):
    for seg in segs:
        if len(seg) < 3:
            continue
        x, y = seg[:, 0], seg[:, 1]
        signed_area = np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) / 2
        seg = seg[::-1] if signed_area > 0 else seg
        fig.add_trace(
            go.Scattergeo(
                lon=seg[:, 0].tolist(),
                lat=seg[:, 1].tolist(),
                mode="lines",
                fill="toself",
                fillcolor=band_colors[i],
                line=dict(width=0.5, color=band_colors[i]),
                showlegend=False,
                hoverinfo="skip",
            )
        )

# Isolines with a page-colored halo underneath, so each stays visible on every band
for i, segs in enumerate(cs_line.allsegs):
    for seg in segs:
        if len(seg) < 2:
            continue
        for width, color in ((4.0, PAGE_BG), (1.6, INK)):
            fig.add_trace(
                go.Scattergeo(
                    lon=seg[:, 0].tolist(),
                    lat=seg[:, 1].tolist(),
                    mode="lines",
                    line=dict(width=width, color=color),
                    showlegend=False,
                    hovertemplate=f"{levels[i]:.0f}°C<extra></extra>" if color == INK else None,
                    hoverinfo=None if color == INK else "skip",
                )
            )

# Land, coastlines and borders: one opaque layer above the bands
for ring in land_rings:
    fig.add_trace(
        go.Scattergeo(
            lon=ring[:, 0].tolist(),
            lat=ring[:, 1].tolist(),
            mode="lines",
            fill="toself",
            fillcolor=LAND_COLOR,
            line=dict(width=1.2, color=COAST_COLOR),
            showlegend=False,
            hoverinfo="skip",
        )
    )
for line in border_lines:
    fig.add_trace(
        go.Scattergeo(
            lon=line[:, 0].tolist(),
            lat=line[:, 1].tolist(),
            mode="lines",
            line=dict(width=0.8, color=COAST_COLOR, dash="dot"),
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Place names at their own latitude and longitude
places = pd.DataFrame(
    {"name": ["Newfoundland", "Ireland", "Azores"], "lon": [-56.0, -8.0, -28.0], "lat": [48.5, 53.2, 38.5]}
)
place_side = ["middle right", "middle left", "middle right"]

# Value labels sit on their own isoline, over the sea, clear of the frame edge and of the places
label_pts = []
for i, segs in enumerate(cs_line.allsegs):
    if levels[i] % LABEL_EVERY:
        continue
    for seg in segs:
        ok = (
            (seg[:, 0] > frame_lon[0] + 6)
            & (seg[:, 0] < frame_lon[1] - 6)
            & (seg[:, 1] > frame_lat[0] + 1.5)
            & (seg[:, 1] < frame_lat[1] - 1.5)
        )
        free = [
            j
            for j in np.flatnonzero(ok)
            if not on_land(*seg[j]) and np.hypot(seg[j, 0] - places["lon"], seg[j, 1] - places["lat"]).min() > 6
        ]
        if free:
            j = min(free, key=lambda k: abs(k - len(seg) // 2))
            label_pts.append((seg[j, 0], seg[j, 1], f"{levels[i]:.0f}°C"))


# A label stands on a plate: block glyphs in the page colour, drawn right below the text
def plated_text(lons, lats, texts, position, size=12):
    mono = dict(family="DejaVu Sans Mono, monospace", size=size)
    plate = ["█" * (len(t) + 1) for t in texts]
    fig.add_trace(
        go.Scattergeo(
            lon=lons,
            lat=lats,
            mode="text",
            text=plate,
            textposition=position,
            textfont=dict(color=PAGE_BG, **mono),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scattergeo(
            lon=lons,
            lat=lats,
            mode="text",
            text=texts,
            textposition=position,
            textfont=dict(color=INK, **mono),
            showlegend=False,
            hoverinfo="skip",
        )
    )


plated_text([p[0] for p in label_pts], [p[1] for p in label_pts], [p[2] for p in label_pts], "middle center")
fig.add_trace(
    go.Scattergeo(
        lon=places["lon"],
        lat=places["lat"],
        mode="markers",
        marker=dict(size=9, color=ELEVATED_BG, line=dict(width=2, color=INK)),
        showlegend=False,
        hovertemplate="%{text}<extra></extra>",
        text=places["name"],
    )
)
for side in sorted(set(place_side)):
    sel = places[[s == side for s in place_side]]
    plated_text(list(sel["lon"]), list(sel["lat"]), list(sel["name"]), side)

# Dummy trace for the stepped colour bar: the same ten steps as the bands
fig.add_trace(
    go.Scattergeo(
        lon=[None],
        lat=[None],
        mode="markers",
        marker=dict(
            color=[t_min],
            colorscale=stepped_scale,
            cmin=t_min,
            cmax=t_max,
            showscale=True,
            colorbar=dict(
                title=dict(text="Temperature (°C)", font=dict(size=12, color=INK)),
                tickfont=dict(size=12, color=INK_SOFT),
                tickvals=list(levels[levels % LABEL_EVERY == 0][1:-1]),
                ticks="outside",
                ticklen=4,
                tickcolor=INK_SOFT,
                len=0.75,
                thickness=20,
                bgcolor=ELEVATED_BG,
                bordercolor=INK_SOFT,
                borderwidth=1,
                x=1.0,
            ),
        ),
        showlegend=False,
    )
)

# Canvas: the map area gets exactly the aspect of the frame, so the bands fill it edge to edge
W, H = 800, 450
MARGIN_T, MARGIN_B, MARGIN_R = 50, 20, 110
mercator_y = lambda lat: np.arcsinh(np.tan(np.radians(lat)))  # noqa: E731
aspect = np.radians(frame_lon[1] - frame_lon[0]) / (mercator_y(frame_lat[1]) - mercator_y(frame_lat[0]))
map_w = (H - MARGIN_T - MARGIN_B) * aspect
margin_l = max(10, (W - MARGIN_R - map_w) / 2)

fig.update_geos(
    projection_type="mercator",
    center=dict(
        lon=float(np.mean(frame_lon)),
        lat=float(np.degrees(np.arctan(np.sinh((mercator_y(frame_lat[0]) + mercator_y(frame_lat[1])) / 2)))),
    ),
    lataxis_range=list(frame_lat),
    lonaxis_range=list(frame_lon),
    showcoastlines=False,
    showland=False,
    showocean=False,
    showlakes=False,
    showcountries=False,
    bgcolor=PAGE_BG,
    showframe=True,
    framecolor=INK_SOFT,
    framewidth=1,
)

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    title=dict(
        text="North Atlantic SST · contour-map-geographic · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK),
        x=0.5,
        xanchor="center",
    ),
    font=dict(color=INK),
    margin=dict(l=margin_l, r=W - margin_l - map_w, t=MARGIN_T, b=MARGIN_B),
)

fig.write_image(f"plot-{THEME}.png", width=W, height=H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
