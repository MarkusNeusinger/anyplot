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

# Term symbol, curve and the palette position of its colour, in the order the curves are
# drawn. One colour per symmetry and multiplicity, so the two ⁴T₁g share one. Unicode
# stands in for sub/superscripts: pygal renders plain SVG text with no markup. The
# number in brackets counts the roots of one symmetry block from the lowest upward.
term_curves = [
    ("⁴A₂g", np.zeros_like(dq), 0),
    ("⁴T₂g", -2 * dq - 15 - ground_energy, 1),
    ("⁴T₁g(F)", term_energies["quartet_t1"][:, 0], 2),
    ("⁴T₁g(P)", term_energies["quartet_t1"][:, 1], 2),
    ("²A₂g", -2 * dq + 22.5 - ground_energy, 3),
    *((f"²Eg({k + 1})", term_energies["doublet_e"][:, k], 4) for k in range(4)),
    *((f"²T₁g({k + 1})", term_energies["doublet_t1"][:, k], 5) for k in range(5)),
    *((f"²T₂g({k + 1})", term_energies["doublet_t2"][:, k], 6) for k in range(5)),
    ("²A₁g", -2 * dq - 11 + 3 * racah_c - ground_energy, 7),
]


# Every curve is drawn up to the top edge of the frame and ends there on the exact
# E/B = 90 crossing; the terms that leave the frame are labelled above it, the rest at
# the right edge
e_max = 90.0
curves = []
for term, energy, color in term_curves:
    outside = np.flatnonzero(energy > e_max)
    last = len(energy) if len(outside) == 0 else int(outside[0])
    x_end, y_end = delta_over_b[last - 1], energy[last - 1]
    if last < len(energy):
        x_end = np.interp(e_max, [energy[last - 1], energy[last]], delta_over_b[last - 1 : last + 1])
        y_end = e_max
    xs = [*delta_over_b[:last].tolist(), float(x_end)]
    ys = [*energy[:last].tolist(), float(y_end)]
    curves.append((term, xs, ys, color, last < len(energy)))


# Plot — square canvas, since the diagram reads best on a near-square plot area
def spread(targets, min_gap, low, high):
    """Positions as close to the targets as a minimum gap allows, in their order."""
    order = np.argsort(targets)
    pos = np.array(targets, dtype=float)[order]
    for _ in range(500):
        gaps = np.diff(pos) - min_gap
        if gaps.min() >= -1e-6:
            break
        for k in np.flatnonzero(gaps < 0):
            pos[k] += gaps[k] / 2
            pos[k + 1] -= gaps[k] / 2
        pos = np.clip(pos, low, high)
    out = np.empty_like(pos)
    out[order] = pos
    return out


# Layout of the term labels, in pixels of the canvas: the plot area spans PX_X per unit of
# Δₒ/B and PX_Y per unit of E/B (measured on the rendered SVG)
PX_X, PX_Y = 40.7, 19.1
PYGAL_SHIFT_X, PYGAL_DROP_Y = 44, 59  # where pygal puts a label text from its anchor point
LABEL_GAP = 10  # air between a leader's end and its label
LABEL_PX = 23  # width of one label character at the label font size
LABEL_H = 58  # height one label takes, with air between two of them
RIGHT_LEAD = 24  # horizontal run of a leader line right of the frame
TOP_LEAD = 70  # vertical run of a leader line above the frame

at_right = [c for c in curves if not c[4]]
at_top = [c for c in curves if c[4]]
right_y = dict(
    zip(
        (c[0] for c in at_right),
        spread([c[2][-1] for c in at_right], LABEL_H / PX_Y, 0.0, e_max + TOP_LEAD / PX_Y),
        strict=True,
    )
)
top_w = [len(c[0]) * LABEL_PX + 24 for c in at_top]
top_pos = spread([c[1][-1] for c in at_top], max(top_w) / PX_X, 0.0, 40.0 + 4)
top_x = dict(zip((c[0] for c in at_top), top_pos, strict=True))

# One extra two-point series per curve is its leader line, from the curve's end to its
# label; the label belongs to the leader's far end
leaders = []
for term, xs, ys, color, leaves_top in curves:
    if leaves_top:
        far = (top_x[term], e_max + TOP_LEAD / PX_Y)
    else:
        far = (40.0 + RIGHT_LEAD / PX_X, right_y[term])
    leaders.append((term, [(xs[-1], ys[-1]), far], color, leaves_top))

# pygal pins stroke-width on every reactive path, hard-codes black label text and drops
# every label below its anchor point, so the thin spin-forbidden curves, the thinner
# leader lines, the theme-adaptive label color and the label positions need one sheet
n_curves = len(curves)
doublet_lines = ",".join(f".serie-{i} .line" for i, c in enumerate(curves) if not c[0].startswith("⁴"))
leader_lines = ",".join(f".serie-{n_curves + i} .line" for i in range(len(leaders)))
label_css = "".join(
    f".text-overlay .serie-{n_curves + i} text.label{{"
    + (
        f"transform:translate(-{PYGAL_SHIFT_X}px,-{PYGAL_DROP_Y + LABEL_GAP}px)"
        if top
        else f"text-anchor:start;transform:translate({LABEL_GAP - PYGAL_SHIFT_X}px,-{PYGAL_DROP_Y - 16}px)"
    )
    + "}"
    for i, (_, _, _, top) in enumerate(leaders)
)
extra_css = (
    f"inline:{doublet_lines}{{stroke-width:7 !important}}"
    f"{leader_lines}{{stroke-width:3 !important}}"
    f".dots circle{{fill-opacity:0 !important;stroke-opacity:0 !important}}"
    f".text-overlay text{{fill:{INK} !important}}{label_css}"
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
    colors=tuple(IMPRINT_PALETTE[c[3]] for c in curves) * 2,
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
    x_labels=[{"value": v, "label": str(v)} for v in range(0, 41, 5)],
    y_labels=[{"value": v, "label": str(v)} for v in range(0, 91, 10)],
    show_x_guides=True,
    show_y_guides=True,
    show_legend=False,
    dots_size=9,
    x_value_formatter=lambda x: f"Δₒ/B = {x:.1f}",
    value_formatter=lambda y: f"E/B = {y:.1f}",
    print_labels=True,
    print_values=False,
    margin_top=260,
    margin_bottom=70,
    margin_left=180,
    margin_right=330,
)

# Style — spin-allowed terms thick and solid, the weak spin-forbidden ones thin and dashed
for term, xs, ys, _, _ in curves:
    chart.add(term, list(zip(xs, ys, strict=True)), stroke_style={"dasharray": "26, 20"} if term[0] == "²" else None)
for term, ends, _, _ in leaders:
    chart.add(term, [ends[0], {"value": ends[1], "label": term}])

# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
