# anyplot.ai
# contour-density: Density Contour Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using RDatasets
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp (fields stops): density is single-polarity and the
# colored bands fill the plot.
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const DURATION = "Eruption Duration (min)"           # role: x
const WAITING = "Waiting Time to Next Eruption (min)" # role: y

# Data: replace this block with your own table, for example df = CSV.read("eruptions.csv", DataFrame)
# Old Faithful geyser: the classic bimodal bivariate dataset for density contours.
faithful = RDatasets.dataset("datasets", "faithful")
df = DataFrame(DURATION => Float64.(faithful.Eruptions), WAITING => Float64.(faithful.Waiting))

# Plot: reads only df and the constants above
rows     = dropmissing(df, [DURATION, WAITING])
duration = rows[!, DURATION]
waiting  = rows[!, WAITING]
n        = length(duration)

# 2D Gaussian KDE evaluated on a regular grid, bandwidth via Silverman's rule.
pad_x = 0.15 * (maximum(duration) - minimum(duration))
pad_y = 0.15 * (maximum(waiting) - minimum(waiting))
xgrid = range(minimum(duration) - pad_x, maximum(duration) + pad_x; length = 150)
ygrid = range(minimum(waiting) - pad_y, maximum(waiting) + pad_y; length = 150)

bw_x = std(duration) * n^(-1 / 6)
bw_y = std(waiting) * n^(-1 / 6)

density = [
    sum(
        exp(-0.5 * (((xi - duration[k]) / bw_x)^2 + ((yi - waiting[k]) / bw_y)^2))
        for k in 1:n
    )
    for xi in xgrid, yi in ygrid
] ./ (n * 2π * bw_x * bw_y)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "Old Faithful Geyser · contour-density · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DURATION,
    ylabel            = WAITING,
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
    ygridvisible      = false,
)

cf = contourf!(ax, xgrid, ygrid, density; levels = 10, colormap = ANYPLOT_SEQ_FIELDS)
# Inner edges of the ten equal bands contourf! draws between the lowest and highest density
band_edges = range(minimum(density), maximum(density); length = 11)[2:(end - 1)]
contour!(ax, xgrid, ygrid, density; levels = collect(band_edges), color = (PAGE_BG, 0.35), linewidth = 1)
scatter!(
    ax, duration, waiting;
    color       = (INK, 0.35),
    markersize  = 6,
    strokewidth = 0.5,
    strokecolor = (PAGE_BG, 0.6),
)

Colorbar(
    fig[1, 2], cf;
    label          = "Density",
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.88))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
