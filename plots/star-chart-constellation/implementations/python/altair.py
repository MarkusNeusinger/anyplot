"""anyplot.ai
star-chart-constellation: Star Chart with Constellations
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Sky disc: dark in both themes, so every mark inside it keeps one color per theme
SKY = "#0D1322"
SKY_INK = "#F0EFE8"  # text on the sky
SKY_SOFT = "#A9ADBD"  # grid, field stars
STAR = "#FFF4CC"  # pale-yellow stars
BRAND = "#009E73"  # Imprint position 1 — constellation figures
AMBER = "#DDCC77"  # Imprint amber anchor — Summer Triangle highlight

# Constants
FIELD = "field"  # constellation value of stars that belong to no stick figure
SKY_EDGE_DEC = -18  # declination of the circular sky boundary

# Columns: set these to your table's column names
STAR_ID = "star_id"  # role: star_id
RA = "ra"  # role: ra
DEC = "dec"  # role: dec
MAGNITUDE = "magnitude"  # role: magnitude
CONSTELLATION = "constellation"  # role: constellation
LINKS = "links"  # role: links

# Data: replace this block with your own table, for example df = pd.read_csv("stars.csv")
np.random.seed(42)

# Major constellation stars with RA (hours) and Dec (degrees)
stars_data = [
    # Orion
    ("Betelgeuse", 5.92, 7.41, 0.42, "Ori"),
    ("Rigel", 5.24, -8.20, 0.13, "Ori"),
    ("Bellatrix", 5.42, 6.35, 1.64, "Ori"),
    ("Mintaka", 5.53, -0.30, 2.23, "Ori"),
    ("Alnilam", 5.60, -1.20, 1.69, "Ori"),
    ("Alnitak", 5.68, -1.94, 1.77, "Ori"),
    ("Saiph", 5.80, -9.67, 2.09, "Ori"),
    # Ursa Major (Big Dipper)
    ("Dubhe", 11.06, 61.75, 1.79, "UMa"),
    ("Merak", 11.03, 56.38, 2.37, "UMa"),
    ("Phecda", 11.90, 53.69, 2.44, "UMa"),
    ("Megrez", 12.26, 57.03, 3.31, "UMa"),
    ("Alioth", 12.90, 55.96, 1.77, "UMa"),
    ("Mizar", 13.40, 54.93, 2.27, "UMa"),
    ("Alkaid", 13.79, 49.31, 1.86, "UMa"),
    # Cassiopeia
    ("Schedar", 0.68, 56.54, 2.23, "Cas"),
    ("Caph", 0.15, 59.15, 2.27, "Cas"),
    ("Gamma Cas", 0.95, 60.72, 2.47, "Cas"),
    ("Ruchbah", 1.36, 60.24, 2.68, "Cas"),
    ("Segin", 1.91, 63.67, 3.37, "Cas"),
    # Leo
    ("Regulus", 10.14, 11.97, 1.35, "Leo"),
    ("Denebola", 11.82, 14.57, 2.14, "Leo"),
    ("Algieba", 10.33, 19.84, 2.28, "Leo"),
    ("Zosma", 11.24, 20.52, 2.56, "Leo"),
    ("Chertan", 11.24, 15.43, 3.34, "Leo"),
    # Cygnus
    ("Deneb", 20.69, 45.28, 1.25, "Cyg"),
    ("Sadr", 20.37, 40.26, 2.20, "Cyg"),
    ("Gienah Cyg", 20.77, 33.97, 2.46, "Cyg"),
    ("Albireo", 19.51, 27.96, 3.08, "Cyg"),
    ("Delta Cyg", 19.75, 45.13, 2.87, "Cyg"),
    # Lyra
    ("Vega", 18.62, 38.78, 0.03, "Lyr"),
    ("Sheliak", 18.83, 33.36, 3.45, "Lyr"),
    ("Sulafat", 18.98, 32.69, 3.24, "Lyr"),
    # Gemini
    ("Castor", 7.58, 31.89, 1.58, "Gem"),
    ("Pollux", 7.76, 28.03, 1.14, "Gem"),
    ("Alhena", 6.63, 16.40, 1.93, "Gem"),
    ("Wasat", 7.07, 21.98, 3.53, "Gem"),
    ("Mebsuta", 6.73, 25.13, 2.98, "Gem"),
    # Taurus
    ("Aldebaran", 4.60, 16.51, 0.85, "Tau"),
    ("Elnath", 5.44, 28.61, 1.65, "Tau"),
    ("Alcyone", 3.79, 24.11, 2.87, "Tau"),
    ("Tianguan", 5.63, 21.14, 3.00, "Tau"),
    # Bootes
    ("Arcturus", 14.26, 19.18, -0.05, "Boo"),
    ("Izar", 14.75, 27.07, 2.37, "Boo"),
    ("Muphrid", 13.91, 18.40, 2.68, "Boo"),
    ("Nekkar", 15.03, 40.39, 3.50, "Boo"),
    # Aquila
    ("Altair", 19.85, 8.87, 0.76, "Aql"),
    ("Tarazed", 19.77, 10.61, 2.72, "Aql"),
    ("Alshain", 19.92, 6.41, 3.71, "Aql"),
    # Corona Borealis
    ("Alphecca", 15.58, 26.71, 2.23, "CrB"),
    ("Nusakan", 15.46, 29.11, 3.68, "CrB"),
    ("Gamma CrB", 15.71, 26.30, 3.84, "CrB"),
    ("Delta CrB", 15.83, 26.07, 4.63, "CrB"),
    ("Epsilon CrB", 15.96, 26.88, 4.15, "CrB"),
    # Hercules
    ("Kornephoros", 16.50, 21.49, 2.77, "Her"),
    ("Zeta Her", 16.69, 31.60, 2.81, "Her"),
    ("Eta Her", 16.71, 38.92, 3.49, "Her"),
    ("Pi Her", 17.25, 36.81, 3.16, "Her"),
    ("Epsilon Her", 17.00, 30.93, 3.92, "Her"),
    ("Delta Her", 17.25, 24.84, 3.14, "Her"),
    # Draco
    ("Eltanin", 17.94, 51.49, 2.23, "Dra"),
    ("Rastaban", 17.51, 52.30, 2.79, "Dra"),
    ("Grumium", 17.89, 56.87, 3.75, "Dra"),
    ("Thuban", 14.07, 64.38, 3.65, "Dra"),
    # Perseus
    ("Mirfak", 3.41, 49.86, 1.80, "Per"),
    ("Algol", 3.14, 40.96, 2.12, "Per"),
    ("Zeta Per", 3.90, 31.88, 2.85, "Per"),
    ("Epsilon Per", 3.96, 40.01, 2.89, "Per"),
    # Auriga
    ("Capella", 5.27, 46.00, 0.08, "Aur"),
    ("Menkalinan", 5.99, 44.95, 1.90, "Aur"),
    ("Theta Aur", 5.99, 37.21, 2.62, "Aur"),
    # Ursa Minor
    ("Polaris", 2.53, 89.26, 1.98, "UMi"),
    ("Yildun", 17.54, 86.59, 4.35, "UMi"),
    ("Epsilon UMi", 16.77, 82.04, 4.21, "UMi"),
    ("Zeta UMi", 15.73, 77.79, 4.29, "UMi"),
    ("Kochab", 14.85, 74.16, 2.08, "UMi"),
    ("Pherkad", 15.35, 71.83, 3.05, "UMi"),
    ("Eta UMi", 16.29, 75.76, 4.95, "UMi"),
    # Cepheus
    ("Alderamin", 21.31, 62.59, 2.45, "Cep"),
    ("Alfirk", 21.48, 70.56, 3.23, "Cep"),
    ("Errai", 23.66, 77.63, 3.21, "Cep"),
    ("Iota Cep", 22.83, 66.20, 3.52, "Cep"),
    ("Zeta Cep", 22.18, 58.20, 3.35, "Cep"),
    # Andromeda
    ("Alpheratz", 0.14, 29.09, 2.06, "And"),
    ("Delta And", 0.66, 30.86, 3.27, "And"),
    ("Mirach", 1.16, 35.62, 2.05, "And"),
    ("Almach", 2.06, 42.33, 2.26, "And"),
    # Pegasus
    ("Markab", 23.08, 15.21, 2.49, "Peg"),
    ("Scheat", 23.06, 28.08, 2.42, "Peg"),
    ("Algenib", 0.22, 15.18, 2.83, "Peg"),
    # Canis Minor
    ("Procyon", 7.65, 5.22, 0.34, "CMi"),
    ("Gomeisa", 7.45, 8.29, 2.89, "CMi"),
    # Aries
    ("Hamal", 2.12, 23.46, 2.01, "Ari"),
    ("Sheratan", 1.91, 20.81, 2.64, "Ari"),
    ("Mesarthim", 1.89, 19.29, 3.88, "Ari"),
    # Delphinus
    ("Sualocin", 20.66, 15.91, 3.77, "Del"),
    ("Gamma Del", 20.78, 16.12, 4.27, "Del"),
    ("Delta Del", 20.72, 15.07, 4.43, "Del"),
    ("Rotanev", 20.63, 14.60, 3.63, "Del"),
    ("Epsilon Del", 20.55, 11.30, 4.03, "Del"),
]

# Background field stars: uniform on the sphere above the sky boundary, fainter than mag 5
n_field = 200
field_ra = np.random.uniform(0, 24, n_field)
field_dec = np.degrees(
    np.arcsin(np.random.uniform(np.sin(np.radians(SKY_EDGE_DEC + 3)), np.sin(np.radians(85)), n_field))
)
field_mag = np.random.uniform(3.8, 5.0, n_field)

df = pd.DataFrame(stars_data, columns=[STAR_ID, RA, DEC, MAGNITUDE, CONSTELLATION])
field = pd.DataFrame(
    {
        STAR_ID: [f"field-{i + 1:03d}" for i in range(n_field)],
        RA: field_ra,
        DEC: field_dec,
        MAGNITUDE: field_mag,
        CONSTELLATION: FIELD,
    }
)
df = pd.concat([df, field], ignore_index=True)

# Constellation line edges (pairs of star names)
edges_list = [
    # Orion
    ("Betelgeuse", "Bellatrix"),
    ("Bellatrix", "Mintaka"),
    ("Mintaka", "Alnilam"),
    ("Alnilam", "Alnitak"),
    ("Betelgeuse", "Alnitak"),
    ("Bellatrix", "Rigel"),
    ("Betelgeuse", "Saiph"),
    ("Rigel", "Saiph"),
    ("Mintaka", "Saiph"),
    # Ursa Major (Big Dipper)
    ("Dubhe", "Merak"),
    ("Merak", "Phecda"),
    ("Phecda", "Megrez"),
    ("Megrez", "Alioth"),
    ("Alioth", "Mizar"),
    ("Mizar", "Alkaid"),
    ("Megrez", "Dubhe"),
    # Cassiopeia
    ("Caph", "Schedar"),
    ("Schedar", "Gamma Cas"),
    ("Gamma Cas", "Ruchbah"),
    ("Ruchbah", "Segin"),
    # Leo
    ("Regulus", "Chertan"),
    ("Chertan", "Zosma"),
    ("Zosma", "Denebola"),
    ("Regulus", "Algieba"),
    ("Algieba", "Zosma"),
    # Cygnus (Northern Cross)
    ("Deneb", "Sadr"),
    ("Sadr", "Gienah Cyg"),
    ("Gienah Cyg", "Albireo"),
    ("Sadr", "Delta Cyg"),
    # Lyra
    ("Vega", "Sheliak"),
    ("Sheliak", "Sulafat"),
    ("Sulafat", "Vega"),
    # Gemini
    ("Castor", "Pollux"),
    ("Pollux", "Wasat"),
    ("Wasat", "Alhena"),
    ("Castor", "Mebsuta"),
    # Taurus
    ("Aldebaran", "Tianguan"),
    ("Tianguan", "Elnath"),
    ("Aldebaran", "Alcyone"),
    # Bootes
    ("Arcturus", "Izar"),
    ("Arcturus", "Muphrid"),
    ("Izar", "Nekkar"),
    # Aquila
    ("Altair", "Tarazed"),
    ("Altair", "Alshain"),
    # Corona Borealis
    ("Epsilon CrB", "Alphecca"),
    ("Alphecca", "Nusakan"),
    ("Alphecca", "Gamma CrB"),
    ("Gamma CrB", "Delta CrB"),
    ("Delta CrB", "Epsilon CrB"),
    # Hercules (keystone)
    ("Kornephoros", "Zeta Her"),
    ("Zeta Her", "Eta Her"),
    ("Eta Her", "Pi Her"),
    ("Pi Her", "Epsilon Her"),
    ("Epsilon Her", "Delta Her"),
    ("Delta Her", "Kornephoros"),
    # Draco
    ("Eltanin", "Rastaban"),
    ("Rastaban", "Grumium"),
    ("Grumium", "Thuban"),
    # Perseus
    ("Mirfak", "Algol"),
    ("Mirfak", "Epsilon Per"),
    ("Epsilon Per", "Zeta Per"),
    # Auriga
    ("Capella", "Menkalinan"),
    ("Menkalinan", "Theta Aur"),
    # Ursa Minor
    ("Polaris", "Yildun"),
    ("Yildun", "Epsilon UMi"),
    ("Epsilon UMi", "Zeta UMi"),
    ("Zeta UMi", "Kochab"),
    ("Kochab", "Pherkad"),
    ("Pherkad", "Eta UMi"),
    ("Eta UMi", "Zeta UMi"),
    # Cepheus
    ("Alderamin", "Alfirk"),
    ("Alfirk", "Errai"),
    ("Errai", "Iota Cep"),
    ("Iota Cep", "Zeta Cep"),
    ("Zeta Cep", "Alderamin"),
    # Andromeda
    ("Alpheratz", "Delta And"),
    ("Delta And", "Mirach"),
    ("Mirach", "Almach"),
    # Pegasus (Great Square, shares Alpheratz)
    ("Markab", "Scheat"),
    ("Scheat", "Alpheratz"),
    ("Alpheratz", "Algenib"),
    ("Algenib", "Markab"),
    # Canis Minor
    ("Procyon", "Gomeisa"),
    # Aries
    ("Hamal", "Sheratan"),
    ("Sheratan", "Mesarthim"),
    # Delphinus
    ("Sualocin", "Gamma Del"),
    ("Gamma Del", "Delta Del"),
    ("Delta Del", "Rotanev"),
    ("Rotanev", "Sualocin"),
    ("Delta Del", "Epsilon Del"),
]
# Each star lists the stars its stick-figure lines run to
links = {}
for s1, s2 in edges_list:
    links.setdefault(s1, []).append(s2)
df = df.join(pd.Series(links, name=LINKS), on=STAR_ID)

# Plot: Vega-Lite projects longitude/latitude itself (stereographic, centered on the north celestial pole)
LON, LAT, LON2, LAT2 = "lon", "lat", "lon2", "lat2"
df[LON] = df[RA] * 15.0  # right ascension in degrees
df[LAT] = df[DEC]
named_stars = df[df[CONSTELLATION] != FIELD]
field_stars = df[df[CONSTELLATION] == FIELD]

# Stick figures: one row per star pair, both ends looked up by name
coords = df.set_index(STAR_ID)[[LON, LAT]]
pairs = df[[STAR_ID, LINKS]].explode(LINKS).dropna()
edges_df = pd.DataFrame(
    {
        LON: coords.loc[pairs[STAR_ID], LON].to_numpy(),
        LAT: coords.loc[pairs[STAR_ID], LAT].to_numpy(),
        LON2: coords.loc[pairs[LINKS], LON].to_numpy(),
        LAT2: coords.loc[pairs[LINKS], LAT].to_numpy(),
    }
)


def centroid(rows):
    """Circular mean of right ascension, plain mean of declination."""
    lon = np.arctan2(np.sin(np.radians(rows[LON])).mean(), np.cos(np.radians(rows[LON])).mean())
    return pd.Series({LON: np.degrees(lon) % 360, LAT: rows[LAT].mean()})


# Constellation names sit at the centroid of their stars, nudged (degrees) where figures crowd
label_df = named_stars.groupby(CONSTELLATION)[[LON, LAT]].apply(centroid).reset_index()
constellation_names = {
    "Ori": "Orion",
    "UMa": "Ursa Major",
    "Cas": "Cassiopeia",
    "Leo": "Leo",
    "Cyg": "Cygnus",
    "Lyr": "Lyra",
    "Gem": "Gemini",
    "Tau": "Taurus",
    "Boo": "Boötes",
    "Aql": "Aquila",
    "CrB": "Corona Borealis",
    "Her": "Hercules",
    "Dra": "Draco",
    "Per": "Perseus",
    "Aur": "Auriga",
    "UMi": "Ursa Minor",
    "Cep": "Cepheus",
    "And": "Andromeda",
    "Peg": "Pegasus",
    "CMi": "Canis Minor",
    "Ari": "Aries",
    "Del": "Delphinus",
}
label_df["name"] = label_df[CONSTELLATION].map(constellation_names)
label_nudge = {
    "Cyg": (-6, -5),
    "Lyr": (-9, 0),
    "Her": (6, 0),
    "CrB": (14, -3),
    "Per": (-8, 0),
    "Cas": (-10, 0),
    "Aql": (6, -5),
    "Del": (14, 0),
}  # (degrees of right ascension, degrees of declination)
for abbr, (dlon, dlat) in label_nudge.items():
    mask = label_df[CONSTELLATION] == abbr
    label_df.loc[mask, LON] += dlon
    label_df.loc[mask, LAT] += dlat
# Extra pixel offsets (right, down) that move a name off its own stars and lines
label_shift = {
    "Boo": (40, 0),
    "CrB": (25, -22),
    "Her": (45, 13),
    "Dra": (0, -9),
    "UMi": (-53, 16),
    "Cyg": (-12, 49),
    "Per": (-2, -14),
    "Peg": (-7, 42),
    "And": (46, 11),
    "Cas": (0, 31),
    "Cep": (12, -8),
    "Tau": (0, -21),
    "Aur": (0, -11),
    "Ori": (3, -19),
    "Gem": (-2, -11),
    "Aql": (0, 10),
}
label_df["dx"] = label_df[CONSTELLATION].map(lambda a: label_shift.get(a, (0, 0))[0])
label_df["dy"] = label_df[CONSTELLATION].map(lambda a: label_shift.get(a, (0, 0))[1]) - 16

# Summer Triangle asterism (Vega, Deneb, Altair) as the focal point
triangle_stars = ["Vega", "Deneb", "Altair"]
tri = coords.loc[triangle_stars].reset_index()
triangle_edges = pd.DataFrame(
    {
        LON: tri[LON].to_numpy(),
        LAT: tri[LAT].to_numpy(),
        LON2: np.roll(tri[LON].to_numpy(), -1),
        LAT2: np.roll(tri[LAT].to_numpy(), -1),
    }
)
triangle_label = centroid(tri).to_frame().T.assign(text="Summer Triangle")

# Grid labels: right ascension hours around the rim, declination along one meridian
rim = pd.DataFrame({LON: np.arange(0, 360, 45.0), LAT: SKY_EDGE_DEC + 4})
rim["text"] = (rim[LON] / 15).astype(int).astype(str) + "h"
dec_ticks = pd.DataFrame({LAT: [0.0, 30.0, 60.0], LON: 9.4 * 15.0})
dec_ticks["text"] = dec_ticks[LAT].astype(int).astype(str) + "°"

# Projection: north celestial pole at the center, east turning clockwise as seen from inside the sphere
projection = alt.Projection(
    type="stereographic", rotate=[0, -90, 0], reflectX=True, clipAngle=90 - SKY_EDGE_DEC, scale=186
)

sky = alt.Chart(alt.sphere()).mark_geoshape(fill=SKY, stroke=INK_SOFT, strokeWidth=1.5)
grid = alt.Chart(alt.graticule(step=[45, 30])).mark_geoshape(
    fill=None, stroke=SKY_SOFT, strokeWidth=0.8, strokeDash=[4, 5], opacity=0.45
)
rim_labels = (
    alt.Chart(rim)
    .mark_text(fontSize=13, color=SKY_SOFT, fontWeight="bold")
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", text="text:N")
)
dec_labels = (
    alt.Chart(dec_ticks)
    .mark_text(fontSize=12, color=SKY_SOFT, dy=-6)
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", text="text:N")
)

# Magnitude → size: brighter (lower magnitude) is larger; the same scale serves the legend
size_scale = alt.Scale(type="pow", exponent=0.5, domain=[df[MAGNITUDE].min(), df[MAGNITUDE].max()], range=[170, 3])
star_size = alt.Size(
    f"{MAGNITUDE}:Q",
    scale=size_scale,
    legend=alt.Legend(
        title="Magnitude",
        values=[0, 2, 4],
        orient="none",
        legendX=0,
        legendY=0,
        fillColor=SKY,
        strokeColor=INK_SOFT,
        padding=8,
        titleColor=SKY_INK,
        labelColor=SKY_INK,
        titleFontSize=13,
        labelFontSize=12,
        symbolFillColor=STAR,
        symbolStrokeColor=SKY,
        symbolOpacity=1,
    ),
)

field_points = (
    alt.Chart(field_stars)
    .mark_circle(color=STAR, opacity=0.45)
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", size=star_size)
)
lines = (
    alt.Chart(edges_df)
    .mark_rule(strokeWidth=1.5, opacity=0.8, color=BRAND)
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", longitude2=f"{LON2}:Q", latitude2=f"{LAT2}:Q")
)
triangle_lines = (
    alt.Chart(triangle_edges)
    .mark_rule(strokeWidth=2, strokeDash=[6, 4], color=AMBER)
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", longitude2=f"{LON2}:Q", latitude2=f"{LAT2}:Q")
)
star_points = (
    alt.Chart(named_stars)
    .mark_circle(color=STAR, opacity=1, stroke=SKY, strokeWidth=0.8)
    .encode(
        longitude=f"{LON}:Q",
        latitude=f"{LAT}:Q",
        size=star_size,
        tooltip=[
            alt.Tooltip(f"{STAR_ID}:N", title=STAR_ID),
            alt.Tooltip(f"{CONSTELLATION}:N", title=CONSTELLATION),
            alt.Tooltip(f"{MAGNITUDE}:Q", title=MAGNITUDE),
            alt.Tooltip(f"{RA}:Q", title="RA (h)"),
            alt.Tooltip(f"{DEC}:Q", title="Dec (°)"),
        ],
    )
)
# One text layer per name: the pixel offset (dx, dy) is a mark property, which projected text honours
names = [
    alt.Chart(label_df[label_df[CONSTELLATION] == row[CONSTELLATION]])
    .mark_text(fontSize=13, fontWeight="bold", color=SKY_INK, dx=row["dx"], dy=row["dy"])
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", text="name:N")
    for _, row in label_df.iterrows()
]
triangle_name = (
    alt.Chart(triangle_label)
    .mark_text(fontSize=13, fontStyle="italic", fontWeight="bold", color=AMBER, dx=121, dy=-15)
    .encode(longitude=f"{LON}:Q", latitude=f"{LAT}:Q", text="text:N")
)

chart = (
    alt.layer(
        sky, grid, rim_labels, dec_labels, field_points, lines, triangle_lines, star_points, *names, triangle_name
    )
    .project(**projection.to_dict())
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            text="star-chart-constellation · python · altair · anyplot.ai",
            subtitle="Stereographic projection from the north celestial pole · Summer Triangle highlighted",
            fontSize=16,
            subtitleFontSize=12,
            anchor="middle",
            color=INK,
            subtitleColor=INK_SOFT,
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
)

# Save PNG (square target) + interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
