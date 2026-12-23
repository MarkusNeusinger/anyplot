# anyplot.ai
# scatter-density: Scatter Plot Colored by Point Density
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-23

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
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
# Imprint sequential ramp for marks: colored points on the page
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const MEASURED = "Measured peak memory (GB)"    # role: x
const PREDICTED = "Predicted peak memory (GB)"  # role: y

# Data: replace this block with your own table, for example df = CSV.read("memory.csv", DataFrame)
Random.seed!(42)
n_jobs = 3600
tier = rand(n_jobs)
measured = ifelse.(tier .< 0.62, exp.(log(4.0) .+ 0.35 .* randn(n_jobs)),
    ifelse.(tier .< 0.92, exp.(log(11.0) .+ 0.22 .* randn(n_jobs)), exp.(log(22.0) .+ 0.18 .* randn(n_jobs))))
predicted = measured .* exp.(0.09 .* randn(n_jobs))
outlier = rand(n_jobs) .< 0.06
predicted[outlier] .= measured[outlier] .* (0.35 .+ 1.6 .* rand(count(outlier)))
df = DataFrame(MEASURED => round.(measured; digits = 2), PREDICTED => round.(predicted; digits = 2))

# Plot: reads only df and the constants above
rows = dropmissing(df, [MEASURED, PREDICTED])
x = Float64.(rows[!, MEASURED])
y = Float64.(rows[!, PREDICTED])
n = length(x)

# Gaussian KDE on standardised positions (each axis divided by its spread); a fifth of Scott's bandwidth
# keeps a point beside the dense core from inheriting the core's density
sx = std(x)
sy = std(y)
bandwidth = 0.2 * n^(-1 / 6)
density = [sum(exp.(-(((x .- x[i]) ./ sx) .^ 2 .+ ((y .- y[i]) ./ sy) .^ 2) ./ (2 * bandwidth^2))) for i in 1:n]
density ./= maximum(density)
order = sortperm(density)

# Shared scale for both axes, a little outside the data
lo = min(minimum(x), minimum(y))
hi = max(maximum(x), maximum(y))
pad = 0.03 * (hi - lo)
lims = (lo - pad, hi + pad)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "Container Memory Forecast · scatter-density · julia · makie · anyplot.ai",
    titlesize = 18,
    titlecolor = INK,
    titlegap = 14,
    xlabel = MEASURED,
    ylabel = PREDICTED,
    xlabelsize = 17,
    ylabelsize = 17,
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
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    aspect = DataAspect(),
)
limits!(ax, lims..., lims...)

lines!(ax, [lims[1], lims[2]], [lims[1], lims[2]]; color = INK_SOFT, linewidth = 1.5, linestyle = :dash)
text!(ax, lims[2] - 2pad, lims[2] - 2pad; text = "1:1 line (perfect forecast)", color = INK_SOFT,
    fontsize = 14, align = (:right, :bottom), rotation = π / 4, offset = (-4, 6))

sc = scatter!(ax, x[order], y[order]; color = density[order], colormap = ANYPLOT_SEQ_MARKS,
    colorrange = (0, 1), markersize = 6, strokewidth = 0)

Colorbar(fig[1, 2], sc; label = "Relative point density (Gaussian KDE)", labelsize = 16, labelcolor = INK,
    ticklabelsize = 13, ticklabelcolor = INK_SOFT, tickcolor = INK_SOFT, spinewidth = 0,
    height = Relative(0.6), width = 18)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
