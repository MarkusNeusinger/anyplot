# anyplot.ai
# histogram-density: Density Histogram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const NOMINAL_FILL = 500.0  # the labelled fill weight every box is meant to hold
const N_BINS = 20

# Columns: set these to your table's column names
const WEIGHT = "Net Weight (g)"  # role: values

# Data: replace this block with your own table, for example df = CSV.read("weights.csv", DataFrame)
Random.seed!(42)
df = DataFrame(WEIGHT => 500 .+ 15 .* randn(450))

# Plot: reads only df and the constants above
rows = dropmissing(df, [WEIGHT])
weights = rows[!, WEIGHT]
mu = mean(weights)
sigma = std(weights)
x_fit = range(minimum(weights), maximum(weights); length = 200)
pdf_fit = @. exp(-0.5 * ((x_fit - mu) / sigma)^2) / (sigma * sqrt(2π))

# Callout target: the heaviest box, drawn at the density of its bin
bin_edges = range(minimum(weights), maximum(weights); length = N_BINS + 1)
heaviest = maximum(weights)
heavy_bin = count(>=(bin_edges[end-1]), weights) / (length(weights) * step(bin_edges))
label_y = heavy_bin + 0.1 * maximum(pdf_fit)

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "Cereal Box Net Weight · histogram-density · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = WEIGHT,
    ylabel = "Density (per g)",
    xlabelsize = 16,
    ylabelsize = 16,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 14,
    yticklabelsize = 14,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

hist!(
    ax, weights;
    normalization = :pdf,
    bins = N_BINS,
    color = IMPRINT_PALETTE[1],
    strokewidth = 1,
    strokecolor = PAGE_BG,
    label = "Observed boxes",
)

lines!(ax, x_fit, pdf_fit; color = IMPRINT_PALETTE[2], linewidth = 4, label = "Normal fit")

vlines!(ax, [NOMINAL_FILL]; color = INK, linestyle = :dash, linewidth = 3, label = "Nominal fill")

lines!(ax, [heaviest, heaviest], [heavy_bin, label_y]; color = INK_SOFT, linewidth = 2, linestyle = :dot)
text!(
    ax, heaviest, label_y;
    text = "Heaviest box: $(round(Int, heaviest)) g",
    align = (:right, :bottom), color = INK, fontsize = 16, font = :bold,
)

ylims!(ax, 0, maximum(pdf_fit) * 1.2)

axislegend(
    ax;
    position = :lt,
    framevisible = false,
    labelcolor = INK_SOFT,
    labelsize = 16,
    backgroundcolor = :transparent,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
