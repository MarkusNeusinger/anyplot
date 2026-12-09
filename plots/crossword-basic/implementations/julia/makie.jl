# anyplot.ai
# crossword-basic: Crossword Puzzle Grid
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Updated: 2026-09-02

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Fixed, theme-invariant colors for the grid itself. The black/white cell
# pattern IS the plot's data (newspaper-crossword convention), so the cells and
# everything drawn on them (grid lines, clue numbers) render identically in
# both themes, unlike the chrome tokens above, which flip.
const CELL_BLOCKED = colorant"#1A1A17"
const CELL_ENTRY   = colorant"#FFFDF6"
const CELL_INK     = colorant"#4A4A44"

# Columns
const ROW     = "Row"
const COLUMN  = "Column"
const BLOCKED = "Blocked"      # role: grid
const CLUE    = "Clue number"  # role: numbers

# Data
# 15x15 grid; blocking cells carry traditional 180-degree rotational symmetry.
# Seeding only the upper half and mirroring each seed guarantees the symmetry
# by construction rather than by manually checking a hand-typed matrix.
n = 15
seed_blocks = [
    (1, 4), (1, 11), (2, 4), (2, 11), (3, 4), (3, 8), (3, 11),
    (4, 1), (4, 2), (4, 7), (5, 5), (5, 10), (6, 3), (6, 6),
    (7, 7), (8, 1), (8, 4),
]

blocked = falses(n, n)
for (r, c) in seed_blocks
    blocked[r, c] = true
    blocked[n + 1 - r, n + 1 - c] = true
end

# Word-start numbering: a cell is numbered when it opens an across and/or a
# down entry, scanning left-to-right then top-to-bottom (standard convention).
numbers = zeros(Int, n, n)
counter = Ref(1)
for r in 1:n, c in 1:n
    blocked[r, c] && continue
    starts_across = (c == 1 || blocked[r, c - 1]) && (c < n && !blocked[r, c + 1])
    starts_down = (r == 1 || blocked[r - 1, c]) && (r < n && !blocked[r + 1, c])
    if starts_across || starts_down
        numbers[r, c] = counter[]
        counter[] += 1
    end
end

df = DataFrame(
    ROW => [r for r in 1:n for c in 1:n],
    COLUMN => [c for r in 1:n for c in 1:n],
    BLOCKED => [blocked[r, c] for r in 1:n for c in 1:n],
    CLUE => [numbers[r, c] for r in 1:n for c in 1:n],
)

# Plot
fig = Figure(
    size = (1200, 1200),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "crossword-basic · julia · makie · anyplot.ai",
    titlesize = 32,
    titlecolor = INK,
    aspect = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

n_rows = maximum(df[!, ROW])
n_cols = maximum(df[!, COLUMN])
pad = 0.4
xlims!(ax, -pad, n_cols + pad)
ylims!(ax, -pad, n_rows + pad)

# One vectorised poly! over every cell: fixed fill per cell, with the stroke
# drawing the uniform grid lines between cells.
cell_rects = [Rect2f(Float32(c - 1), Float32(n_rows - r), 1.0f0, 1.0f0)
              for (r, c) in zip(df[!, ROW], df[!, COLUMN])]
cell_colors = [b ? CELL_BLOCKED : CELL_ENTRY for b in df[!, BLOCKED]]
poly!(ax, cell_rects; color = cell_colors, strokecolor = CELL_INK, strokewidth = 1.5)

# Outer frame: a heavier fixed rule on the grid edge plus a thin inset accent
# ruled entirely in the surrounding margin (never crossing live cells) gives
# the grid the double-ruled "matted" border common to printed puzzle books.
# The accent takes the chrome ink, so the grid edge stays visible on the dark
# page where blocking cells match the page color.
lines!(
    ax,
    [Point2f(0, 0), Point2f(n_cols, 0), Point2f(n_cols, n_rows), Point2f(0, n_rows), Point2f(0, 0)];
    color = CELL_INK,
    linewidth = 4,
)
accent = 0.18
lines!(
    ax,
    [
        Point2f(-accent, -accent), Point2f(n_cols + accent, -accent),
        Point2f(n_cols + accent, n_rows + accent), Point2f(-accent, n_rows + accent),
        Point2f(-accent, -accent),
    ];
    color = INK_SOFT,
    linewidth = 1.5,
)

# Clue-start numbers, top-left corner of each word-start cell, in the fixed
# cell ink so they keep their contrast on the cream cells in both themes.
starts = df[df[!, CLUE] .> 0, :]
text!(
    ax,
    Float32.(starts[!, COLUMN] .- 1 .+ 0.09),
    Float32.(n_rows .- starts[!, ROW] .+ 1 .- 0.08);
    text = string.(starts[!, CLUE]),
    fontsize = 19,
    font = :bold,
    color = CELL_INK,
    align = (:left, :top),
)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
