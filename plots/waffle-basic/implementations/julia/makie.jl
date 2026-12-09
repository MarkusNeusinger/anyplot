# anyplot.ai
# waffle-basic: Basic Waffle Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green, ALWAYS first series
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const CATEGORY = "Category"          # role: category
const SHARE = "Share of budget (%)"  # role: value

# Data: household budget allocation; replace with your own table, for example df = CSV.read("budget.csv", DataFrame)
df = DataFrame(
    CATEGORY => ["Housing", "Food", "Transportation", "Savings", "Entertainment"],
    SHARE => [32, 22, 18, 16, 12],
)

# Plot: reads only df and the constants above
categories = unique(df[!, CATEGORY])
shares = [sum(df[df[!, CATEGORY] .== c, SHARE]) for c in categories]

grid_size = 10
n_cells = grid_size^2
# Whole squares per category: largest-remainder rounding so the grid is exactly filled
exact = shares ./ sum(shares) .* n_cells
counts = floor.(Int, exact)
for k in sortperm(exact .- counts; rev = true)[1:(n_cells - sum(counts))]
    counts[k] += 1
end
cell_categories = reduce(vcat, [fill(i, counts[i]) for i in eachindex(counts)])

square_gap = 0.12
square_side = 1.0 - square_gap
squares = [
    Rect2(Float64((i - 1) % grid_size + square_gap / 2),
          Float64(grid_size - 1 - (i - 1) ÷ grid_size + square_gap / 2),
          square_side, square_side)
    for i in 1:n_cells
]
cell_colors = IMPRINT_PALETTE[cell_categories]

canvas_side     = 1200
title_height    = 92
legend_height   = 70
row_gap         = 16
square_side_px  = canvas_side - title_height - legend_height - 2 * row_gap

fig = Figure(
    size            = (canvas_side, canvas_side),
    fontsize        = 16,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1], "waffle-basic · julia · makie · anyplot.ai";
    fontsize = 38, color = INK, font = :bold, halign = :center,
)

ax = Axis(
    fig[2, 1];
    aspect          = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidespines!(ax)
hidedecorations!(ax)

poly!(ax, squares; color = cell_colors, strokewidth = 3, strokecolor = PAGE_BG)
xlims!(ax, 0, grid_size)
ylims!(ax, 0, grid_size)

legend_labels = ["$(categories[i]) ($(round(Int, 100 * shares[i] / sum(shares)))%)" for i in eachindex(categories)]
legend_elements = [PolyElement(color = IMPRINT_PALETTE[i], strokewidth = 0) for i in eachindex(categories)]
Legend(
    fig[3, 1], legend_elements, legend_labels;
    orientation     = :horizontal,
    framevisible    = false,
    backgroundcolor = :transparent,
    labelcolor      = INK,
    labelsize       = 18,
    patchsize       = (22, 22),
    colgap          = 18,
    halign          = :center,
)

rowsize!(fig.layout, 1, Fixed(title_height))
rowsize!(fig.layout, 2, Fixed(square_side_px))
rowsize!(fig.layout, 3, Fixed(legend_height))
colsize!(fig.layout, 1, Fixed(square_side_px))
rowgap!(fig.layout, row_gap)

# --- Save ------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
