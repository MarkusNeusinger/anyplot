""" anyplot.ai
box-notched: Notched Box Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NOTCH_FACTOR = 1.57  # notch half-width = 1.57 x IQR / sqrt(n), the 95% CI of the median
WHISKER_FACTOR = 1.5  # whiskers reach the most extreme value within 1.5 x IQR

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
engineering = np.clip(np.random.normal(78, 8, 80), 50, 100)  # high scores, tight spread
marketing = np.concatenate([np.random.normal(68, 12, 70), [35, 38, 95, 98]])  # wider spread, outliers
sales = np.clip(np.concatenate([np.random.normal(60, 10, 40), np.random.normal(80, 8, 45)]), 25, 100)  # bimodal-ish
operations = np.clip(np.random.normal(62, 10, 75), 30, 95)  # lower median than Engineering
groups = {"Engineering": engineering, "Marketing": marketing, "Sales": sales, "Operations": operations}
df = pd.DataFrame(
    {
        DEPARTMENT: [name for name, values in groups.items() for _ in values],
        SCORE: np.concatenate(list(groups.values())),
    }
)

# Plot: reads only df and the constants above
# Altair has no notched box primitive, so the notch geometry is computed here
# and drawn as one closed area per box.
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dept = DEPARTMENT.translate(ESCAPE)
categories = df[DEPARTMENT].drop_duplicates().tolist()

stats_list = []
for category in categories:
    values = df.loc[df[DEPARTMENT] == category, SCORE].dropna().to_numpy()
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    iqr = q3 - q1
    n = len(values)
    notch_size = NOTCH_FACTOR * iqr / np.sqrt(n)
    inside = values[(values >= q1 - WHISKER_FACTOR * iqr) & (values <= q3 + WHISKER_FACTOR * iqr)]
    stats_list.append(
        {
            "category": category,
            "q1": q1,
            "median": median,
            "q3": q3,
            "mean": float(np.mean(values)),
            "notch_lower": median - notch_size,
            "notch_upper": median + notch_size,
            "whisker_lower": inside.min(),
            "whisker_upper": inside.max(),
            "n": n,
            "n_label": f"n = {n}",
        }
    )
stats_df = pd.DataFrame(stats_list)

# Outliers: every row beyond its group's whisker ends, at its own value
bounds = stats_df.set_index("category")[["whisker_lower", "whisker_upper"]]
outliers_df = df[
    (df[SCORE] < df[DEPARTMENT].map(bounds["whisker_lower"]))
    | (df[SCORE] > df[DEPARTMENT].map(bounds["whisker_upper"]))
]

# n labels sit in the free band below the lowest mark, one baseline for every box
score_min, score_max = df[SCORE].min(), df[SCORE].max()
stats_df["n_label_y"] = score_min - 0.06 * (score_max - score_min)

# Sort by median (descending) so the ranking reads left-to-right; the rank is the x position
dept_order = stats_df.sort_values("median", ascending=False)["category"].tolist()
stats_df["pos"] = stats_df["category"].map({name: i for i, name in enumerate(dept_order)})
outliers_df = outliers_df.assign(pos=outliers_df[DEPARTMENT].map(stats_df.set_index("category")["pos"]))
stats_df = stats_df.rename(columns={"category": DEPARTMENT})

# One closed polygon per box: full width at Q1, Q3 and where the notch ends, half width at the median
HALF_WIDTH = 0.27
MEDIAN_HALF_WIDTH = HALF_WIDTH / 2
outline = [
    ("q1", 1.0),
    ("notch_lower", 1.0),
    ("median", MEDIAN_HALF_WIDTH / HALF_WIDTH),
    ("notch_upper", 1.0),
    ("q3", 1.0),
]
polygon_df = pd.concat(
    [
        stats_df.assign(
            vertex=i,
            edge_y=stats_df[column],
            left=stats_df["pos"] - HALF_WIDTH * share,
            right=stats_df["pos"] + HALF_WIDTH * share,
        )
        for i, (column, share) in enumerate(outline)
    ]
)
stats_df["median_left"] = stats_df["pos"] - MEDIAN_HALF_WIDTH
stats_df["median_right"] = stats_df["pos"] + MEDIAN_HALF_WIDTH
stats_df["cap_left"] = stats_df["pos"] - 0.12
stats_df["cap_right"] = stats_df["pos"] + 0.12

color_scale = alt.Scale(domain=categories, range=IMPRINT_PALETTE)
color_enc = alt.Color(dept, type="nominal", scale=color_scale, legend=None)
tooltip_fields = [
    alt.Tooltip(dept, type="nominal", title=DEPARTMENT),
    alt.Tooltip("q1", type="quantitative", title="Q1", format=".1f"),
    alt.Tooltip("median", type="quantitative", title="Median", format=".1f"),
    alt.Tooltip("q3", type="quantitative", title="Q3", format=".1f"),
    alt.Tooltip("mean", type="quantitative", title="Mean", format=".1f"),
    alt.Tooltip("notch_lower", type="quantitative", title="Notch low (95% CI)", format=".1f"),
    alt.Tooltip("notch_upper", type="quantitative", title="Notch high (95% CI)", format=".1f"),
    alt.Tooltip("n", type="quantitative", title="Sample size"),
]

# Hover highlight — mouseover a group to bring it to full opacity and dim the rest
# (visible in the interactive HTML export only; the empty selection matches every row,
# so the static PNG is unaffected).
hover = alt.selection_point(fields=[DEPARTMENT], on="mouseover", empty=True)
hover_opacity = alt.condition(hover, alt.value(1.0), alt.value(0.55))

# Boxes sit at integer positions; the axis labels them with the department names
x_enc = alt.X(
    "pos",
    type="quantitative",
    title=DEPARTMENT,
    scale=alt.Scale(domain=[-0.5, len(dept_order) - 0.5], nice=False),
    axis=alt.Axis(
        values=list(range(len(dept_order))),
        labelExpr=f"{dept_order}[datum.value]",
        labelAngle=0,
        grid=False,
        tickSize=0,
    ),
)
y_title = SCORE
y_scale = alt.Scale(domain=[score_min - 0.12 * (score_max - score_min), score_max + 0.05 * (score_max - score_min)])

# Whiskers drawn first so the box layers cleanly on top
whisker_rule = (
    alt.Chart(stats_df)
    .mark_rule(strokeWidth=2.5, color=INK_SOFT)
    .encode(x=x_enc, y=alt.Y("whisker_lower", type="quantitative"), y2="whisker_upper")
)
caps = (
    alt.Chart(
        stats_df.melt(
            id_vars=["pos", "cap_left", "cap_right"], value_vars=["whisker_lower", "whisker_upper"], value_name="cap_y"
        )
    )
    .mark_rule(strokeWidth=3, color=INK_SOFT)
    .encode(x=alt.X("cap_left", type="quantitative"), x2="cap_right", y=alt.Y("cap_y", type="quantitative"))
)

# The notched box: a single closed shape from Q1 to Q3 (horizontal area between left and right edges)
box = (
    alt.Chart(polygon_df)
    .mark_area(orient="horizontal", interpolate="linear")
    .encode(
        x=alt.X("left", type="quantitative", stack=None),
        x2="right",
        y=alt.Y("edge_y", type="quantitative", title=y_title, scale=y_scale),
        detail=alt.Detail(dept, type="nominal"),
        color=color_enc,
        opacity=hover_opacity,
        tooltip=tooltip_fields,
    )
    .add_params(hover)
)

# Median: a line across the narrowest place of the box
median_line = (
    alt.Chart(stats_df)
    .mark_rule(color=INK, strokeWidth=3)
    .encode(x=alt.X("median_left", type="quantitative"), x2="median_right", y=alt.Y("median", type="quantitative"))
)

# Mean: a small hollow diamond, so the median line stays visible through it
mean_marker = (
    alt.Chart(stats_df)
    .mark_point(shape="diamond", size=80, filled=False, color=INK, strokeWidth=2)
    .encode(x=x_enc, y=alt.Y("mean", type="quantitative"), tooltip=tooltip_fields)
)

# Sample-size annotation under every box
n_label = (
    alt.Chart(stats_df)
    .mark_text(fontSize=11, color=INK_SOFT, baseline="middle", align="center")
    .encode(x=x_enc, y=alt.Y("n_label_y", type="quantitative"), text="n_label")
)

outliers_chart = (
    alt.Chart(outliers_df)
    .mark_point(size=110, filled=True, opacity=0.85, stroke=PAGE_BG, strokeWidth=1.2)
    .encode(x=x_enc, y=alt.Y(SCORE.translate(ESCAPE), type="quantitative"), color=color_enc)
)

chart = (
    alt.layer(whisker_rule, caps, box, median_line, mean_marker, n_label, outliers_chart)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "box-notched · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle="Non-overlapping notches ⇒ medians differ significantly (95% CI) · ◆ = mean",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_scale(zero=False)
    .configure_axisY(grid=True, gridColor=INK, gridOpacity=0.15)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad (never crop) to the canonical 3200x1800 landscape target
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
