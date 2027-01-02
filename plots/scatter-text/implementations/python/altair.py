""" anyplot.ai
scatter-text: Scatter Plot with Text Labels Instead of Points
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import altair as alt
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Imprint continuous ramp for marks (text is drawn on the page, so the marks stops apply)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
AGE = "Years on the menu"  # role: x
POPULARITY = "Relative popularity score"  # role: y
LANGUAGE = "Dish"  # role: label
YEAR_CREATED = "Year added"  # role: extra

# Data: dishes of an invented family restaurant; replace this block with your own table, for example df = pd.read_csv("dishes.csv")
df = pd.DataFrame(
    {
        LANGUAGE: [
            "Lasagna",
            "Fish Cakes",
            "Stew",
            "Pie",
            "Tart",
            "Flan",
            "Soup",
            "Curry",
            "Omelet",
            "Mushrooms",
            "Salad",
            "Chili",
            "Pasta",
            "Rice",
            "Ham",
            "Ribs",
            "Dumpling",
            "Fritter",
            "Risotto",
            "Trout",
            "Cod",
            "Waffle",
            "Pancake",
            "Gravy",
            "Hash",
            "Noodles",
            "Tuna",
            "Pickle",
        ],
        AGE: [
            35,
            31,
            31,
            41,
            31,
            17,
            16,
            12,
            15,
            14,
            22,
            33,
            14,
            39,
            31,
            26,
            36,
            14,
            19,
            15,
            33,
            42,
            69,
            67,
            68,
            40,
            21,
            23,
        ],
        POPULARITY: [
            98,
            88,
            82,
            68,
            42,
            62,
            52,
            58,
            48,
            75,
            32,
            45,
            28,
            18,
            55,
            72,
            12,
            15,
            9,
            22,
            25,
            38,
            8,
            4,
            6,
            14,
            35,
            20,
        ],
    }
)
df[YEAR_CREATED] = 2026 - df[AGE]

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_pad = (df[AGE].max() - df[AGE].min()) * 0.06
y_pad = (df[POPULARITY].max() - df[POPULARITY].min()) * 0.06
lo, hi = df[POPULARITY].min(), df[POPULARITY].max()

hover = alt.selection_point(on="pointerover", nearest=False, empty=False)

chart = (
    alt.Chart(df)
    .mark_text(fontSize=12, fontWeight="bold")
    .encode(
        x=alt.X(
            AGE.translate(ESCAPE),
            type="quantitative",
            title=AGE,
            scale=alt.Scale(domain=[df[AGE].min() - x_pad, df[AGE].max() + x_pad], nice=False),
        ),
        y=alt.Y(
            POPULARITY.translate(ESCAPE),
            type="quantitative",
            title=POPULARITY,
            scale=alt.Scale(domain=[lo - y_pad, hi + y_pad], nice=False),
        ),
        text=alt.Text(LANGUAGE.translate(ESCAPE), type="nominal"),
        color=alt.condition(
            hover,
            alt.value(BRAND),
            alt.Color(
                POPULARITY.translate(ESCAPE),
                type="quantitative",
                title="Popularity",
                scale=alt.Scale(
                    domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS],
                    range=[c for _, c in SEQ_MARKS],
                    interpolate="rgb",
                ),
            ),
        ),
        size=alt.condition(hover, alt.value(16), alt.value(12)),
        tooltip=[
            alt.Tooltip(LANGUAGE.translate(ESCAPE), type="nominal", title=LANGUAGE),
            alt.Tooltip(AGE.translate(ESCAPE), type="quantitative", title=AGE),
            alt.Tooltip(POPULARITY.translate(ESCAPE), type="quantitative", title=POPULARITY),
            alt.Tooltip(YEAR_CREATED.translate(ESCAPE), type="quantitative", title=YEAR_CREATED, format="d"),
        ],
    )
    .add_params(hover)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="scatter-text · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        labelFontSize=11,
        titleColor=INK,
        titleFontSize=13,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=12,
        padding=8,
        labelFontSize=11,
    )
)

# Save as PNG and HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
