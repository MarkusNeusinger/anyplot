"""anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NEUTRAL_PH = 7.0  # pH of pure water at 25 °C, the reference line
PH_SCALE = (0.0, 14.0)  # the full pH scale the spec asks the y axis to span

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH (strong acid / strong base)
acid_conc, acid_vol, base_conc = 0.1, 25.0, 0.1
kw = 1e-14
volume = np.linspace(0.0, 50.0, 201)
net_acid = (acid_conc * acid_vol - base_conc * volume) / (acid_vol + volume)  # excess H+ (negative past equivalence)
h_conc = (net_acid + np.sqrt(net_acid**2 + 4 * kw)) / 2  # charge balance with water autoionisation
df = pd.DataFrame({VOLUME: volume, PH: -np.log10(h_conc)})

# Plot: reads only df and the constants above
pts = df.dropna().sort_values(VOLUME)  # a missing value stays missing: its row draws nothing
dph_dv = np.clip(np.gradient(pts[PH].to_numpy(), pts[VOLUME].to_numpy()), 0, None)
dph_dv = dph_dv / np.nanmax(dph_dv)  # normalised so the right axis reads 0 to 1

peak = int(np.nanargmax(dph_dv))  # equivalence point = maximum of the derivative
eq_vol = float(pts[VOLUME].iloc[peak])
eq_ph = float(pts[PH].iloc[peak])
vol_span = float(pts[VOLUME].max() - pts[VOLUME].min())
ann_label = f"{eq_vol:.0f} mL, pH {eq_ph:.0f}"

title_str = "titration-curve · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=[
        IMPRINT_PALETTE[0],
        IMPRINT_PALETTE[4],
        INK_MUTED,
        IMPRINT_PALETTE[1],
    ],  # series order: primary axis first, then secondary
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=(INK,) * 4,
    value_label_colors=(INK,) * 4,
    stroke_width=8,
    font_family="'Helvetica Neue', 'Helvetica', 'Arial', sans-serif",
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title_str,
    x_title=VOLUME,
    y_title=PH,
    secondary_range=(0.0, 1.4),
    show_dots=False,
    print_labels=True,
    show_x_guides=False,
    show_y_guides=True,
    range=PH_SCALE,
    xrange=(float(df[VOLUME].min()), float(df[VOLUME].max())),
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=30,
    truncate_legend=-1,
    margin=30,
    margin_top=100,
    margin_left=180,
    margin_right=270,
    margin_bottom=160,
    tooltip_fancy_mode=True,
    x_value_formatter=lambda x: f"{x:.0f}",
    y_value_formatter=lambda y: f"{y:.0f}",
)

chart.add(
    "pH (0.1 M HCl + NaOH)",
    list(zip(pts[VOLUME].tolist(), pts[PH].tolist(), strict=True)),
    stroke_style={"width": 8, "linecap": "round", "linejoin": "round"},
)
chart.add(
    "dpH/dV (normalised, right axis)",
    list(zip(pts[VOLUME].tolist(), dph_dv.tolist(), strict=True)),
    secondary=True,
    stroke_style={"width": 5, "linecap": "round", "linejoin": "round"},
)
chart.add(
    f"Equivalence ({eq_vol:.0f} mL, pH {eq_ph:.0f})",
    [(eq_vol, PH_SCALE[0]), {"value": (eq_vol, PH_SCALE[1] / 2 - 2.5), "label": ann_label}, (eq_vol, PH_SCALE[1])],
    show_dots=True,
    dots_size=2,
    stroke_style={"width": 4, "dasharray": "28,18"},
)
chart.add(
    f"pH {NEUTRAL_PH:.0f} reference",
    [(float(df[VOLUME].min()), NEUTRAL_PH), (float(df[VOLUME].max()), NEUTRAL_PH)],
    stroke_style={"width": 3, "dasharray": "6,10"},
)


# Title for the secondary axis: pygal has no setter for it, so a rotated text sits beside the right tick labels
def add_secondary_title(tree):
    text = tree.makeelement(
        "text",
        {
            "transform": f"translate({chart.width - 75},{chart.height * 0.45}) rotate(90)",
            "text-anchor": "middle",
            "fill": INK,
            "font-size": "44",
            "font-family": custom_style.font_family,
        },
    )
    text.text = "dpH/dV (normalised)"
    tree.append(text)
    return tree


chart.add_xml_filter(add_secondary_title)

# Save
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
