""" anyplot.ai
chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-31
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per gamut in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAMUT, WHITE_POINT = "gamut", "white point"
LABEL_SPACING = 0.043  # least distance between two printed wavelength labels, as a share of the axis span
LABEL_OFFSET = 0.03  # distance of a wavelength label from its mark, as a share of the axis span
FILL_CELLS = 360  # fill resolution across the wider axis
# Marks drawn on the colored fill take the dark ink with a light halo, because the fill is
# the same bright sRGB field in both themes
FILL_INK, FILL_HALO = "#1A1A17", "#FAF8F1"
# Linear sRGB from CIE XYZ (IEC 61966-2-1)
XYZ_TO_SRGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])


def inside_polygon(px, py, polygon):
    """Even-odd ray casting: True where the point (px, py) lies inside the closed polygon."""
    inside = np.zeros(px.shape, dtype=bool)
    for (x1, y1), (x2, y2) in zip(polygon, np.roll(polygon, -1, axis=0), strict=True):
        crosses = (y1 > py) != (y2 > py)
        inside ^= crosses & (px < x1 + (py - y1) * (x2 - x1) / ((y2 - y1) or 1.0))
    return inside


# Columns: set these to your table's column names
LAYER = "Layer"  # role: layer
NAME = "Name"  # role: name
WAVELENGTH = "Wavelength (nm)"  # role: wavelength_nm
CIE_X = "CIE x"  # role: x
CIE_Y = "CIE y"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("chromaticities.csv")
# Spectral locus, CIE 1931 2-degree observer, 380 to 700 nm in 5 nm steps:
# National Bureau of Standards Monograph 104, Colorimetry (1968), Table 2(a), public domain
locus = np.array(
    [
        [0.1741, 0.0050], [0.1740, 0.0050], [0.1738, 0.0049], [0.1736, 0.0049], [0.1733, 0.0048],
        [0.1730, 0.0048], [0.1726, 0.0048], [0.1721, 0.0048], [0.1714, 0.0051], [0.1703, 0.0058],
        [0.1689, 0.0069], [0.1669, 0.0086], [0.1644, 0.0109], [0.1611, 0.0138], [0.1566, 0.0177],
        [0.1510, 0.0227], [0.1440, 0.0297], [0.1355, 0.0399], [0.1241, 0.0578], [0.1096, 0.0868],
        [0.0913, 0.1327], [0.0687, 0.2007], [0.0454, 0.2950], [0.0235, 0.4127], [0.0082, 0.5384],
        [0.0039, 0.6548], [0.0139, 0.7502], [0.0389, 0.8120], [0.0743, 0.8338], [0.1142, 0.8262],
        [0.1547, 0.8059], [0.1929, 0.7816], [0.2296, 0.7543], [0.2658, 0.7243], [0.3016, 0.6923],
        [0.3373, 0.6589], [0.3731, 0.6245], [0.4087, 0.5896], [0.4441, 0.5547], [0.4788, 0.5202],
        [0.5125, 0.4866], [0.5448, 0.4544], [0.5752, 0.4242], [0.6029, 0.3965], [0.6270, 0.3725],
        [0.6482, 0.3514], [0.6658, 0.3340], [0.6801, 0.3197], [0.6915, 0.3083], [0.7006, 0.2993],
        [0.7079, 0.2920], [0.7140, 0.2859], [0.7190, 0.2809], [0.7230, 0.2770], [0.7260, 0.2740],
        [0.7283, 0.2717], [0.7300, 0.2700], [0.7311, 0.2689], [0.7320, 0.2680], [0.7327, 0.2673],
        [0.7334, 0.2666], [0.7340, 0.2660], [0.7344, 0.2656], [0.7346, 0.2654], [0.7347, 0.2653],
    ]
)  # fmt: skip
locus_rows = pd.DataFrame(
    {LAYER: "locus", NAME: "Spectral locus", WAVELENGTH: np.arange(380, 701, 5), CIE_X: locus[:, 0], CIE_Y: locus[:, 1]}
)
# Display gamuts (ITU-R BT.709 / sRGB and ITU-R BT.2020 primaries, red, green, blue) and D65
standard_rows = pd.DataFrame(
    {
        LAYER: [GAMUT] * 6 + [WHITE_POINT],
        NAME: ["sRGB"] * 3 + ["Rec. 2020"] * 3 + ["D65"],
        CIE_X: [0.64, 0.30, 0.15, 0.708, 0.170, 0.131, 0.3127],
        CIE_Y: [0.33, 0.60, 0.06, 0.292, 0.797, 0.046, 0.3290],
    }
)
# Invented chromaticities of marine and weather-station light sources, not measured values
sample_rows = pd.DataFrame(
    {
        LAYER: "sample",
        NAME: [
            "Starboard light LED",
            "Port light LED",
            "Storm-warning beacon",
            "Radar display phosphor",
            "Buoy cyan LED",
            "Underwater sensor LED",
        ],
        CIE_X: [0.205, 0.655, 0.565, 0.300, 0.105, 0.145],
        CIE_Y: [0.690, 0.325, 0.425, 0.545, 0.330, 0.065],
    }
)
df = pd.concat([locus_rows, standard_rows, sample_rows], ignore_index=True)

# Plot: reads only df and the constants above
# Locus rows are the rows with a wavelength; a layer the code does not know is drawn as a sample
spectral = df[df[WAVELENGTH].notna()].dropna(subset=[CIE_X, CIE_Y]).sort_values(WAVELENGTH)
points = df[df[WAVELENGTH].isna()].dropna(subset=[CIE_X, CIE_Y])
gamuts = points[points[LAYER] == GAMUT]
whites = points[points[LAYER] == WHITE_POINT]
samples = points[~points[LAYER].isin([GAMUT, WHITE_POINT])]
outline = spectral[[CIE_X, CIE_Y]].to_numpy()
x_max = float(np.nanmax(outline[:, 0])) * 1.1
y_max = float(np.nanmax(outline[:, 1])) * 1.06
x_low = min(0.0, float(np.nanmin(outline[:, 0]))) - 0.05 * x_max
y_low = min(0.0, float(np.nanmin(outline[:, 1]))) - 0.05 * y_max
span = max(x_max - x_low, y_max - y_low)

# Fill: each chromaticity at Y = 1 converted to sRGB, negative channels clipped, normalized, gamma-encoded
step = span / FILL_CELLS
grid_x = np.arange(np.nanmin(outline[:, 0]), np.nanmax(outline[:, 0]), step) + step / 2
grid_y = np.arange(np.nanmin(outline[:, 1]), np.nanmax(outline[:, 1]), step) + step / 2
gx, gy = np.meshgrid(grid_x, grid_y)
inside = inside_polygon(gx, gy, outline)
xyz = np.stack([gx / gy, np.ones_like(gx), (1 - gx - gy) / gy], axis=-1)
rgb = np.clip(xyz @ XYZ_TO_SRGB.T, 0, None)
rgb = rgb / rgb.max(axis=-1, keepdims=True)
rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
rgba = np.dstack([rgb * 255, inside * 255.0]).round().astype(np.uint8)

fig = go.Figure()
fig.add_trace(
    go.Image(z=rgba, colormodel="rgba", x0=grid_x[0], dx=step, y0=grid_y[0], dy=step, hoverinfo="skip", name="Fill")
)

# Spectral locus closed by the line of purples
closed = pd.concat([spectral, spectral.iloc[[0]]])
fig.add_trace(
    go.Scatter(
        x=closed[CIE_X],
        y=closed[CIE_Y],
        mode="lines",
        line=dict(color=INK, width=2.5),
        name="Spectral locus",
        customdata=closed[WAVELENGTH],
        hovertemplate="%{customdata:.0f} nm<br>x %{x:.4f}, y %{y:.4f}<extra></extra>",
    )
)

# Wavelength labels: whole tens of nm, thinned so that no two sit closer than LABEL_SPACING
wavelengths = spectral[WAVELENGTH].to_numpy()
candidates = np.flatnonzero((wavelengths % 10 == 0) | (np.arange(len(wavelengths)) == len(wavelengths) - 1))
picked = []
for k in candidates:
    if all(np.hypot(*(outline[k] - outline[j])) >= LABEL_SPACING * span for j in picked):
        picked.append(k)
label_points = outline[picked]
label_nm = wavelengths[picked]
centre = outline.mean(axis=0)
outward = label_points - centre
outward = outward / np.hypot(outward[:, 0], outward[:, 1])[:, None]
text_points = label_points + outward * LABEL_OFFSET * span
fig.add_trace(
    go.Scatter(
        x=label_points[:, 0],
        y=label_points[:, 1],
        mode="markers",
        marker=dict(size=5, color=INK, line=dict(color=PAGE_BG, width=1)),
        showlegend=False,
        customdata=label_nm,
        hovertemplate="%{customdata:.0f} nm<br>x %{x:.4f}, y %{y:.4f}<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=text_points[:, 0],
        y=text_points[:, 1],
        mode="text",
        text=[f"{nm:.0f}" for nm in label_nm],
        textfont=dict(size=9, color=INK_SOFT),
        showlegend=False,
        hoverinfo="skip",
    )
)

# Gamut triangles: a contrasting halo under each colored outline keeps it readable on the fill
for i, (gamut, corners) in enumerate(gamuts.groupby(NAME, sort=False)):
    triangle = pd.concat([corners, corners.iloc[[0]]])
    fig.add_trace(
        go.Scatter(
            x=triangle[CIE_X],
            y=triangle[CIE_Y],
            mode="lines",
            line=dict(color=INK, width=6),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=triangle[CIE_X],
            y=triangle[CIE_Y],
            mode="lines+markers",
            line=dict(color=IMPRINT_PALETTE[i], width=3),
            marker=dict(size=8, color=IMPRINT_PALETTE[i], line=dict(color=INK, width=1.5)),
            name=f"{gamut} gamut",
            hovertemplate=f"{gamut} primary<br>x %{{x:.3f}}, y %{{y:.3f}}<extra></extra>",
        )
    )

# White point and samples, labeled beside their marks
fig.add_trace(
    go.Scatter(
        x=whites[CIE_X],
        y=whites[CIE_Y],
        mode="markers",
        marker=dict(size=13, symbol="circle-cross", color=FILL_HALO, line=dict(color=FILL_INK, width=2)),
        customdata=whites[NAME],
        name="White point",
        hovertemplate="%{customdata} white point<br>x %{x:.4f}, y %{y:.4f}<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=samples[CIE_X],
        y=samples[CIE_Y],
        mode="markers",
        marker=dict(size=10, symbol="diamond", color=FILL_INK, line=dict(color=FILL_HALO, width=1.5)),
        customdata=samples[NAME],
        name="Samples (invented)",
        hovertemplate="%{customdata} (invented)<br>x %{x:.3f}, y %{y:.3f}<extra></extra>",
    )
)
# Labels on a translucent light box; samples right of the white point take their label on the left
white_x = float(whites[CIE_X].mean()) if len(whites) else centre[0]
for marks, size in ((whites, 11), (samples, 9)):
    for name, px, py in zip(marks[NAME], marks[CIE_X], marks[CIE_Y], strict=True):
        on_left = marks is samples and px > white_x
        fig.add_annotation(
            x=px,
            y=py,
            text=str(name),
            showarrow=False,
            xanchor="right" if on_left else "left",
            xshift=-9 if on_left else 9,
            font=dict(size=size, color=FILL_INK),
            bgcolor="rgba(250,248,241,0.78)",
            borderpad=1,
        )

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin=dict(l=60, r=20, t=50, b=55),
    title=dict(text="chromaticity-cie1931-gamut · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    xaxis=dict(
        title=dict(text=CIE_X, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[x_low, x_max],
        nticks=10,
        gridcolor=GRID,
        showline=True,
        linecolor=INK_SOFT,
        zeroline=False,
        ticks="",
        constrain="domain",
    ),
    yaxis=dict(
        title=dict(text=CIE_Y, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[y_low, y_max],
        nticks=10,
        gridcolor=GRID,
        showline=True,
        linecolor=INK_SOFT,
        zeroline=False,
        ticks="",
        scaleanchor="x",
        scaleratio=1,
        constrain="domain",
    ),
    legend=dict(
        x=0.98,
        y=0.98,
        xanchor="right",
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(size=10, color=INK_SOFT),
        itemclick=False,
        itemdoubleclick=False,
    ),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
