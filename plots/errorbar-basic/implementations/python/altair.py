"""anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import importlib
import os
import sys


# Drop script directory from sys.path so the `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
pd = importlib.import_module("pandas")
PILImage = importlib.import_module("PIL.Image")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
GROUP = "Experimental group"  # role: x
RESPONSE = "Response value (units)"  # role: y
LOWER = "Lower bound"  # role: error
UPPER = "Upper bound"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("results.csv")
groups = ["Control", "Treatment A", "Treatment B", "Treatment C", "Treatment D", "Treatment E"]
means = [25.3, 38.7, 42.1, 35.8, 48.2, 31.5]
arm_below = [2.1, 3.5, 2.8, 6.5, 4.8, 2.5]
arm_above = [2.1, 3.5, 2.8, 2.8, 2.2, 2.5]
df = pd.DataFrame(
    {
        GROUP: groups,
        RESPONSE: means,
        LOWER: [m - b for m, b in zip(means, arm_below, strict=True)],
        UPPER: [m + a for m, a in zip(means, arm_above, strict=True)],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
group_f, resp_f, lower_f, upper_f = (c.translate(ESCAPE) for c in (GROUP, RESPONSE, LOWER, UPPER))

span = df[UPPER].max() - df[LOWER].min()
y_scale = alt.Scale(domain=[df[LOWER].min() - 0.08 * span, df[UPPER].max() + 0.08 * span], nice=False)
x_enc = alt.X(group_f, type="nominal", title=GROUP, sort=None)

base = alt.Chart(df).encode(x=x_enc)

error_bars = base.mark_rule(strokeWidth=3, color=BRAND).encode(
    y=alt.Y(lower_f, type="quantitative", title=RESPONSE, scale=y_scale), y2=alt.Y2(upper_f)
)
caps_top = base.mark_tick(thickness=3, size=36, color=BRAND).encode(
    y=alt.Y(upper_f, type="quantitative", title=RESPONSE, scale=y_scale)
)
caps_bottom = base.mark_tick(thickness=3, size=36, color=BRAND).encode(
    y=alt.Y(lower_f, type="quantitative", title=RESPONSE, scale=y_scale)
)
points = base.mark_circle(size=380, color=BRAND, opacity=1).encode(
    y=alt.Y(resp_f, type="quantitative", title=RESPONSE, scale=y_scale),
    tooltip=[
        alt.Tooltip(group_f, type="nominal", title=GROUP),
        alt.Tooltip(resp_f, type="quantitative", title=RESPONSE, format=".2f"),
        alt.Tooltip(lower_f, type="quantitative", title=LOWER, format=".2f"),
        alt.Tooltip(upper_f, type="quantitative", title=UPPER, format=".2f"),
    ],
)

chart = (
    alt.layer(error_bars, caps_bottom, caps_top, points)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("errorbar-basic · python · altair · anyplot.ai", fontSize=20, anchor="start", offset=16),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=14,
        titleFontSize=16,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        domainOpacity=0,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.13,
        labelAngle=0,
    )
    .configure_title(color=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas safety net: scale down, never crop; pad with the page color
TW, TH = 3200, 1800
_img = PILImage.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), PILImage.LANCZOS)
    _canvas = PILImage.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
