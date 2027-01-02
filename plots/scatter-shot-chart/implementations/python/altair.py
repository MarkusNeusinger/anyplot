"""anyplot.ai
scatter-shot-chart: Basketball Shot Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (semantic exception: Made = green, Missed = matte red)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: NBA half-court geometry in feet, basket at the origin
THREE_TOP = 23.75  # three-point arc radius at the top
THREE_CORNER = 22.0  # three-point distance in the corners
PAINT_HALF = 8.0  # the paint is 16 ft wide
FT_LINE_Y = 13.75  # free-throw line, 15 ft from the backboard
FT_TYPE = "free-throw"  # the shot type that counts apart from field goals
BASELINE_Y = -5.25
HALFCOURT_Y = 41.75
SIDELINE_X = 25.0
VIEW_W, VIEW_H = 626, 560  # pixels; the data spans below keep 1 ft the same length on both axes
Y_DOMAIN = [-6, 42.5]
_x_half = (Y_DOMAIN[1] - Y_DOMAIN[0]) * VIEW_W / VIEW_H / 2
X_DOMAIN = [-_x_half, _x_half]
ZONE_LABEL_X = {"paint": 0.0, "mid": 15.0, "three": 0.0}  # label spots in floor the shots never reach
ZONE_LABEL_Y = {"paint": -3.2, "mid": -3.2, "three": 33.0}

# Columns: set these to your table's column names
SHOT_X = "Court x (ft)"  # role: x
SHOT_Y = "Court y (ft)"  # role: y
MADE = "Shot made"  # role: made
SHOT_TYPE = "Shot type"  # role: shot_type
RESULT = "Shot result"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("shots.csv")
np.random.seed(42)

close_angles = np.random.uniform(0.15, np.pi - 0.15, 100)
close_dist = np.random.uniform(1.5, 8, 100)
mid_angles = np.random.uniform(0.2, np.pi - 0.2, 100)
mid_dist = np.random.uniform(8, 22, 100)
three_angles = np.random.uniform(0.35, np.pi - 0.35, 80)
three_dist = np.random.uniform(24, 27, 80)
ft_angles = np.random.uniform(np.pi / 2 - 0.08, np.pi / 2 + 0.08, 20)
ft_dist = np.full(20, 13.75) + np.random.normal(0, 0.3, 20)

shot_x = np.concatenate(
    [
        close_dist * np.cos(close_angles),
        mid_dist * np.cos(mid_angles),
        three_dist * np.cos(three_angles),
        ft_dist * np.cos(ft_angles),
    ]
)
shot_y = np.concatenate(
    [
        close_dist * np.sin(close_angles),
        mid_dist * np.sin(mid_angles),
        three_dist * np.sin(three_angles),
        ft_dist * np.sin(ft_angles),
    ]
)

shot_type = ["2-pointer"] * 200 + ["3-pointer"] * 80 + [FT_TYPE] * 20
make_probs = np.concatenate([np.full(100, 0.55), np.full(100, 0.40), np.full(80, 0.35), np.full(20, 0.80)])
made = np.random.binomial(1, make_probs).astype(bool)

df = pd.DataFrame(
    {SHOT_X: np.clip(shot_x, -24.5, 24.5), SHOT_Y: np.clip(shot_y, -4, 40), MADE: made, SHOT_TYPE: shot_type}
)

# Plot: reads only df and the constants above
shots_df = df.copy()
shots_df[RESULT] = np.where(df[MADE], "Made", "Missed")

# Court lines as flat rows for the Altair line mark
theta_ft = np.linspace(0, np.pi, 60)
corner_angle = np.arccos(THREE_CORNER / THREE_TOP)
theta_3 = np.linspace(corner_angle, np.pi - corner_angle, 100)
theta_ra = np.linspace(0, np.pi, 40)
theta_b = np.linspace(0, 2 * np.pi + 0.1, 40)
theta_cc = np.linspace(np.pi, 2 * np.pi, 40)
corner_y = np.sqrt(THREE_TOP**2 - THREE_CORNER**2)

segments = [
    ([-SIDELINE_X, -SIDELINE_X], [BASELINE_Y, HALFCOURT_Y], "sideline_l"),
    ([SIDELINE_X, SIDELINE_X], [BASELINE_Y, HALFCOURT_Y], "sideline_r"),
    ([-SIDELINE_X, SIDELINE_X], [BASELINE_Y, BASELINE_Y], "baseline"),
    ([-SIDELINE_X, SIDELINE_X], [HALFCOURT_Y, HALFCOURT_Y], "halfcourt"),
    ([-PAINT_HALF, -PAINT_HALF], [BASELINE_Y, FT_LINE_Y], "paint_l"),
    ([PAINT_HALF, PAINT_HALF], [BASELINE_Y, FT_LINE_Y], "paint_r"),
    ([-PAINT_HALF, PAINT_HALF], [FT_LINE_Y, FT_LINE_Y], "ft_line"),
    (6 * np.cos(theta_ft), FT_LINE_Y + 6 * np.sin(theta_ft), "ft_circle"),
    ([-THREE_CORNER, -THREE_CORNER], [BASELINE_Y, corner_y], "corner3_l"),
    ([THREE_CORNER, THREE_CORNER], [BASELINE_Y, corner_y], "corner3_r"),
    (THREE_TOP * np.cos(theta_3), THREE_TOP * np.sin(theta_3), "three_arc"),
    (4 * np.cos(theta_ra), 4 * np.sin(theta_ra), "restricted"),
    (0.75 * np.cos(theta_b), 0.75 * np.sin(theta_b), "basket"),
    ([-3, 3], [-1.0, -1.0], "backboard"),
    (6 * np.cos(theta_cc), HALFCOURT_Y + 6 * np.sin(theta_cc), "center_circle"),
]

court_rows = []
for xs, ys, seg_name in segments:
    for i, (xi, yi) in enumerate(zip(xs, ys, strict=True)):
        court_rows.append({"cx": float(xi), "cy": float(yi), "seg": seg_name, "ord": i})
court_df = pd.DataFrame(court_rows)

# Zone shooting percentages, from where each shot was taken
is_ft = shots_df[SHOT_TYPE] == FT_TYPE
is_field = ~is_ft  # only 2- and 3-pointers count toward field goals and zones
in_paint = is_field & (shots_df[SHOT_Y] < FT_LINE_Y) & (shots_df[SHOT_X].abs() < PAINT_HALF)
dist = np.hypot(shots_df[SHOT_X], shots_df[SHOT_Y])
beyond_arc = np.where(shots_df[SHOT_X].abs() > THREE_CORNER, dist >= THREE_CORNER, dist >= THREE_TOP)
is_three = is_field & pd.Series(beyond_arc, index=shots_df.index) & ~in_paint
is_mid = is_field & ~in_paint & ~is_three


def rate(mask):
    """Percentage text; empty when the group has no attempts."""
    return f"{100 * shots_df.loc[mask, MADE].mean():.0f}%" if mask.any() else ""


def counted(mask):
    return f"{rate(mask)} ({int(shots_df.loc[mask, MADE].sum())} of {int(mask.sum())})"


def tagged(name, mask):
    return f"{name}: {rate(mask)}" if mask.any() else name


subtitle = " · ".join(
    ["Invented Player Shot Chart"]
    + [f"{name} {counted(mask)}" for name, mask in (("FG", is_field), ("FT", is_ft)) if mask.any()]
).replace("Chart ·", "Chart —", 1)

zone_df = pd.DataFrame(
    [
        {"label": tagged("Paint", in_paint), "zx": ZONE_LABEL_X["paint"], "zy": ZONE_LABEL_Y["paint"]},
        {"label": tagged("Mid-Range", is_mid), "zx": ZONE_LABEL_X["mid"], "zy": ZONE_LABEL_Y["mid"]},
        {"label": tagged("3PT", is_three), "zx": ZONE_LABEL_X["three"], "zy": ZONE_LABEL_Y["three"]},
    ]
)

x_scale = alt.Scale(domain=X_DOMAIN, nice=False)
y_scale = alt.Scale(domain=Y_DOMAIN, nice=False)
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

TITLE = "scatter-shot-chart · python · altair · anyplot.ai"

court = (
    alt.Chart(court_df)
    .mark_line(strokeWidth=1.5, color=INK_SOFT)
    .encode(
        x=alt.X("cx", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("cy", type="quantitative", scale=y_scale, axis=None),
        detail="seg:N",
        order="ord:Q",
    )
)

shots = (
    alt.Chart(shots_df)
    .mark_point(filled=True, size=55, opacity=0.8, strokeWidth=0.5, stroke=PAGE_BG)
    .encode(
        x=alt.X(SHOT_X.translate(ESCAPE), type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(SHOT_Y.translate(ESCAPE), type="quantitative", scale=y_scale, axis=None),
        color=alt.Color(
            RESULT.translate(ESCAPE),
            type="nominal",
            title=RESULT,
            scale=alt.Scale(domain=["Made", "Missed"], range=[IMPRINT_PALETTE[0], IMPRINT_PALETTE[4]]),
            legend=alt.Legend(
                titleFontSize=14, labelFontSize=12, symbolSize=120, orient="none", legendX=465, legendY=110, padding=8
            ),
        ),
        shape=alt.Shape(
            RESULT.translate(ESCAPE),
            type="nominal",
            scale=alt.Scale(domain=["Made", "Missed"], range=["circle", "cross"]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip(SHOT_TYPE.translate(ESCAPE), type="nominal", title=SHOT_TYPE),
            alt.Tooltip(RESULT.translate(ESCAPE), type="nominal", title=RESULT),
            alt.Tooltip(SHOT_X.translate(ESCAPE), type="quantitative", title=SHOT_X, format=".1f"),
            alt.Tooltip(SHOT_Y.translate(ESCAPE), type="quantitative", title=SHOT_Y, format=".1f"),
        ],
    )
)

zones = (
    alt.Chart(zone_df)
    .mark_text(fontSize=13, fontWeight="bold", color=INK_MUTED, opacity=1.0)
    .encode(
        x=alt.X("zx", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("zy", type="quantitative", scale=y_scale, axis=None),
        text="label:N",
    )
)

chart = (
    alt.layer(court, shots, zones)
    .properties(
        width=VIEW_W,
        height=VIEW_H,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            TITLE,
            fontSize=16,
            color=INK,
            subtitle=subtitle,
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
        ),
    )
    .interactive()
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save: square canvas, 2400 x 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
