""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import importlib
import os
import sys


# Drop script directory from sys.path so `altair` resolves the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
from PIL import Image


# Theme tokens — chrome flips with theme; Imprint palette data colors stay constant
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive dusk sky gradient (spec-authorized chrome above the ridgeline)
SKY_HORIZON = "#FFC58A" if THEME == "light" else "#5A3422"
SKY_MID = "#D89AA8" if THEME == "light" else "#2E1F35"
SKY_ZENITH = "#5C5078" if THEME == "light" else "#0C0E1A"
# Alpenglow rim — warm gold / rose-copper at the sky-to-silhouette boundary
ALPENGLOW = "#FFBA6A" if THEME == "light" else "#C88060"
# Silhouette — a dark solid shade of the brand green, the ridge line on top keeps #009E73
SILHOUETTE = "#0B3B30" if THEME == "light" else "#0E4A3B"

# Column constants
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
SUMMIT = "Summit"  # role: peak
IS_PEAK = "Annotated peak"  # role: extra
LEFT_SLOPE = "Left flank (m/°)"  # role: extra
RIGHT_SLOPE = "Right flank (m/°)"  # role: extra
FOCAL_SUMMIT = "Matterhorn"  # the anchor summit of the composition

# Data — all 16 major Wallis (Valais, CH) summits across a 180° horizontal sweep.
# Flank slopes (m/degree) shape each summit as a piecewise-linear tent.
summits = pd.DataFrame(
    [
        ("Weisshorn", 4506, 9, 280, 200),
        ("Zinalrothorn", 4221, 22, 180, 250),
        ("Ober Gabelhorn", 4063, 30, 220, 180),
        ("Dent Blanche", 4358, 42, 200, 300),
        ("Matterhorn", 4478, 56, 350, 280),
        ("Breithorn", 4164, 72, 150, 160),
        ("Pollux", 4092, 83, 200, 170),
        ("Castor", 4223, 88, 180, 210),
        ("Liskamm", 4527, 97, 200, 180),
        ("Monte Rosa", 4634, 109, 180, 250),
        ("Strahlhorn", 4190, 122, 200, 180),
        ("Rimpfischhorn", 4199, 130, 220, 190),
        ("Allalinhorn", 4027, 137, 180, 200),
        ("Alphubel", 4206, 148, 160, 200),
        ("Täschhorn", 4491, 155, 250, 180),
        ("Dom", 4545, 168, 200, 280),
    ],
    columns=[SUMMIT, ELEVATION, ANGLE, LEFT_SLOPE, RIGHT_SLOPE],
)

# Ridgeline — summed steep tent functions (no Gaussian bumps): two linear flanks meeting
# at a sharp apex, over a rocky base with small random sub-peaks.
base_elev = 2950
np.random.seed(42)
angles = np.linspace(summits[ANGLE].min() - 11, summits[ANGLE].max() + 14, 1500)
ridge_elev = base_elev + np.maximum(0, 70 * np.sin(angles * 0.12) + 22 * np.sin(angles * 0.47 + 1.1))
for _ in range(65):
    pos = np.random.uniform(angles.min(), angles.max())
    height = np.random.uniform(60, 320)
    lslope = np.random.uniform(60, 220)
    rslope = np.random.uniform(60, 220)
    tent = base_elev + height - np.where(angles <= pos, lslope * (pos - angles), rslope * (angles - pos))
    ridge_elev = np.maximum(ridge_elev, np.maximum(base_elev, tent))
for _, row in summits.iterrows():
    tent = row[ELEVATION] - np.where(
        angles <= row[ANGLE], row[LEFT_SLOPE] * (row[ANGLE] - angles), row[RIGHT_SLOPE] * (angles - row[ANGLE])
    )
    ridge_elev = np.maximum(ridge_elev, np.maximum(base_elev, tent))

# df: the ridge samples, plus one row per summit apex that carries the summit's name
ridge_rows = pd.DataFrame({ANGLE: angles, ELEVATION: ridge_elev, SUMMIT: None, IS_PEAK: False})
apex_rows = summits[[ANGLE, ELEVATION, SUMMIT]].copy()
apex_rows[IS_PEAK] = True
df = pd.concat([ridge_rows, apex_rows])
df = df.sort_values(ANGLE, kind="stable", ignore_index=True)

