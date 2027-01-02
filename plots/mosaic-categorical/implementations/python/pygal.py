""" anyplot.ai
mosaic-categorical: Mosaic Plot for Categorical Association Analysis
Library: pygal 3.1.3 | Python 3.14.11
Quality: 81/100 | Updated: 2027-01-02
"""

import os
import re

import cairosvg
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per row category, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEVICE = "Device type"  # role: category_2
APP_CATEGORY = "App category"  # role: category_1
SESSIONS = "Sessions"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("usage.csv")
df = pd.DataFrame(
    {
        APP_CATEGORY: ["Social Media", "Gaming", "Productivity", "Entertainment"] * 3,
        DEVICE: ["Mobile"] * 4 + ["Tablet"] * 4 + ["Desktop"] * 4,
        SESSIONS: [450, 320, 180, 290, 120, 200, 230, 290, 80, 150, 480, 130],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=APP_CATEGORY, columns=DEVICE, values=SESSIONS, aggfunc="sum", sort=False)
row_labels = [str(r) for r in table.index]
col_labels = [str(c) for c in table.columns]
counts = table.fillna(0).to_numpy()  # an empty combination is an empty tile
col_totals = counts.sum(axis=0)
shares = counts / col_totals  # conditional proportions within each column

# Key insight: the row category whose conditional share differs most between two columns
insight = ""
best_ratio = 1.0
for i, row in enumerate(row_labels):
    lo, hi = shares[i].argmin(), shares[i].argmax()
    if shares[i, lo] > 0 and shares[i, hi] / shares[i, lo] > best_ratio:
        best_ratio = shares[i, hi] / shares[i, lo]
        insight = (
            f"Key insight: {col_labels[hi]} skews towards {row} ({shares[i, hi] * 100:.0f}%)"
            f" — {best_ratio:.1f}× the {col_labels[lo]} rate ({shares[i, lo] * 100:.0f}%)"
        )


# Chart shell: pygal draws the page and the title; the mosaic is added to its SVG below
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    legend_font_size=44,
    value_font_size=36,
    font_family="sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="App Usage by Device · mosaic-categorical · python · pygal · anyplot.ai",
    no_data_text="",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    margin=60,
    margin_top=120,
    margin_bottom=40,
)
svg = chart.render().decode()

# Plot area: the corner pygal translates its plot node to, and the size left inside the margins
corner = re.search(r"translate\(([^)]*)\)", svg).group(0)
view_w, view_h = 3200 - 2 * 60, 1800 - int(corner.split(",")[1].strip(" )")) - 40

n_rows, n_cols = len(row_labels), len(col_labels)
col_tot = counts.sum(axis=0)
grand = col_tot.sum()

margin_left, margin_bottom = 500, 330
avail_w = view_w - margin_left - 20
avail_h = view_h - 20 - margin_bottom
gap = 0.012
col_gap, row_gap = avail_w * gap, avail_h * gap
draw_w = avail_w - col_gap * (n_cols - 1)
draw_h = avail_h - row_gap * (n_rows - 1)
x0 = view_w / 52 + margin_left
y0 = view_h / 52 + 20


def esc(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, label, size, fill, weight=400, italic=False, anchor="middle", transform=""):
    style_attr = f"font-size:{size}px;font-weight:{weight};font-family:sans-serif" + (
        ";font-style:italic" if italic else ""
    )
    rotate = f' transform="{transform}"' if transform else ""
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" dominant-baseline="middle" fill="{fill}"'
        f' style="{style_attr}"{rotate}>{esc(label)}</text>'
    )


parts = ['<g class="mosaic-plot">']
x = x0
for j, col in enumerate(col_labels):
    col_w = draw_w * col_tot[j] / grand
    y = y0
    for i, row in enumerate(row_labels):
        freq = counts[i, j]
        share = freq / col_tot[j]
        h = draw_h * share
        color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
        tip = f"{row} · {col}: {freq:,.0f} ({share * 100:.1f}% of {col})"
        parts.append(
            f'<rect x="{x}" y="{y}" width="{col_w}" height="{h}" rx="6" ry="6" fill="{color}"'
            f' stroke="{PAGE_BG}" stroke-width="4"><title>{esc(tip)}</title></rect>'
        )

        # Dark text on the light tiles, white on the dark ones
        r, g, b = (int(color[k : k + 2], 16) for k in (1, 3, 5))
        text_fill = "#1A1A17" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#FFFFFF"
        cx = x + col_w / 2
        if h > 90 and col_w > 120:
            size = max(36, min(58, int(min(col_w, h) * 0.26)))
            if h > 150 and col_w > 180:
                parts.append(text(cx, y + h / 2 - size * 0.3, f"{freq:,.0f}", size, text_fill, 700))
                pct_size = max(int(size * 0.65), 36)
                parts.append(text(cx, y + h / 2 + size * 0.55, f"{share * 100:.0f}%", pct_size, text_fill, 500))
            else:
                parts.append(text(cx, y + h / 2, f"{freq:,.0f}", size, text_fill, 700))
        y += h + row_gap

    # Column label and its share of all sessions
    parts.append(text(x + col_w / 2, y0 + avail_h + 50, col, 52, INK, 700))
    share_text = f"{col_tot[j] / grand * 100:.1f}% of sessions"
    parts.append(text(x + col_w / 2, y0 + avail_h + 105, share_text, 36, INK_MUTED, 400, True))
    x += col_w + col_gap

# Row legend, aligned with the tiles of the first column
y = y0
for i, row in enumerate(row_labels):
    h = draw_h * counts[i, 0] / col_tot[0]
    cy = y + h / 2
    parts.append(
        f'<rect x="{x0 - 400}" y="{cy - 22}" width="44" height="44" rx="6" ry="6"'
        f' fill="{IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]}" stroke="{INK_SOFT}" stroke-width="1.5"/>'
    )
    parts.append(text(x0 - 340, cy, row, 44, INK, 500, anchor="start"))
    y += h + row_gap

# Axis titles
parts.append(text(x0 + avail_w / 2, y0 + avail_h + 175, DEVICE.upper(), 48, INK_SOFT, 700))
ty = y0 + avail_h / 2
parts.append(text(x0 - 470, ty, APP_CATEGORY.upper(), 48, INK_SOFT, 700, transform=f"rotate(-90, {x0 - 470}, {ty})"))
if insight:
    parts.append(text(x0 + avail_w / 2, y0 + avail_h + 250, insight, 38, INK_MUTED, 400, True))
parts.append("</g>")

svg = svg.replace("</svg>", f'<g transform="{corner}">{"".join(parts)}</g></svg>')

cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
