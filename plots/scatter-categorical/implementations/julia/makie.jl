# anyplot.ai
# scatter-categorical: Categorical Scatter Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 82/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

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
const MARKERS = [:circle, :utriangle, :diamond, :rect, :dtriangle, :star5, :hexagon, :cross]

# Columns: set these to your table's column names
const NITROGEN   = "Soil Nitrogen (mg/kg)"      # role: x
const PHOSPHORUS = "Soil Phosphorus (mg/kg)"    # role: y
const LAND_USE   = "Land use"                   # role: category

# Data: replace this block with your own table, for example df = CSV.read("soil.csv", DataFrame)
# Soil nutrient survey across three land-use types: fertilized cropland runs
# nitrogen-rich, grassland sits in between, and undisturbed forest soil is
# nutrient-poor but more variable plot to plot.
Random.seed!(42)
land_uses = ["Cropland", "Grassland", "Forest"]
n_means   = [45.0, 26.0, 12.0]
n_sds     = [6.0, 5.0, 4.5]
p_means   = [31.0, 19.0, 8.0]
p_sds     = [4.5, 4.0, 3.5]
n_samples = 60

nitrogen   = Float64[]
phosphorus = Float64[]
group_name = String[]
for i in eachindex(land_uses)
    n_i = n_means[i] .+ n_sds[i] .* randn(n_samples)
    p_i = p_means[i] .+ p_sds[i] .* randn(n_samples) .+ 0.3 .* (n_i .- n_means[i])
    append!(nitrogen, n_i)
    append!(phosphorus, p_i)
    append!(group_name, fill(land_uses[i], n_samples))
end
df = DataFrame(NITROGEN => nitrogen, PHOSPHORUS => phosphorus, LAND_USE => group_name)

# Plot: reads only df and the constants above
groups = unique(df[!, LAND_USE])

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "scatter-categorical · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = NITROGEN,
    ylabel            = PHOSPHORUS,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

for (i, g) in enumerate(groups)
    rows = dropmissing(df[df[!, LAND_USE] .== g, :], [NITROGEN, PHOSPHORUS])
    base_color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
    fill_color = RGBAf(base_color.r, base_color.g, base_color.b, 0.85)
    scatter!(ax, rows[!, NITROGEN], rows[!, PHOSPHORUS];
             color = fill_color, marker = MARKERS[mod1(i, length(MARKERS))],
             markersize = 13, strokewidth = 1, strokecolor = PAGE_BG,
             label = g)
    # Direct group label in the open space above the cluster's core, with a
    # background-matched glow as a safety net against stray overlapping points.
    label_x = mean(rows[!, NITROGEN])
    label_y = maximum(rows[!, PHOSPHORUS]) + 3.0
    text!(ax, label_x, label_y; text = g, color = INK,
          fontsize = 15, font = :bold, align = (:center, :center),
          glowcolor = PAGE_BG, glowwidth = 4)
end

axislegend(ax, LAND_USE; position = :rb, labelcolor = INK, titlecolor = INK,
           framevisible = false, labelsize = 13, titlesize = 13)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