# Plot
peaks = df[df[IS_PEAK]].reset_index(drop=True)
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
ANGLE_F, ELEVATION_F, SUMMIT_F = ANGLE.translate(ESCAPE), ELEVATION.translate(ESCAPE), SUMMIT.translate(ESCAPE)

# Label placement: a label sits on its leader and runs to the right or to the left of it. Tiers count
# down from the top (depth 0), the focal summit on depth 0. A seeded local search picks a depth and
# a side for every other summit so that no text overlaps text and no leader crosses a lower label.
tier_step = 200
tier_base = df[ELEVATION].max() + 150
n_depths = 9
char_width = {False: 1.7, True: 2.2}  # degrees of bearing per character, regular / focal font
is_focal = (peaks[SUMMIT] == FOCAL_SUMMIT).to_numpy()
x_leader = peaks[ANGLE].to_numpy(dtype=float)
width = 1 + peaks[SUMMIT].str.len().to_numpy() * np.where(is_focal, char_width[True], char_width[False])
rng = np.random.default_rng(7)
n_peaks = len(peaks)
view_lo, view_hi = df[ANGLE].min() + 8, df[ANGLE].max() - 4  # labels stay inside the view


def clashes(depth, right):
    start = np.where(right, x_leader - width, x_leader) - 0.3
    end = np.where(right, x_leader, x_leader + width) + 0.3
    out_of_view = np.sum(start < view_lo) + np.sum(end > view_hi)
    overlap = (start[:, None] < end[None, :]) & (start[None, :] < end[:, None])
    same_depth = depth[:, None] == depth[None, :]
    text_clash = np.sum(np.triu(overlap & same_depth, 1))  # text over text is worse than a crossing
    through = (
        (depth[:, None] < depth[None, :]) & (start[None, :] < x_leader[:, None]) & (x_leader[:, None] < end[None, :])
    )
    return out_of_view + 5 * text_clash + 3 * np.sum(through) + 0.01 * depth.sum()


best_depth, best_right, best_cost = np.zeros(n_peaks, dtype=int), np.zeros(n_peaks, dtype=bool), np.inf
n_steps = 2500
for _ in range(60 if n_peaks else 0):
    if best_cost < 0.5:  # converged
        break
    depth = np.where(is_focal, 0, rng.integers(1, n_depths, n_peaks))
    right = rng.random(n_peaks) < 0.5
    cost = clashes(depth, right)
    for step in range(n_steps):
        k = rng.integers(n_peaks)
        trial_depth, trial_right = depth.copy(), right.copy()
        if rng.random() < 0.5 and not is_focal[k]:
            trial_depth[k] = rng.integers(1, n_depths)
        else:
            trial_right[k] = not trial_right[k]
        trial_cost = clashes(trial_depth, trial_right)
        temperature = 0.8 * (1 - step / n_steps) + 0.02
        if trial_cost <= cost or rng.random() < np.exp((cost - trial_cost) / temperature):
            depth, right, cost = trial_depth, trial_right, trial_cost
        if cost < best_cost:
            best_depth, best_right, best_cost = depth, right, cost
peaks["label_depth"] = best_depth
peaks["label_align"] = np.where(best_right, "right", "left")
peaks["label_y"] = tier_base + (peaks["label_depth"].max() - peaks["label_depth"]) * tier_step
peaks["elev_label"] = peaks[ELEVATION].astype(int).astype(str) + " m"
focal = peaks[peaks[SUMMIT] == FOCAL_SUMMIT]
others = peaks[peaks[SUMMIT] != FOCAL_SUMMIT]

# Coordinate system — domains come from the data; the sky layer carries scale and axis,
# the other layers share them through Vega-Lite layer scale resolution.
x_lo, x_hi = df[ANGLE].min() + 2, df[ANGLE].max() - 2
y_lo, y_hi = df[ELEVATION].min() - 50, np.nanmax([df[ELEVATION].max(), peaks["label_y"].max()]) + tier_step * 1.7
X_SCALE = alt.Scale(domain=[x_lo, x_hi], nice=False)
Y_SCALE = alt.Scale(domain=[y_lo, y_hi], nice=False)
y_ticks = [int(v) for v in np.arange(np.ceil(y_lo / 500) * 500, df[ELEVATION].max() + 1, 500)]

tooltip = [
    alt.Tooltip(SUMMIT_F, type="nominal", title=SUMMIT),
    alt.Tooltip(ELEVATION_F, type="quantitative", title=ELEVATION),
]

