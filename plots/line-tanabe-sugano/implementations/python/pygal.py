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

# One curve per root of every block, so an avoided crossing keeps both of its curves.
# The roots of a block come out sorted, and each higher root carries one more prime.
# Unicode stands in for sub/superscripts: pygal renders plain SVG text with no
# markup, so the g stays on the baseline.
block_symbols = {"doublet_e": "²Eg", "doublet_t1": "²T₁g", "doublet_t2": "²T₂g"}
primes = ["", "′", "″", "‴", "⁗"]
y_max = 90.0

# Term symbol, curve, spin-allowed flag (same multiplicity as ⁴A₂g) and the palette
# position of its colour; branches of one symmetry block share their colour
term_curves = [
    ("⁴A₂g", np.zeros_like(dq), True, 0),
    ("⁴T₂g", -2 * dq - 15 - ground_energy, True, 1),
    ("⁴T₁g(F)", term_energies["quartet_t1"][:, 0], True, 2),
    ("⁴T₁g(P)", term_energies["quartet_t1"][:, 1], True, 3),
    ("²A₁g", -2 * dq - 11 + 3 * racah_c - ground_energy, False, 7),
]
for position, (block_name, symbol) in zip((4, 5, 6), block_symbols.items(), strict=True):
    for root, energy in enumerate(term_energies[block_name].T):
        term_curves.append((symbol + primes[root], energy, False, position))

# Only the part of a curve inside the plotted E/B range is drawn; a label sits on the
# last drawn sample of its curve, which is the right edge for every curve that stays in range
term_points = {}
label_anchor = {}
for term, energy, *_ in term_curves:
    inside = np.flatnonzero(energy <= y_max)
    term_points[term] = [(float(delta_over_b[i]), float(energy[i])) for i in inside]
    label_anchor[term] = len(inside) - 1

# A curve that leaves the plot through the top is labelled on the way out; the heights are
# staggered so that neighbouring exits do not print their labels on top of each other
leaving = sorted((t for t, e, *_ in term_curves if e[-1] > y_max), key=lambda t: term_points[t][-1][0])
for rank, term in enumerate(leaving):
    target = y_max - 4 - 11 * (rank % 4)
    label_anchor[term] = next(k for k, (_, e) in enumerate(term_points[term]) if e >= target)

# Plot — square canvas, since the diagram reads best on a near-square plot area
# pygal pins stroke-width on every reactive path, hard-codes black label text and drops
# every curve label below its anchor point, so the thin spin-forbidden lines, the
# theme-adaptive label color and the labels that would land on a neighbour or inside
# the x-tick row need one more sheet, with a lift for each of those labels
spin_forbidden_lines = ",".join(
    f".serie-{i} .line" for i, (_, _, spin_allowed, _) in enumerate(term_curves) if not spin_allowed
)
label_lifts = {"⁴A₂g": 100, "²T₁g": 85, "²T₂g′": 45, "²Eg′": 65, "²T₁g″": 20}  # term -> px the label moves up
ground_label_lift = "".join(
    f".text-overlay .serie-{i} text.label{{transform:translate(0px,-{label_lifts[term]}px)}}"
    for i, (term, *_) in enumerate(term_curves)
    if term in label_lifts
)
extra_css = (
    f"inline:{spin_forbidden_lines}{{stroke-width:7 !important}}"
    f".text-overlay text{{fill:{INK} !important}}{ground_label_lift}"
)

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
    range=(0, y_max),
    x_labels=[0, 5, 10, 15, 20, 25, 30, 35, 40],
    y_labels=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90],
    show_x_guides=True,
    show_y_guides=True,
    show_legend=False,
    dots_size=0,
    print_labels=True,
    print_values=False,
    margin_top=130,
    margin_bottom=70,
    margin_left=180,
    margin_right=300,
)

# Style — spin-allowed terms thick and solid, the weak spin-forbidden ones thin and
# dashed; each term symbol is printed next to the sample its own curve passes through
for term, _, spin_allowed, _ in term_curves:
    points = term_points[term]
    points[label_anchor[term]] = {"value": points[label_anchor[term]], "label": term}
    chart.add(term, points, stroke_style=None if spin_allowed else {"dasharray": "26, 20"})

# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
