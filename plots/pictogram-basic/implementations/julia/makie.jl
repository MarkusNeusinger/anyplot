# anyplot.ai
# pictogram-basic: Pictogram Chart (Isotype Visualization)
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-03

using CairoMakie
using Colors
using DataFrames
using Random
using Makie.GeometryBasics: Polygon

# Theme tokens — Imprint palette, theme-adaptive chrome
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FRUIT = "Fruit"                      # role: category
const PRODUCTION = "Production (Mt)"       # role: value

# Constants
const UNIT_SIZE = 20   # each icon stands for 20 million tonnes

# Data: replace this block with your own table, for example df = CSV.read("fruit.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    FRUIT => ["Bananas", "Apples", "Oranges", "Grapes", "Mangoes"],
    PRODUCTION => [116, 88, 79, 77, 57],
)

# Plot: reads only df and the constants above
categories = df[!, FRUIT]
values     = df[!, PRODUCTION]
n_cats     = length(categories)
max_icons  = ceil(Int, maximum(skipmissing(values)) / UNIT_SIZE)

icon_r = 0.5    # icon radius in data units
x_gap  = 1.2    # horizontal spacing between icon centres
y_gap  = 1.2    # vertical spacing between category rows

# First category at the top
y_positions = [(n_cats - i + 1) * y_gap for i in 1:n_cats]
legend_y    = y_positions[end] - 1.5 * y_gap
label_x     = (max_icons + 0.5) * x_gap + icon_r

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Fruit Production · pictogram-basic · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    aspect             = DataAspect(),
    yticks             = (y_positions, categories),
    yticklabelsize     = 20,
    yticklabelcolor    = INK,
    yticksvisible      = false,
    xticklabelsvisible = false,
    xticksvisible      = false,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    bottomspinevisible = false,
    leftspinevisible   = false,
    xgridvisible       = false,
    ygridvisible       = false,
)

# 60-gon circle approximation, so icons stay round under DataAspect
θ_circle = range(0, 2π, length = 61)[1:60]
circle(x, y) = Point2f.(x .+ icon_r .* cos.(θ_circle), y .+ icon_r .* sin.(θ_circle))

# Collect every icon first, then draw each kind in one call
full_icons = Polygon[]
ghosts     = Polygon[]
sectors    = Polygon[]

for i in 1:n_cats
    val      = values[i]
    y_pos    = y_positions[i]
    n_full   = floor(Int, val / UNIT_SIZE)
    fraction = val / UNIT_SIZE - n_full

    for j in 1:n_full
        push!(full_icons, Polygon(circle(j * x_gap, y_pos)))
    end

    # Partial icon: ghost circle plus a pie sector filled clockwise from 12 o'clock
    if fraction > 0.02
        x_pos = (n_full + 1) * x_gap
        push!(ghosts, Polygon(circle(x_pos, y_pos)))
        θ_arc = range(π / 2, π / 2 - 2π * fraction, length = 60)
        push!(sectors, Polygon(Point2f.(vcat(x_pos, x_pos .+ icon_r .* cos.(θ_arc), x_pos),
                                        vcat(y_pos, y_pos .+ icon_r .* sin.(θ_arc), y_pos))))
    end

    # Value label at the end of the row
    text!(ax, label_x, y_pos;
        text     = "$(val) Mt",
        fontsize = 18,
        color    = INK_SOFT,
        align    = (:left, :center),
    )
end

poly!(ax, full_icons; color = IMPRINT_PALETTE[1], strokewidth = 0)
poly!(ax, ghosts; color = (IMPRINT_PALETTE[1], 0.25), strokecolor = IMPRINT_PALETTE[1], strokewidth = 2.0)
poly!(ax, sectors; color = IMPRINT_PALETTE[1], strokewidth = 0)

# Unit legend, drawn with the same icon as the rows
poly!(ax, circle(x_gap, legend_y); color = IMPRINT_PALETTE[1], strokewidth = 0)
text!(ax, x_gap + icon_r + 0.4 * x_gap, legend_y;
    text     = "= $(UNIT_SIZE) million tonnes",
    fontsize = 18,
    color    = INK,
    align    = (:left, :center),
)

# Axis limits from the layout
xlims!(ax, 0.5 * x_gap, label_x + 2.2 * x_gap)
ylims!(ax, legend_y - 0.8 * y_gap, y_positions[1] + 0.8 * y_gap)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
