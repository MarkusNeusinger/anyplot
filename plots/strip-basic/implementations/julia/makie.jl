# anyplot.ai
# strip-basic: Basic Strip Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-05

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const BATCH = "Production Batch"            # role: category
const DIAMETER = "Bearing Diameter (mm)"    # role: value

# Data: replace this block with your own table, for example df = CSV.read("bearings.csv", DataFrame)
Random.seed!(42)
batch_means = [10.02, 9.97, 10.06, 9.94]
n_per_batch = 45
df = DataFrame(
    BATCH => repeat(["Batch A", "Batch B", "Batch C", "Batch D"]; inner = n_per_batch),
    DIAMETER => vcat([m .+ 0.09 .* randn(n_per_batch) for m in batch_means]...),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [BATCH, DIAMETER])
batches = unique(rows[!, BATCH])
group = [findfirst(==(b), batches) for b in rows[!, BATCH]]

# Random sideways jitter spreads each strip; layout only, values stay put
jitter_width = 0.3
x = group .+ (rand(nrow(rows)) .- 0.5) .* (2 * jitter_width)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "strip-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = BATCH,
    ylabel            = DIAMETER,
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
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks            = (1:length(batches), batches),
)

scatter!(ax, x, rows[!, DIAMETER];
    color       = IMPRINT_PALETTE[mod1.(group, length(IMPRINT_PALETTE))],
    markersize  = 10,
    alpha       = 0.6,
    strokewidth = 0.5,
    strokecolor = PAGE_BG,
)

# Per-batch mean reference tick, drawn on top of the points
mean_ticks = Point2f[]
for (i, b) in enumerate(batches)
    m = mean(rows[group .== i, DIAMETER])
    push!(mean_ticks, Point2f(i - jitter_width, m))
    push!(mean_ticks, Point2f(i + jitter_width, m))
end
linesegments!(ax, mean_ticks; color = INK, linewidth = 2.5)

xlims!(ax, 0.4, length(batches) + 0.6)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
