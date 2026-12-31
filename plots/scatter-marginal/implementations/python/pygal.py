"""anyplot.ai
scatter-marginal: Scatter Plot with Marginal Distributions
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
"""

import io
import os
import re

import numpy as np
import pandas as pd
import pygal
from PIL import Image, ImageDraw, ImageFont
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BINS = 12  # histogram bins per marginal
RATED_KW = 2000.0  # rated output of the turbine
CUT_IN = 3.0  # m/s, below this the rotor stands still
ROTOR_AREA = np.pi * 45.0**2  # m^2, a 90 m rotor
AIR_DENSITY = 1.225  # kg/m^3
BETZ = 0.59  # no turbine takes more than this share of the wind's power

# Columns: set these to your table's column names
WIND_SPEED = "Wind speed (m/s)"  # role: x
POWER = "Power output (kW)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("turbine.csv")
rng = np.random.default_rng(42)
speed = np.clip(rng.weibull(2.3, 220) * 8.5, 2.0, 22.0).round(2)
curve = np.where(speed < CUT_IN, 0.0, RATED_KW / (1 + np.exp(-(speed - 8.5) / 1.5)))
# readings stray by a tenth of the curve, less towards rated output
taper = np.clip((RATED_KW - curve) / (0.25 * RATED_KW), 0, 1)
power = curve * (1 + rng.normal(0, 0.1, speed.size) * taper)
wind_power_kw = 0.5 * AIR_DENSITY * ROTOR_AREA * speed**3 / 1000
power = np.clip(power, 0, np.minimum(RATED_KW, BETZ * wind_power_kw))
df = pd.DataFrame({WIND_SPEED: speed, POWER: np.floor(power)})

# Plot: reads only df and the constants above
x, y = df[WIND_SPEED].to_numpy(), df[POWER].to_numpy()


def nice_range(values, bins):
    """Bin-aligned limits: whole multiples of a round bin width that cover the data."""
    raw = (np.nanmax(values) - np.nanmin(values)) / bins
    unit = 10 ** np.floor(np.log10(raw))
    step = np.ceil(raw / unit) * unit
    return np.floor(np.nanmin(values) / step) * step, np.ceil(np.nanmax(values) / step) * step


x_lo, x_hi = nice_range(x, N_BINS)
y_lo, y_hi = nice_range(y, N_BINS)
x_counts, _ = np.histogram(x, bins=N_BINS, range=(x_lo, x_hi))
y_counts, _ = np.histogram(y, bins=N_BINS, range=(y_lo, y_hi))

# Layout on the 3200 x 1800 canvas
W, H = 3200, 1800
TITLE_H, GAP, PAD = 130, 10, 20
TOP_H, RIGHT_W = 330, 400
scatter_w = W - 2 * PAD - GAP - RIGHT_W
scatter_h = H - TITLE_H - PAD - GAP - TOP_H

title = "Wind Turbine Output · scatter-marginal · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))


def style(colors, opacity):
    return Style(
        background=PAGE_BG,
        plot_background=PAGE_BG,
        foreground=INK,
        foreground_strong=INK,
        foreground_subtle=INK_MUTED,
        guide_stroke_color=INK_MUTED,
        major_guide_stroke_color=INK_MUTED,
        colors=colors,
        title_font_size=56,
        label_font_size=56,
        major_label_font_size=56,
        opacity=opacity,
        opacity_hover=opacity,
        dot_opacity=0.65,
        tooltip_font_size=56,
        stroke_width=2,
    )


scatter = pygal.XY(
    width=scatter_w,
    height=scatter_h,
    style=style(IMPRINT_PALETTE, 0.6),
    x_title=WIND_SPEED,
    y_title=POWER,
    show_legend=False,
    stroke=False,
    dots_size=11,
    show_x_guides=True,
    show_y_guides=True,
    x_label_rotation=0,
    explicit_size=True,
    margin=20,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
)
scatter.add("Observations", list(zip(df[WIND_SPEED], df[POWER], strict=True)))


def plot_box(chart):
    """Plot-area origin and size in pixels, read from the rendered SVG."""
    svg = chart.render().decode("utf-8")
    left, top = map(float, re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg).groups())
    width, height = map(
        float, re.search(r'class="plot"[^>]*>\s*<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"', svg).groups()
    )
    return left, top, width, height


# The marginals take the scatter's plot box so their bins line up with its axes
p_left, p_top, p_w, p_h = plot_box(scatter)
marginal_style = style((INK_MUTED,), 0.55)
marginal_common = {
    "style": marginal_style,
    "show_legend": False,
    "show_x_labels": False,
    "show_y_labels": False,
    "show_x_guides": False,
    "show_y_guides": False,
    "explicit_size": True,
    "spacing": 3,
}

