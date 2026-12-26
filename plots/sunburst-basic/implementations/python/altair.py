""" anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per top-level branch, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FILL_ON_LIGHT = "#1A1A17"  # label ink on light fills (fills stay the same in both themes)
FILL_ON_DARK = "#FFFFFF"  # label ink on dark fills


def mix_with_white(hex_color, share):
    """Blend a hex color toward white by `share` (0 = unchanged, 1 = white)."""
    rgb = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(c + (255 - c) * share):02x}" for c in rgb)


def label_ink(hex_color):
    """Pick the label ink (dark or white) with the higher WCAG contrast on this fill."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    contrast_dark = (lum + 0.05) / (0.0098 + 0.05)  # luminance of FILL_ON_LIGHT is about 0.0098
    contrast_white = 1.05 / (lum + 0.05)
    return FILL_ON_LIGHT if contrast_dark >= contrast_white else FILL_ON_DARK


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
TEAM = "Team"  # role: level_2
PROJECT = "Project"  # role: level_3
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    [
        ("Engineering", "Backend", "API", 180),
        ("Engineering", "Backend", "Database", 120),
        ("Engineering", "Frontend", "Web App", 150),
        ("Engineering", "Frontend", "Mobile", 100),
        ("Engineering", "DevOps", "Cloud", 90),
        ("Engineering", "DevOps", "CI/CD", 60),
        ("Marketing", "Digital", "SEO", 80),
        ("Marketing", "Digital", "Social", 70),
        ("Marketing", "Content", "Blog", 50),
        ("Marketing", "Content", "Video", 60),
        ("Operations", "Support", "Tier 1", 70),
        ("Operations", "Support", "Tier 2", 50),
        ("Operations", "HR", "Recruiting", 60),
        ("Operations", "HR", "Training", 40),
        ("Sales", "Enterprise", "APAC", 100),
        ("Sales", "Enterprise", "EMEA", 85),
        ("Sales", "SMB", "Direct", 65),
        ("Sales", "SMB", "Partners", 45),
    ],
    columns=[DEPARTMENT, TEAM, PROJECT, BUDGET],
)

# Plot: reads only df and the constants above
# One hue per department (order of appearance); teams and projects are lighter tints of it
departments = list(dict.fromkeys(df[DEPARTMENT]))
hue = {d: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, d in enumerate(departments)}

# Leaves sorted so that every team and department is a contiguous run; the cumulative
# share of the grand total gives each leaf its angle, and parents span their children
leaves = df.assign(
    dept_total=df.groupby(DEPARTMENT)[BUDGET].transform("sum"),
    team_total=df.groupby([DEPARTMENT, TEAM])[BUDGET].transform("sum"),
).sort_values(["dept_total", DEPARTMENT, "team_total", TEAM, BUDGET], ascending=[False, True, False, True, False])
leaves["theta2"] = leaves[BUDGET].cumsum() / leaves[BUDGET].sum() * 2 * np.pi
leaves["theta"] = leaves["theta2"] - leaves[BUDGET] / leaves[BUDGET].sum() * 2 * np.pi

ring_depts = (
    leaves.groupby(DEPARTMENT, sort=False)
    .agg(theta=("theta", "min"), theta2=("theta2", "max"), value=(BUDGET, "sum"))
    .reset_index()
    .rename(columns={DEPARTMENT: "name"})
)
ring_teams = (
    leaves.groupby([DEPARTMENT, TEAM], sort=False)
    .agg(theta=("theta", "min"), theta2=("theta2", "max"), value=(BUDGET, "sum"))
    .reset_index()
    .rename(columns={DEPARTMENT: "parent", TEAM: "name"})
)
ring_leaves = leaves.rename(columns={DEPARTMENT: "parent", TEAM: "team", PROJECT: "name", BUDGET: "value"})

ring_depts["color"] = ring_depts["name"].map(hue)
ring_teams["color"] = [mix_with_white(hue[p], 0.25) for p in ring_teams["parent"]]
ring_leaves["color"] = [mix_with_white(hue[p], 0.5) for p in ring_leaves["parent"]]
for ring in (ring_depts, ring_teams, ring_leaves):
    ring["label_ink"] = ring["color"].map(label_ink)
    ring["mid"] = (ring["theta"] + ring["theta2"]) / 2

# Project names run along the radius, flipped on the left half so they read left to right
ring_leaves["text_angle"] = np.degrees(ring_leaves["mid"]) - 90 + np.where(ring_leaves["mid"] > np.pi, 180, 0)

# Ring radii in pixels of the 600x600 chart; the inner band is widest for the longest department name,
# the outer band is wide enough for a project name set along the radius
radii = [(18, 118), (122, 172), (176, 244)]


