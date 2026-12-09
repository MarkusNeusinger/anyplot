# anyplot.ai
# voronoi-basic: Voronoi Diagram for Spatial Partitioning
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const X_POS = "Easting (km)"   # role: x
const Y_POS = "Northing (km)"  # role: y

# Data: replace this block with your own table, for example df = CSV.read("seeds.csv", DataFrame)
# Scenario: 26 cell-tower sites scattered across a 12 x 6.5 km city district
Random.seed!(42)
n_seeds = 26
df = DataFrame(
    X_POS => rand(n_seeds) .* 12.0,
    Y_POS => rand(n_seeds) .* 6.5,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [X_POS, Y_POS])
xs = Float64.(rows[!, X_POS])
ys = Float64.(rows[!, Y_POS])
n_cells = length(xs)
pad = 0.04 * max(maximum(xs) - minimum(xs), maximum(ys) - minimum(ys))
x_lo, x_hi = minimum(xs) - 0.3, maximum(xs) + 0.3
y_lo, y_hi = minimum(ys) - 0.3, maximum(ys) + 0.3

# Neighbouring cells: sample the bounding box and note which seeds meet on adjacent samples
gx = range(x_lo, x_hi; length = 300)
gy = range(y_lo, y_hi; length = 180)
owner = [argmin((xs .- x) .^ 2 .+ (ys .- y) .^ 2) for x in gx, y in gy]
neighbours = [Set{Int}() for _ in 1:n_cells]
for i in 1:(size(owner, 1) - 1), j in 1:(size(owner, 2) - 1), (a, b) in ((owner[i, j], owner[i + 1, j]), (owner[i, j], owner[i, j + 1]))
    a != b && (push!(neighbours[a], b); push!(neighbours[b], a))
end

# Greedy colouring: each cell takes the first palette colour none of its neighbours has
cell_color = zeros(Int, n_cells)
for i in sortperm(length.(neighbours); rev = true)
    taken = Set(cell_color[j] for j in neighbours[i])
    cell_color[i] = something(findfirst(c -> !(c in taken), eachindex(IMPRINT_PALETTE)), mod1(i, length(IMPRINT_PALETTE)))
end

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title             = "voronoi-basic · julia · makie · anyplot.ai",
    titlesize         = 28,
    titlecolor        = INK,
    xlabel            = X_POS,
    ylabel            = Y_POS,
    xlabelsize        = 22,
    ylabelsize        = 22,
    xticklabelsize    = 18,
    yticklabelsize    = 18,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
    aspect            = DataAspect(),
)

# Cells are clipped to the bounding box so no unbounded edge regions appear
voronoiplot!(
    ax, xs, ys;
    color          = IMPRINT_PALETTE[cell_color],
    strokecolor    = INK,
    strokewidth    = 2,
    show_generators = false,
    clip           = Rect2f(Point2f(x_lo, y_lo), Vec2f(x_hi - x_lo, y_hi - y_lo)),
)

# Seeds at their exact coordinates, outlined in the page colour so they stand out from every fill
scatter!(ax, xs, ys; color = INK, markersize = 16, strokecolor = PAGE_BG, strokewidth = 2.5)

limits!(ax, x_lo - pad, x_hi + pad, y_lo - pad, y_hi + pad)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
