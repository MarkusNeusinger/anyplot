# anyplot.ai
# scatter-color-mapped: Color-Mapped Scatter Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette continuous ramp for colored marks (theme-specific stops)
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns
const EASTING       = "Easting (m)"                  # role: x
const NORTHING      = "Northing (m)"                 # role: y
const CONCENTRATION = "Mineral Concentration (ppm)"  # role: color

# Data
Random.seed!(42)
n = 250
easting = rand(n) .* 120                                  # meters east of survey origin
northing = rand(n) .* 80                                  # meters north of survey origin
trend = 40.0 .+ 25.0 .* (easting ./ 120) .+ 10.0 .* sin.(northing ./ 12)
concentration = clamp.(trend .+ 15.0 .* randn(n), 5.0, 100.0)
df = DataFrame(EASTING => easting, NORTHING => northing, CONCENTRATION => concentration)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "scatter-color-mapped · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = EASTING,
    ylabel            = NORTHING,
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
)

sc = scatter!(
    ax, df[!, EASTING], df[!, NORTHING];
    color       = coalesce.(df[!, CONCENTRATION], NaN),
    colormap    = IMPRINT_SEQ,
    colorrange  = extrema(skipmissing(df[!, CONCENTRATION])),
    markersize  = 16,
    alpha       = 0.85,
    strokewidth = 0.75,
    strokecolor = PAGE_BG,
)

Colorbar(
    fig[1, 2], sc;
    label          = CONCENTRATION,
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
