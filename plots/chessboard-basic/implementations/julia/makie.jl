# anyplot.ai
# chessboard-basic: Chess Board Grid Visualization
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-01

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Board squares pair the Imprint brand green (dark square) with the fixed
# Imprint amber anchor (light square) — both stay identical across themes;
# only the surrounding chrome flips.
const DARK_SQUARE  = IMPRINT_PALETTE[1]
const LIGHT_SQUARE = colorant"#DDCC77"

# Columns: set these to your table's column names
const FILE = "File"  # role: columns
const RANK = "Rank"  # role: rows

# Data: replace this block with your own table, for example df = CSV.read("squares.csv", DataFrame)
# Standard chess board: one row per square, files a-h and ranks 1-8.
df = DataFrame(
    FILE => repeat(collect('a':'h'); inner = 8),
    RANK => repeat(1:8; outer = 8),
)

# Plot: reads only df and the constants above
files = unique(df[!, FILE])
ranks = sort(unique(df[!, RANK]))
col = [findfirst(==(f), files) for f in df[!, FILE]]
row = [findfirst(==(r), ranks) for r in df[!, RANK]]
# a1 is dark, so an even file + rank index sum is a dark square; h1 and a8 are light
square_color = [iseven(c + r) ? DARK_SQUARE : LIGHT_SQUARE for (c, r) in zip(col, row)]
squares = [Rect2f(c - 0.5, r - 0.5, 1, 1) for (c, r) in zip(col, row)]
lo, hi = 0.5, length(files) + 0.5
hi_y = length(ranks) + 0.5

title_str = "chessboard-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = 20,
    titlecolor        = INK,
    aspect            = DataAspect(),
    backgroundcolor   = PAGE_BG,
    xticks            = (eachindex(files), string.(files)),
    yticks            = (eachindex(ranks), string.(ranks)),
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticklabelsize    = 16,
    yticklabelsize    = 16,
    xticksvisible     = false,
    yticksvisible     = false,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
)

# Each square is its own poly! Rect2f with a thin ink hairline between squares.
hairline = RGBAf(INK.r, INK.g, INK.b, 0.15)
poly!(ax, squares; color = square_color, strokecolor = hairline, strokewidth = 1)

# Outer board frame
lines!(ax, [lo, hi, hi, lo, lo], [lo, lo, hi_y, hi_y, lo]; color = INK_SOFT, linewidth = 2.5)

limits!(ax, lo, hi, lo, hi_y)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