x_margin = pygal.Bar(
    width=scatter_w,
    height=TOP_H,
    margin_left=p_left,
    margin_right=scatter_w - p_left - p_w,
    margin_top=20,
    margin_bottom=0,
    range=(0, x_counts.max() * 1.08),
    **marginal_common,
)
x_margin.add("Wind speed", x_counts.tolist())

y_margin = pygal.HorizontalBar(
    width=RIGHT_W,
    height=scatter_h,
    margin_left=0,
    margin_right=20,
    margin_top=p_top,
    margin_bottom=scatter_h - p_top - p_h,
    range=(0, y_counts.max() * 1.08),
    **marginal_common,
)
y_margin.add("Power", y_counts.tolist())

# Compose the three panels
canvas = Image.new("RGB", (W, H), PAGE_BG)
scatter_x, scatter_y = PAD, TITLE_H + TOP_H + GAP
for chart, origin in (
    (x_margin, (PAD, TITLE_H)),
    (y_margin, (PAD + scatter_w + GAP, scatter_y)),
    (scatter, (scatter_x, scatter_y)),
):
    canvas.paste(Image.open(io.BytesIO(chart.render_to_png())).convert("RGB"), origin)


def font(size, bold=False):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


draw = ImageDraw.Draw(canvas)
title_font = font(title_size, bold=True)
title_w = draw.textlength(title, font=title_font)
draw.text(((W - title_w) / 2, 28), title, fill=INK, font=title_font)

# Summary card in the empty top-right corner
card = [(PAD + scatter_w + GAP + 30, TITLE_H + 30), (W - PAD - 10, TITLE_H + TOP_H - 20)]
draw.rounded_rectangle(card, radius=16, fill=ELEVATED_BG, outline=INK_MUTED, width=2)
draw.text((card[0][0] + 28, card[0][1] + 22), "Summary", fill=INK, font=font(42, bold=True))
lines = [f"n = {len(df)}", f"r = {df[WIND_SPEED].corr(df[POWER]):.2f}", f"mean {df[POWER].mean():.0f} kW"]
for i, line in enumerate(lines):
    draw.text((card[0][0] + 28, card[0][1] + 88 + i * 52), line, fill=INK_SOFT, font=font(36))

canvas.save(f"plot-{THEME}.png", "PNG")


# Interactive HTML: the whole picture in one page that scales to the window.
# Every box is placed in percent of the 3200 x 1800 canvas and every size in
# container units, so the page is the PNG layout at any window size.
def pct(value, whole):
    return f"{100 * value / whole:.4f}%"


def box(left, top, width, height):
    return f"left:{pct(left, W)};top:{pct(top, H)};width:{pct(width, W)};height:{pct(height, H)}"


def cqw(px):
    return f"{100 * px / W:.4f}cqw"


def inline_svg(chart):
    return re.sub(r"^<\?xml[^>]*\?>\s*", "", chart.render(is_unicode=True))


summary_html = "".join(f"<div>{line}</div>" for line in lines)
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>
html, body {{ margin: 0; height: 100%; background: {PAGE_BG}; overflow: hidden; }}
body {{ display: flex; align-items: center; justify-content: center; }}
#stage {{ position: relative; container-type: inline-size; aspect-ratio: {W} / {H};
  width: min(100vw, 100vh * {W} / {H}); background: {PAGE_BG}; font-family: DejaVu Sans, sans-serif; }}
#stage > * {{ position: absolute; }}
#stage svg {{ width: 100%; height: 100%; display: block; }}
h1 {{ margin: 0; left: 0; width: 100%; top: {pct(28, H)}; text-align: center; color: {INK};
  font-size: {cqw(title_size)}; font-weight: bold; line-height: 1.2; }}
#card {{ background: {ELEVATED_BG}; border: {cqw(2)} solid {INK_MUTED}; border-radius: {cqw(16)};
  box-sizing: border-box; padding: {cqw(22)} {cqw(28)}; color: {INK_SOFT}; font-size: {cqw(36)}; line-height: {cqw(52)}; }}
#card b {{ display: block; color: {INK}; font-size: {cqw(42)}; line-height: {cqw(66)}; }}
</style></head><body><div id="stage">
<h1>{title}</h1>
<div style="{box(PAD, TITLE_H, scatter_w, TOP_H)}">{inline_svg(x_margin)}</div>
<div style="{box(PAD + scatter_w + GAP, scatter_y, RIGHT_W, scatter_h)}">{inline_svg(y_margin)}</div>
<div style="{box(scatter_x, scatter_y, scatter_w, scatter_h)}">{inline_svg(scatter)}</div>
<div id="card" style="{box(card[0][0], card[0][1], card[1][0] - card[0][0], card[1][1] - card[0][1])}"><b>Summary</b>{summary_html}</div>
</div></body></html>"""
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(page)
