"""anyplot.ai
line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — position 1 (#009E73) is always the first series
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Data — d³ (Cr³⁺) in an octahedral field, every energy in units of the Racah
# parameter B, at the textbook ratio C/B = 4.5. The field strength enters as
# Dq/B, with the octahedral splitting Δ_o = 10 Dq.
racah_c = 4.5
delta_over_b = np.linspace(0.0, 40.0, 241)
dq = delta_over_b / 10.0
sqrt2 = np.sqrt(2.0)
sqrt3 = np.sqrt(3.0)

# The ⁴A₂g(t₂g³) ground term; every curve is referenced to it, so it is flat at 0
ground_energy = -12 * dq - 15

# Tanabe-Sugano matrices for d³ (Sugano, Tanabe & Kamimura), one symmetry block
# per entry as its diagonal elements plus the upper-triangle couplings
ts_blocks = {
    "quartet_t1": ([-2 * dq - 3, 8 * dq - 12], {(0, 1): 6}),
    "doublet_e": (
        [-12 * dq - 6 + 3 * racah_c, -2 * dq + 8 + 6 * racah_c, -2 * dq - 1 + 3 * racah_c, 18 * dq - 8 + 4 * racah_c],
        {(0, 1): -6 * sqrt2, (0, 2): -3 * sqrt2, (1, 2): 10, (1, 3): sqrt3 * (2 + racah_c), (2, 3): 2 * sqrt3},
    ),
    "doublet_t1": (
        [
            -12 * dq - 6 + 3 * racah_c,
            -2 * dq + 3 * racah_c,
            -2 * dq - 6 + 3 * racah_c,
            8 * dq - 6 + 3 * racah_c,
            8 * dq - 2 + 3 * racah_c,
        ],
        {
            (0, 1): -3,
            (0, 2): 3,
            (0, 4): -2 * sqrt3,
            (1, 2): -3,
            (1, 3): 3,
            (1, 4): 3 * sqrt3,
            (2, 3): -3,
            (2, 4): -sqrt3,
            (3, 4): 2 * sqrt3,
        },
    ),
    "doublet_t2": (
        [
            -12 * dq + 5 * racah_c,
            -2 * dq - 6 + 3 * racah_c,
            -2 * dq + 4 + 3 * racah_c,
            8 * dq + 6 + 5 * racah_c,
            8 * dq - 2 + 3 * racah_c,
        ],
        {
            (0, 1): -3 * sqrt3,
            (0, 2): -5 * sqrt3,
            (0, 3): 4 + 2 * racah_c,
            (0, 4): 2,
            (1, 2): 3,
            (1, 3): -3 * sqrt3,
            (1, 4): -3 * sqrt3,
            (2, 3): -sqrt3,
            (2, 4): sqrt3,
            (3, 4): 10,
        },
    ),
}

# Diagonalizing each block at every field strength keeps terms of the same symmetry
# and multiplicity as avoided crossings instead of letting them cross
term_energies = {}
for block_name, (diagonal, couplings) in ts_blocks.items():
    block = np.zeros((len(dq), len(diagonal), len(diagonal)))
    for i, element in enumerate(diagonal):
        block[:, i, i] = element
    for (i, j), element in couplings.items():
        block[:, i, j] = block[:, j, i] = element
    term_energies[block_name] = np.linalg.eigvalsh(block) - ground_energy[:, None]

# Every root of each symmetry block is one curve, so the avoided crossings keep both
# branches; ²A₂g is the straight line 37.5 + Δ_o/B (it couples to nothing). A curve
# ends where it leaves the top of the frame at E/B = 90.
# Term symbol, curve, spin-allowed flag (same multiplicity as ⁴A₂g) and the palette
# position of its colour: one colour per symmetry and multiplicity.
term_curves = [
    ("⁴A₂g", np.zeros_like(dq), True, 0),
    ("⁴T₂g", -2 * dq - 15 - ground_energy, True, 1),
    ("⁴T₁g(F)", term_energies["quartet_t1"][:, 0], True, 2),
    ("⁴T₁g(P)", term_energies["quartet_t1"][:, 1], True, 2),
]
for block_name, symbol, colour in (("doublet_e", "²Eg", 4), ("doublet_t1", "²T₁g", 5), ("doublet_t2", "²T₂g", 6)):
    for root in range(term_energies[block_name].shape[1]):
        term_curves.append((f"{symbol}({root + 1})", term_energies[block_name][:, root], False, colour))
term_curves.append(("²A₁g", -2 * dq - 11 + 3 * racah_c - ground_energy, False, 7))
term_curves.append(("²A₂g", 37.5 + delta_over_b, False, 3))

# Plot — square canvas, since the diagram reads best on a near-square plot area
# pygal pins stroke-width on every reactive path, so the thin spin-forbidden lines
# need one more sheet
spin_forbidden_lines = ",".join(
    f".serie-{i} .line" for i, (_, _, spin_allowed, _) in enumerate(term_curves) if not spin_allowed
)
extra_css = f"inline:{spin_forbidden_lines}{{stroke-width:7 !important}}.dots .dot{{fill-opacity:0;stroke-opacity:0}}"

title = "Cr³⁺ d³, C/B = 4.5 · line-tanabe-sugano · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    guide_stroke_dasharray="none",
    major_guide_stroke_dasharray="none",
    colors=tuple(IMPRINT_PALETTE[c] for *_, c in term_curves),
    font_family="DejaVu Sans, sans-serif",
    title_font_size=50,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=44,
    value_label_font_size=46,
    stroke_opacity="1",
    stroke_width=11,
)

chart = pygal.XY(
    # pygal pins the title at title_font_size + spacing from the canvas top, so spacing
    # — not margin_top — is what buys air above it; the margins then centre the plot area
    spacing=45,
    width=2400,
    height=2400,
    style=custom_style,
    css=["file://style.css", "file://graph.css", extra_css],
    title=title,
    x_title="Δₒ / B  (reduced ligand-field strength)",
    y_title="E / B  (reduced term energy)",
    xrange=(0, 40),
    range=(0, 90),
    x_labels=[0, 5, 10, 15, 20, 25, 30, 35, 40],
    y_labels=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90],
    show_x_guides=True,
    show_y_guides=True,
    show_legend=False,
    dots_size=9,
    x_value_formatter=lambda v: f"Δₒ/B = {v:.1f}",
    value_formatter=lambda v: f"E/B = {v:.1f}",
    print_values=False,
    margin_top=230,
    margin_bottom=70,
    margin_left=180,
    margin_right=300,
)

# Style — spin-allowed terms thick and solid, the weak spin-forbidden ones thin and dashed
e_max = 90.0
end_labels = []  # (term, colour, x, y) where the curve ends at the right edge
top_labels = []  # (term, colour, x) where the curve leaves the top edge
for term, energy, spin_allowed, position in term_curves:
    inside = energy <= e_max
    x_drawn, y_drawn = delta_over_b[inside], energy[inside]
    if inside.all():
        end_labels.append((term, IMPRINT_PALETTE[position], x_drawn[-1], y_drawn[-1]))
    else:
        # the curve ends on the frame, where it crosses E/B = 90
        k = int(np.flatnonzero(inside)[-1])
        x_exit = np.interp(e_max, energy[k : k + 2], delta_over_b[k : k + 2])
        x_drawn, y_drawn = np.append(x_drawn, x_exit), np.append(y_drawn, e_max)
        top_labels.append((term, IMPRINT_PALETTE[position], x_exit))
    chart.add(
        term,
        list(zip(x_drawn.tolist(), y_drawn.tolist(), strict=True)),
        stroke_style=None if spin_allowed else {"dasharray": "26, 20"},
    )

LABEL_SIZE = 46
LABEL_GAP = 58  # vertical room one right-edge label needs
TOP_GAP = 250  # horizontal room one top-edge label needs


def spread(positions, gap):
    """Spread sorted positions so neighbours keep `gap`, moving each as little as it can."""
    placed = list(positions)
    for _ in range(200):
        for i in range(1, len(placed)):
            overlap = gap - (placed[i] - placed[i - 1])
            if overlap > 0:
                placed[i - 1] -= overlap / 2
                placed[i] += overlap / 2
    return placed


def add_labels(root):
    """Tie every term label to the end of its own curve with a thin leader line."""
    view = chart.view
    layer = chart.nodes["text_overlay"]
    text_style = f"font-size:{LABEL_SIZE}px;font-family:DejaVu Sans, sans-serif;fill:{INK};pointer-events:none"
    right, top = view.width, view.y(e_max)

    # labels right of the frame, centred on the end of their curve
    end_labels.sort(key=lambda label: -label[3])
    targets = spread([view.y(y) for *_, y in end_labels], LABEL_GAP)
    for (term, colour, x, y), target in zip(end_labels, targets, strict=True):
        label_x = right + 14
        chart.svg.node(
            layer,
            "line",
            x1=view.x(x),
            y1=view.y(y),
            x2=label_x - 4,
            y2=target,
            style=f"stroke:{colour};stroke-width:3;pointer-events:none",
        )
        chart.svg.node(layer, "text", x=label_x, y=target + LABEL_SIZE * 0.35, style=text_style).text = term

    # labels above the frame, standing six pixels over the point where the curve leaves it
    top_labels.sort(key=lambda label: label[2])
    spots = spread([view.x(x) for *_, x in top_labels], TOP_GAP)
    for (term, colour, x), spot in zip(top_labels, spots, strict=True):
        chart.svg.node(
            layer,
            "line",
            x1=view.x(x),
            y1=top,
            x2=spot,
            y2=top - 6 - LABEL_SIZE * 0.85,
            style=f"stroke:{colour};stroke-width:3;pointer-events:none",
        )
        chart.svg.node(
            layer, "text", x=spot, y=top - 6 - LABEL_SIZE * 0.85 - 6, style=text_style + ";text-anchor:middle"
        ).text = term
    return root


chart.add_xml_filter(add_labels)

# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
