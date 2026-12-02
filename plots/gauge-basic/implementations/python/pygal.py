"""anyplot.ai
gauge-basic: Basic Gauge Chart
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import math
import os
import re
import sys
from pathlib import Path


# Remove script directory from path to avoid name collision with the pygal package
_script_dir = str(Path(__file__).parent)
sys.path = [p for p in sys.path if p != _script_dir]

import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic zone colors, low to high: bad → warn → good (Imprint traffic-light anchors)
ZONE_COLORS = ["#AE3030", "#DDCC77", "#009E73"]
ZONE_NAMES = ["Poor", "Fair", "Good"]

# Columns: set these to your table's column names
VALUE = "Current value"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = "Thresholds"  # role: thresholds

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
# Quarterly sales performance against an annual target (Q3 2024)
df = pd.DataFrame({VALUE: [72, 72], MIN_VALUE: [0, 0], MAX_VALUE: [100, 100], THRESHOLDS: [30, 70]})

# Plot: reads only df and the constants above
value = float(df[VALUE].iloc[0])
min_value = float(df[MIN_VALUE].iloc[0])
max_value = float(df[MAX_VALUE].iloc[0])
thresholds = sorted(float(t) for t in df[THRESHOLDS].dropna().unique())


def fmt(x):
    return f"{x:g}"


# Zone boundaries, their widths along the dial, and the zone the value falls in
edges = [min_value, *thresholds, max_value]
zone_widths = [hi - lo for lo, hi in zip(edges[:-1], edges[1:], strict=True)]
n_zones = len(zone_widths)
zone_colors = [
    ZONE_COLORS[i] if i < len(ZONE_COLORS) else IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_zones)
]
zone_names = [ZONE_NAMES[i] if i < len(ZONE_NAMES) else f"Zone {i + 1}" for i in range(n_zones)]
zone_idx = sum(value >= t for t in thresholds)
zone_label = zone_names[zone_idx]
zone_color = zone_colors[zone_idx]

# Descriptive title; scale the font down only when it exceeds the 67-char reference length
_title = "Quarterly Sales Performance · gauge-basic · python · pygal · anyplot.ai"
_title_fs = max(44, round(66 * 67 / max(len(_title), 67)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(zone_colors),
    title_font_size=_title_fs,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.Pie(
    width=3200,
    height=1800,
    title=_title,
    style=custom_style,
    half_pie=True,
    inner_radius=0.60,
    show_legend=True,
    legend_at_bottom=True,
    print_values=False,
    margin=60,
    # Rich tooltip labels for the interactive HTML export (LM-02)
    value_formatter=lambda x: f"Span: {fmt(x)} pts of {fmt(max_value - min_value)}",
)

for name, lo, hi, width in zip(zone_names, edges[:-1], edges[1:], zone_widths, strict=True):
    chart.add(f"{name}  ({fmt(lo)}–{fmt(hi)})", width)

# Render to SVG, then inject needle + prominent value label (fixes SC-01, SC-02)
svg_str = chart.render().decode("utf-8")

# Extract the half-pie center (CX, CY) and outer radius from the SVG path data.
# pygal pie slices start from the center: d="M cx cy L ..."
# The arc command carries the radius: A rx ry ...
_path_match = re.search(r'd="M\s+([\d.]+)\s+([\d.]+)\s+L[\s\d.,\-]+A\s+([\d.]+)\s+\3', svg_str)
if _path_match:
    CX = float(_path_match.group(1))
    CY = float(_path_match.group(2))
    R_OUTER = float(_path_match.group(3))
else:
    # Fallback geometry for 3200×1800, margin=60, legend_at_bottom
    CX, CY, R_OUTER = 1600.0, 1440.0, 1100.0

R_INNER = R_OUTER * 0.60  # matches inner_radius=0.60

# Needle: value 0 → left (180°), value 100 → right (0°)
angle_rad = math.radians(180.0 - ((value - min_value) / (max_value - min_value)) * 180.0)
tip_x = CX + R_OUTER * 0.87 * math.cos(angle_rad)
tip_y = CY - R_OUTER * 0.87 * math.sin(angle_rad)

# Prominent value label centered in the inner donut area
val_y = CY - R_INNER * 0.52
lbl_y = val_y + 0.24 * R_INNER
# Keep the readout on the side of the dial opposite the needle so the needle never crosses it
txt_x = CX + (-1 if value - min_value >= (max_value - min_value) / 2 else 1) * R_INNER * 0.45

overlay = (
    f'<g id="value-overlay">'
    f'<line x1="{CX:.1f}" y1="{CY:.1f}" x2="{tip_x:.1f}" y2="{tip_y:.1f}"'
    f' stroke="{INK}" stroke-width="22" stroke-linecap="round"/>'
    f'<circle cx="{CX:.1f}" cy="{CY:.1f}" r="{R_OUTER * 0.038:.1f}" fill="{INK}"/>'
    f'<text x="{txt_x:.1f}" y="{val_y:.1f}" text-anchor="middle"'
    f' dominant-baseline="middle" font-size="{R_INNER * 0.40:.0f}"'
    f' font-weight="bold" fill="{zone_color}" font-family="sans-serif">{fmt(value)}</text>'
    f'<text x="{txt_x:.1f}" y="{lbl_y:.1f}" text-anchor="middle"'
    f' dominant-baseline="middle" font-size="{R_INNER * 0.15:.0f}"'
    f' fill="{INK_SOFT}" font-family="sans-serif">{zone_label}</text>'
    f"</g>"
)

close_idx = svg_str.rfind("</svg>")
modified_svg = svg_str[:close_idx] + overlay + svg_str[close_idx:]

import cairosvg  # noqa: E402


cairosvg.svg2png(bytestring=modified_svg.encode("utf-8"), write_to=f"plot-{THEME}.png")

# HTML: modified SVG preserves both JS interactivity and the value overlay
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(modified_svg)
