""" anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os
import re
import sys


# Script filename shadows the installed 'pygal' package when run as 'python pygal.py';
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Columns: set these to your table's column names
REACTION_COORD = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
n_points = 300
reaction_coord = np.linspace(0, 10, n_points)
sigma = 1.2
peak_at = 5.0
gauss = np.exp(-0.5 * ((reaction_coord - peak_at) / sigma) ** 2)
t_raw = np.clip((reaction_coord - peak_at) / 3.5, 0.0, 1.0)
smooth_t = t_raw * t_raw * (3 - 2 * t_raw)
energy_curve = (50.0 + (120.0 - 50.0) * gauss) * (1 - smooth_t) + 20.0 * smooth_t
df = pd.DataFrame({REACTION_COORD: reaction_coord, ENERGY: energy_curve})

# Plot
x_min, x_max = df[REACTION_COORD].min(), df[REACTION_COORD].max()
span = x_max - x_min
reactant_energy = df[ENERGY].iloc[0]
product_energy = df[ENERGY].iloc[-1]
peak_row = df[ENERGY].idxmax()
transition_energy = df[ENERGY].iloc[peak_row]
peak_pos = df[REACTION_COORD].iloc[peak_row]
activation_energy = transition_energy - reactant_energy
enthalpy_change = product_energy - reactant_energy
lowest_level = min(reactant_energy, product_energy)
curve_points = list(zip(df[REACTION_COORD].tolist(), df[ENERGY].tolist(), strict=True))

# Schematic positions along the reaction coordinate (energies stay at their data values)
re_x = x_min + 0.10 * span
dh_x = x_min + 0.80 * span
pr_x = x_min + 0.96 * span
ea_x = peak_pos - 0.1 * span

# Series colors: Imprint palette positions assigned by role
EA_COLOR = "#C475FD"  # Ea indicator — Imprint pos 2
DH_COLOR = "#4467A3"  # ΔH indicator — Imprint pos 3
SERIES_COLORS = (
    "#009E73",  # Energy Profile — Imprint pos 1 (brand green)
    INK_MUTED,  # Reference line at reactant level (theme-adaptive muted)
    INK_MUTED,  # Reference line at product level (theme-adaptive muted)
    EA_COLOR,  # Ea indicator
    INK_MUTED,  # Reference line at the transition state level
    DH_COLOR,  # ΔH indicator
    "#BD8233",  # Transition State — Imprint pos 4
    "#AE3030",  # Reactants — Imprint pos 5
    "#2ABCCD",  # Products — Imprint pos 6
)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=SERIES_COLORS,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="line-reaction-coordinate · python · pygal · anyplot.ai",
    x_title=REACTION_COORD,
    y_title=ENERGY,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    show_x_guides=False,
    show_y_guides=True,
    show_x_labels=False,
    dots_size=0,
    stroke=True,
    margin=60,
    margin_left=200,
    margin_right=120,
    margin_bottom=10,
    margin_top=80,
    range=(lowest_level - 0.04 * (transition_energy - lowest_level), transition_energy * 1.08),
    xrange=(x_min - 0.02 * span, x_max + 0.02 * span),
    truncate_legend=-1,
    legend_box_size=40,
    tooltip_border_radius=8,
    css=[
        "file://style.css",
        "file://graph.css",
        # the curve is the strongest line, the two arrow shafts half as thick; axis labels stay silent on hover
        "inline:.serie-0 .line { stroke: #009E73 !important; stroke-width: 12px !important; stroke-opacity: 1 !important; }",
        "inline:.serie-3 .line, .serie-5 .line { stroke-width: 6px !important; stroke-opacity: 1 !important; }",
        "inline:.axis { pointer-events: none; }",
    ],
)

# Main energy curve — Imprint pos 1 (brand green)
chart.add("Energy Profile", curve_points, stroke_style={"width": 12}, show_dots=False, fill=False)

# Horizontal reference lines at key energy levels
chart.add(
    None,
    [(x_min, reactant_energy), (x_max, reactant_energy)],
    stroke_style={"width": 3, "dasharray": "16, 8"},
    show_dots=False,
)
chart.add(
    None,
    [(x_min, product_energy), (x_max, product_energy)],
    stroke_style={"width": 3, "dasharray": "16, 8"},
    show_dots=False,
)

# Ea and ΔH vertical indicators — no endpoint circles; arrowheads injected via SVG
chart.add(
    f"Ea = {activation_energy:.0f} kJ/mol",
    [(ea_x, reactant_energy), (ea_x, transition_energy)],
    stroke_style={"width": 6, "dasharray": "8, 5"},
    show_dots=False,
)

chart.add(
    None,
    [(ea_x, transition_energy), (peak_pos, transition_energy)],
    stroke_style={"width": 3, "dasharray": "16, 8"},
    show_dots=False,
)
chart.add(
    f"ΔH = {enthalpy_change:.0f} kJ/mol",
    [(dh_x, reactant_energy), (dh_x, product_energy)],
    stroke_style={"width": 6, "dasharray": "8, 5"},
    show_dots=False,
)

# Key markers
chart.add(
    "Transition State (‡)",
    [{"value": (peak_pos, transition_energy), "node": {"r": 22}, "formatter": lambda p: f"{p[1]:.0f} kJ/mol"}],
    stroke_style={"width": 0},
    dots_size=22,
)
chart.add(
    f"Reactants ({reactant_energy:.0f} kJ/mol)",
    [{"value": (re_x, reactant_energy), "node": {"r": 16}, "formatter": lambda p: ""}],
    stroke_style={"width": 0},
    dots_size=16,
)
chart.add(
    f"Products ({product_energy:.0f} kJ/mol)",
    [{"value": (pr_x, product_energy), "node": {"r": 16}, "formatter": lambda p: ""}],
    stroke_style={"width": 0},
    dots_size=16,
)

# Custom y-axis labels at chemically meaningful energy values
chart.y_labels = [
    {"label": f"{product_energy:.0f}", "value": product_energy},
    {"label": f"{reactant_energy:.0f}", "value": reactant_energy},
    {
        "label": f"{round(reactant_energy + 0.43 * activation_energy, -1):.0f}",
        "value": round(reactant_energy + 0.43 * activation_energy, -1),
    },
    {
        "label": f"{round(reactant_energy + 0.71 * activation_energy, -1):.0f}",
        "value": round(reactant_energy + 0.71 * activation_energy, -1),
    },
    {"label": f"{transition_energy:.0f}", "value": transition_energy},
]

# --- SVG post-processing: inject text labels and arrowheads ---
svg_bytes = chart.render()
svg_str = svg_bytes.decode("utf-8")


def find_plot_transform(svg):
    """Return (tx, ty) translation of the main plot <g> element."""
    m = re.search(r'transform="translate\(([\d.]+),\s*([\d.]+)\)"\s+class="plot"', svg)
    if m:
        return float(m.group(1)), float(m.group(2))
    return 0.0, 0.0


def find_circle_with_r(svg, r_str, skip=0):
    """Return (cx, cy) of the (skip+1)-th circle with r=r_str (local plot coords).
    Handles any attribute order inside the <circle> element."""
    count = 0
    for m in re.finditer(r"<circle\b[^>]*/>", svg):
        elem = m.group(0)
        if not re.search(rf'\br="{re.escape(r_str)}"', elem):
            continue
        cx_m = re.search(r'\bcx="([\d.eE+-]+)"', elem)
        cy_m = re.search(r'\bcy="([\d.eE+-]+)"', elem)
        if cx_m and cy_m:
            if count == skip:
                return float(cx_m.group(1)), float(cy_m.group(1))
            count += 1
    return None, None


# Circles are in the plot's local coordinate system (inside a translate group).
# Find the plot transform so we can convert to absolute SVG coordinates.
plot_tx, plot_ty = find_plot_transform(svg_str)

# TS marker has r=22 (unique); Reactants/Products both use r=16
# Reactants (serie-6) comes before Products (serie-7) in the SVG, so skip=0 → Reactants.
ts_lx, ts_ly = find_circle_with_r(svg_str, "22")
re_lx, re_ly = find_circle_with_r(svg_str, "16", skip=0)

# Convert local plot coords → absolute SVG coords
ts_sx = ts_lx + plot_tx if ts_lx is not None else None
ts_sy = ts_ly + plot_ty if ts_ly is not None else None
re_sx = re_lx + plot_tx if re_lx is not None else None
re_sy = re_ly + plot_ty if re_ly is not None else None

extra_svg = ""

if ts_sx is not None and re_sx is not None:
    # Derive linear data → SVG coordinate transform from two known points
    scale_x = (ts_sx - re_sx) / (peak_pos - re_x)
    offset_x = ts_sx - scale_x * peak_pos
    scale_y = (ts_sy - re_sy) / (transition_energy - reactant_energy)
    offset_y = ts_sy - scale_y * transition_energy

    def xy(dx, dy):
        return scale_x * dx + offset_x, scale_y * dy + offset_y

    # Direct on-plot text labels
    ts_ax, ts_ay = xy(peak_pos, transition_energy)
    re_ax, re_ay = xy(re_x, reactant_energy)
    pr_ax, pr_ay = xy(pr_x, product_energy)
    fs = 46

    extra_svg += (
        f'<g class="text-annotations" font-family="sans-serif" font-size="{fs}"'
        f' font-weight="bold" fill="{INK}">'
        f'<text x="{ts_ax:.1f}" y="{ts_ay - 35:.1f}" text-anchor="middle">'
        f"Transition State (‡)</text>"
        f'<text x="{re_ax:.1f}" y="{re_ay - 42:.1f}" text-anchor="middle">'
        f"Reactants</text>"
        f'<text x="{pr_ax + 10:.1f}" y="{pr_ay - 40:.1f}" text-anchor="end">'
        f"Products</text>"
        f"</g>"
    )

    # Arrowhead triangles for Ea and ΔH double-headed arrows
    aw, ah = 18, 32  # half-width and height of each triangle

    def tri_up(x, y, color):
        """Triangle tip pointing up (screen-up = decreasing SVG y)."""
        return f'<polygon points="{x:.1f},{y:.1f} {x - aw:.1f},{y + ah:.1f} {x + aw:.1f},{y + ah:.1f}" fill="{color}"/>'

    def tri_down(x, y, color):
        """Triangle tip pointing down (screen-down = increasing SVG y)."""
        return f'<polygon points="{x:.1f},{y:.1f} {x - aw:.1f},{y - ah:.1f} {x + aw:.1f},{y - ah:.1f}" fill="{color}"/>'

    def double_arrow(x, level_a, level_b, color):
        """Arrowheads at both levels, each pointing away from the other (outward)."""
        (_, ya), (_, yb) = xy(x, level_a), xy(x, level_b)
        ax, bx = xy(x, level_a)[0], xy(x, level_b)[0]
        a_head = tri_up if ya < yb else tri_down
        b_head = tri_down if ya < yb else tri_up
        return a_head(ax, ya, color) + b_head(bx, yb, color)

    extra_svg += (
        f'<g class="arrowheads">'
        f"{double_arrow(ea_x, transition_energy, reactant_energy, EA_COLOR)}"
        f"{double_arrow(dh_x, reactant_energy, product_energy, DH_COLOR)}"
        f"</g>"
    )

modified_svg_str = svg_str.replace("</svg>", extra_svg + "\n</svg>", 1)
modified_svg_bytes = modified_svg_str.encode("utf-8")

# Save
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(modified_svg_bytes)

cairosvg.svg2png(bytestring=modified_svg_bytes, write_to=f"plot-{THEME}.png")