def label_radius(row, band, font_size, margin=4):
    """Radius at which a horizontal label's box sits furthest inside its wedge (band middle if none fits)."""
    half_w, half_h = len(row["name"]) * font_size * 0.55 / 2, font_size * 0.6
    best, best_slack = sum(band) / 2, -np.inf
    for r in np.linspace(band[0], band[1], 41):
        cx, cy = r * np.sin(row["mid"]), -r * np.cos(row["mid"])
        slack = np.inf
        for dx in (-half_w, half_w):
            for dy in (-half_h, half_h):
                x, y = cx + dx, cy + dy
                rad, ang = np.hypot(x, y), np.arctan2(x, -y) % (2 * np.pi)
                slack = min(
                    slack,
                    rad - band[0] - margin,
                    band[1] - margin - rad,
                    (ang - row["theta"]) * rad - margin,
                    (row["theta2"] - ang) * rad - margin,
                )
        if slack > best_slack:
            best, best_slack = r, slack
    return best


ring_depts["label_r"] = ring_depts.apply(label_radius, axis=1, band=radii[0], font_size=12)

ANGLE = alt.Scale(domain=[0, 2 * np.pi])
order = ring_depts["name"].tolist()
dept_scale = alt.Scale(domain=order, range=[hue[d] for d in order])

arc_l1 = (
    alt.Chart(ring_depts)
    .mark_arc(innerRadius=radii[0][0], outerRadius=radii[0][1], stroke=PAGE_BG, strokeWidth=2)
    .encode(
        theta=alt.Theta("theta:Q", scale=ANGLE),
        theta2="theta2:Q",
        color=alt.Color("name:N", scale=dept_scale, title=None, sort=None),
        tooltip=[alt.Tooltip("name:N", title=DEPARTMENT), alt.Tooltip("value:Q", title=BUDGET)],
    )
)
arc_l2 = (
    alt.Chart(ring_teams)
    .mark_arc(innerRadius=radii[1][0], outerRadius=radii[1][1], stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        theta=alt.Theta("theta:Q", scale=ANGLE),
        theta2="theta2:Q",
        color=alt.Color("color:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("parent:N", title=DEPARTMENT),
            alt.Tooltip("name:N", title=TEAM),
            alt.Tooltip("value:Q", title=BUDGET),
        ],
    )
)
arc_l3 = (
    alt.Chart(ring_leaves)
    .mark_arc(innerRadius=radii[2][0], outerRadius=radii[2][1], stroke=PAGE_BG, strokeWidth=1)
    .encode(
        theta=alt.Theta("theta:Q", scale=ANGLE),
        theta2="theta2:Q",
        color=alt.Color("color:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("parent:N", title=DEPARTMENT),
            alt.Tooltip("team:N", title=TEAM),
            alt.Tooltip("name:N", title=PROJECT),
            alt.Tooltip("value:Q", title=BUDGET),
        ],
    )
)

# Labels on the two inner rings, set at the middle of each wedge's band and angle
text_l1 = (
    alt.Chart(ring_depts)
    .mark_text(fontSize=12, fontWeight="bold")
    .encode(
        theta=alt.Theta("mid:Q", scale=ANGLE),
        radius=alt.Radius("label_r:Q", scale=None),
        text="name:N",
        color=alt.Color("label_ink:N", scale=None, legend=None),
        tooltip=[alt.Tooltip("name:N", title=DEPARTMENT), alt.Tooltip("value:Q", title=BUDGET)],
    )
)
text_l2 = (
    alt.Chart(ring_teams)
    .mark_text(radius=sum(radii[1]) / 2, fontSize=10, fontWeight="bold")
    .encode(
        theta=alt.Theta("mid:Q", scale=ANGLE),
        text="name:N",
        color=alt.Color("label_ink:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("parent:N", title=DEPARTMENT),
            alt.Tooltip("name:N", title=TEAM),
            alt.Tooltip("value:Q", title=BUDGET),
        ],
    )
)
# The labels carry the arc's tooltip, so hovering right on a name still opens the box
text_l3 = (
    alt.Chart(ring_leaves)
    .mark_text(radius=sum(radii[2]) / 2, fontSize=10, fontWeight="bold")
    .encode(
        theta=alt.Theta("mid:Q", scale=ANGLE),
        text="name:N",
        angle=alt.Angle("text_angle:Q", scale=None),
        color=alt.Color("label_ink:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("parent:N", title=DEPARTMENT),
            alt.Tooltip("team:N", title=TEAM),
            alt.Tooltip("name:N", title=PROJECT),
            alt.Tooltip("value:Q", title=BUDGET),
        ],
    )
)

chart = (
    alt.layer(arc_l1, arc_l2, arc_l3, text_l1, text_l2, text_l3)
    .resolve_scale(color="independent")
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="sunburst-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(
        orient="bottom",
        direction="horizontal",
        symbolType="square",
        symbolSize=200,
        labelFontSize=12,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=6,
    )
)

# Save: the PNG is exactly 2400x2400 under type="fit"; the block below only guards a mismatch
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
