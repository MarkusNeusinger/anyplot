# anyplot.ai
# network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: one position per layer type, in the order the types first appear
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const MAX_DRAWN = 9   # a layer wider than this draws its first and last circles around an ellipsis
const KEEP_EACH_SIDE = 4  # circles drawn above and below the ellipsis

# Columns: set these to your table's column names
const LAYER_ORDER = "Layer order"   # role: layer_order
const LAYER_NAME = "Layer"          # role: layer_name
const LAYER_TYPE = "Layer type"     # role: layer_type
const UNITS = "Units"               # role: units
const ACTIVATION = "Activation"     # role: activation

# Data: replace this block with your own table, for example df = CSV.read("network.csv", DataFrame)
# A model that forecasts significant wave height and peak period at an offshore buoy
# from 18 inputs: six sensors (wind speed, wind direction, air pressure, sea surface
# temperature, swell height, swell period) over the last three hours.
df = DataFrame(
    LAYER_ORDER => [1, 2, 3, 4, 5],
    LAYER_NAME => ["Buoy readings", "Hidden 1", "Hidden 2", "Hidden 3", "Wave forecast"],
    LAYER_TYPE => ["input", "hidden", "hidden", "hidden", "output"],
    UNITS => [18, 48, 24, 8, 2],
    ACTIVATION => ["", "ReLU", "ReLU", "tanh", "linear"],
)

# Plot: reads only df and the constants above
layers = sort(dropmissing(df, [LAYER_ORDER, UNITS]), LAYER_ORDER)
n_layers = nrow(layers)
types = unique(layers[!, LAYER_TYPE])
type_color = Dict(t => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, t) in enumerate(types))

# Vertical slots per layer: every unit when it fits, otherwise the kept circles plus one ellipsis slot
column_y = Vector{Vector{Float64}}()
ellipsis_y = Union{Nothing, Float64}[]
for units in round.(Int, layers[!, UNITS])
    truncated = units > MAX_DRAWN
    slots = truncated ? 2 * KEEP_EACH_SIDE + 1 : units
    ys = collect(range((slots - 1) / 2, -(slots - 1) / 2; length = slots))
    if truncated
        push!(ellipsis_y, ys[KEEP_EACH_SIDE + 1])
        deleteat!(ys, KEEP_EACH_SIDE + 1)
    else
        push!(ellipsis_y, nothing)
    end
    push!(column_y, ys)
end
max_half = maximum(length(ys) == 0 ? 0.0 : maximum(abs.(ys)) for ys in column_y)

# Links: every drawn circle to every drawn circle of the next layer only
link_points = Point2f[]
for i in 1:(n_layers - 1), y1 in column_y[i], y2 in column_y[i + 1]
    push!(link_points, Point2f(i, y1), Point2f(i + 1, y2))
end

title = "Wave Forecast Network · network-neural-feedforward · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlegap = 14,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

linesegments!(ax, link_points; color = RGBAf(red(INK_SOFT), green(INK_SOFT), blue(INK_SOFT), 0.28), linewidth = 0.8)

for i in 1:n_layers
    color = type_color[layers[i, LAYER_TYPE]]
    ys = column_y[i]
    scatter!(ax, fill(Float64(i), length(ys)), ys; color = color, markersize = 40,
        strokecolor = PAGE_BG, strokewidth = 2.5)
    if ellipsis_y[i] !== nothing
        scatter!(ax, fill(Float64(i), 3), ellipsis_y[i] .+ [-0.26, 0.0, 0.26];
            color = INK_SOFT, markersize = 7)
    end
    text!(ax, i, max_half + 0.95; text = string(layers[i, LAYER_NAME]), align = (:center, :bottom),
        fontsize = 19, font = :bold, color = INK)
    act = layers[i, ACTIVATION]
    has_act = !(ismissing(act) || isempty(strip(string(act))))
    units = round(Int, layers[i, UNITS])
    detail = "$(units) $(units == 1 ? "unit" : "units")" * (has_act ? "\n$(act)" : "")
    text!(ax, i, -max_half - 0.85; text = detail, align = (:center, :top), fontsize = 17,
        color = INK_SOFT, lineheight = 1.15)
end

xlims!(ax, 0.45, n_layers + 0.55)
ylims!(ax, -max_half - 2.6, max_half + 2.0)

Legend(
    fig[2, 1],
    [MarkerElement(marker = :circle, color = type_color[t], markersize = 22, strokecolor = PAGE_BG, strokewidth = 1.5)
     for t in types],
    [uppercasefirst(string(t)) * " layer" for t in types],
    LAYER_TYPE;
    orientation = :horizontal,
    titleposition = :left,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    titlecolor = INK,
    labelsize = 16,
    titlesize = 16,
    colgap = 28,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
