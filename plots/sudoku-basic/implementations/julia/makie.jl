# anyplot.ai
# sudoku-basic: Basic Sudoku Grid
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Columns: set these to your table's column names
const GRID = "Grid"  # role: grid

# Data: replace this block with your own table, for example df = CSV.read("puzzle.csv", DataFrame)
# A classic partially-filled puzzle, one row of nine digits per table row; 0 marks an empty cell.
puzzle = [
    5 3 0 0 7 0 0 0 0;
    6 0 0 1 9 5 0 0 0;
    0 9 8 0 0 0 0 6 0;
    8 0 0 0 6 0 0 0 3;
    4 0 0 8 0 3 0 0 1;
    7 0 0 0 2 0 0 0 6;
    0 6 0 0 0 0 2 8 0;
    0 0 0 4 1 9 0 0 5;
    0 0 0 0 8 0 0 7 9
]
df = DataFrame(GRID => [puzzle[r, :] for r in 1:size(puzzle, 1)])

# Plot: reads only df and the constants above
grid = permutedims(reduce(hcat, [coalesce.(row, 0) for row in df[!, GRID]]))
n = max(size(grid)...)
box = isqrt(n)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "sudoku-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
    xgridvisible       = false,
    ygridvisible       = false,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

# Thin cell dividers (every line that is not a box boundary)
thin_at = [k for k in 1:(n - 1) if k % box != 0]
thin_segs = vcat(
    [Point2f(x, j) for x in thin_at for j in (0, n)],
    [Point2f(j, y) for y in thin_at for j in (0, n)],
)
linesegments!(ax, thin_segs; color = INK_SOFT, linewidth = 1.0)

# Thick box boundaries including the outer border
thick_at = 0:box:n
thick_segs = vcat(
    [Point2f(x, j) for x in thick_at for j in (0, n)],
    [Point2f(j, y) for y in thick_at for j in (0, n)],
)
linesegments!(ax, thick_segs; color = INK, linewidth = 3.5)

# Given numbers, centered in their cells; row 1 at the top
givens = [(r, c) for r in axes(grid, 1) for c in axes(grid, 2) if grid[r, c] != 0]
text!(ax, [Point2f(c - 0.5, n + 0.5 - r) for (r, c) in givens];
      text     = [string(grid[r, c]) for (r, c) in givens],
      fontsize = 33,
      color    = INK,
      align    = (:center, :center),
)

limits!(ax, -0.15, n + 0.15, -0.15, n + 0.15)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