# Layer 1: dusk sky gradient (vertical linear, zenith → ridge horizon)
sky_df = pd.DataFrame({"x_min": [x_lo], "x_max": [x_hi], "y_min": [y_lo], "y_max": [y_hi]})
sky = (
    alt.Chart(sky_df)
    .mark_rect(
        color={
            "x1": 0,
            "y1": 0,
            "x2": 0,
            "y2": 1,
            "gradient": "linear",
            "stops": [
                {"offset": 0.0, "color": SKY_ZENITH},
                {"offset": 0.55, "color": SKY_MID},
                {"offset": 1.0, "color": SKY_HORIZON},
            ],
        }
    )
    .encode(
        x=alt.X("x_min:Q", scale=X_SCALE, axis=None),
        x2="x_max:Q",
        y=alt.Y("y_min:Q", scale=Y_SCALE, title=ELEVATION, axis=alt.Axis(values=y_ticks)),
        y2="y_max:Q",
    )
)

# Layer 2: mountain silhouette — dark solid filled area below the ridgeline
ridge_x = alt.X(ANGLE_F, type="quantitative", title=ANGLE)
ridge_y = alt.Y(ELEVATION_F, type="quantitative", title=ELEVATION)
silhouette = alt.Chart(df).mark_area(color=SILHOUETTE, opacity=1.0, clip=True).encode(x=ridge_x, y=ridge_y)

# Layer 3: alpenglow rim — warm glowing stroke at the sky-to-silhouette boundary, brand-green ridge line inside
alpenglow = (
    alt.Chart(df).mark_line(color=ALPENGLOW, strokeWidth=4.5, opacity=0.88, clip=True).encode(x=ridge_x, y=ridge_y)
)
ridge_line = alt.Chart(df).mark_line(color=IMPRINT_PALETTE[0], strokeWidth=1.8, clip=True).encode(x=ridge_x, y=ridge_y)

# Layers 4–5: leader lines from each summit apex up to its label
summit_x = alt.X(ANGLE_F, type="quantitative", title=ANGLE)
leaders = (
    alt.Chart(others)
    .mark_rule(strokeWidth=1.0, opacity=0.7, color=INK_SOFT)
    .encode(x=summit_x, y=alt.Y(ELEVATION_F, type="quantitative"), y2="label_y:Q", tooltip=tooltip)
)
focal_leader = (
    alt.Chart(focal)
    .mark_rule(strokeWidth=2.5, opacity=0.9, color=INK)
    .encode(x=summit_x, y=alt.Y(ELEVATION_F, type="quantitative"), y2="label_y:Q", tooltip=tooltip)
)

# Layers 6–9: name above elevation on the leader, on the side the placement chose; the focal summit is larger
label_x = alt.X(ANGLE_F, type="quantitative")
label_y = alt.Y("label_y:Q")
label_layers = []
for side, sign in (("left", 1), ("right", -1)):
    for subset, name_size, elev_size, name_dy in ((others, 10, 10, -14), (focal, 15, 12, -18)):
        subset = subset[subset["label_align"] == side]
        label_layers.append(
            alt.Chart(subset)
            .mark_text(
                fontSize=name_size, fontWeight="bold", color=INK, dy=name_dy, align=side, baseline="bottom", dx=4 * sign
            )
            .encode(x=label_x, y=label_y, text=alt.Text(SUMMIT_F, type="nominal"), tooltip=tooltip)
        )
        label_layers.append(
            alt.Chart(subset)
            .mark_text(fontSize=elev_size, color=INK_SOFT, dy=-2, align=side, baseline="bottom", dx=4 * sign)
            .encode(x=label_x, y=label_y, text="elev_label:N", tooltip=tooltip)
        )

title_str = "Wallis Panorama · area-mountain-panorama · python · altair · anyplot.ai"
title_fs = max(11, round(16 * min(1.0, 67 / len(title_str))))

chart = (
    alt.layer(sky, silhouette, alpenglow, ridge_line, leaders, focal_leader, *label_layers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(
            title_str,
            subtitle=f"{len(peaks)} summits over 4000 m along a {int(x_hi - x_lo)}° horizontal sweep, Valais Alps",
            subtitleColor=INK_SOFT,
            subtitleFontSize=13,
            fontSize=title_fs,
            anchor="start",
            offset=12,
            color=INK,
        ),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.0,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        tickSize=5,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas guard (pad / scale, never crop) — a no-op on a chart that fits
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
