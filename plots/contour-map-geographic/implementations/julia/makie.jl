# anyplot.ai
# contour-map-geographic: Contour Lines on Geographic Map
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-01

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for filled fields (single-polarity elevation)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const LON_COL  = "Longitude"      # role: x
const LAT_COL  = "Latitude"       # role: y
const ELEV_COL = "Elevation (m)"  # role: value

# Data: replace this block with your own grid, for example df = CSV.read("elevation.csv", DataFrame)
# Synthetic elevation grid over the Cascade Range stratovolcanoes (Washington, USA)
Random.seed!(42)
peaks = DataFrame(
    name = ["Mount Baker", "Glacier Peak", "Mount Rainier", "Mount Adams", "Mount St. Helens"],
    lat  = [48.7768, 48.1112, 46.8529, 46.2024, 46.1912],
    lon  = [-121.8144, -121.1141, -121.7604, -121.4906, -122.1944],
    elev = [3286.0, 3213.0, 4392.0, 3743.0, 2549.0],
)
grid_lon = range(-123.6, -120.7; length = 72)
grid_lat = range(45.9, 49.1; length = 60)
# Rolling foothill baseline (west to east) plus a Gaussian bump per named summit
elevation(lo, la) =
    250.0 + 350.0 * clamp((lo + 123.2) / 2.5, 0.0, 1.0) +
    sum((e - 380.0) * exp(-(((lo - plo) / 0.22)^2 + ((la - pla) / 0.22)^2))
        for (e, plo, pla) in zip(peaks.elev, peaks.lon, peaks.lat))
df = DataFrame(
    LON_COL  => [lo for la in grid_lat for lo in grid_lon],
    LAT_COL  => [la for la in grid_lat for lo in grid_lon],
    ELEV_COL => [elevation(lo, la) for la in grid_lat for lo in grid_lon],
)
# Puget Sound coastline: a wavy west boundary marking land versus water
coast_lat = collect(grid_lat)
coast_lon = @. -123.35 + 0.20 * sin(2.3 * (coast_lat - 45.9)) - 0.05 * cos(4.1 * (coast_lat - 45.9))

# Plot: reads only df and the constants above
lons = sort(unique(df[!, LON_COL]))
lats = sort(unique(df[!, LAT_COL]))
z = reshape(df[!, ELEV_COL], length(lons), length(lats))  # longitude varies fastest

step_m       = 500.0
top_m        = ceil(maximum(skipmissing(df[!, ELEV_COL])) / step_m) * step_m
levels       = collect(0.0:step_m:top_m)
label_levels = collect(0.0:step_m:(step_m * 4))  # index contours; the tight rings near each
                                                  # summit stay unlabeled since the peak marker
                                                  # already states the exact elevation there

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Cascade Range Volcanoes · contour-map-geographic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Longitude (°W)",
    ylabel             = "Latitude (°N)",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xtickformat        = vs -> ["$(round(abs(v), digits = 1))°" for v in vs],
    ytickformat        = vs -> ["$(round(v, digits = 1))°" for v in vs],
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    limits             = (minimum(lons), maximum(lons), minimum(lats), maximum(lats)),
)

# Filled elevation contours
cf = contourf!(ax, lons, lats, z; levels = levels, colormap = ANYPLOT_SEQ_FIELDS)

# Contour lines at every level
contour!(ax, lons, lats, z; levels = levels, color = INK, linewidth = 1.0)

# Index contours carry the value labels
contour!(ax, lons, lats, z;
    levels         = label_levels,
    color          = INK,
    linewidth      = 1.4,
    labels         = true,
    labelsize      = 11,
    labelcolor     = INK,
    labelformatter = level -> "$(Int(round(level))) m",
)

# Mask the water west of the coastline, then stroke the shoreline itself
west_edge  = minimum(lons) - 0.3
water_poly = vcat(
    [Point2f(coast_lon[i], coast_lat[i]) for i in eachindex(coast_lat)],
    [Point2f(west_edge, coast_lat[i]) for i in reverse(eachindex(coast_lat))],
)
poly!(ax, water_poly; color = PAGE_BG, strokewidth = 0)
lines!(ax, coast_lon, coast_lat; color = INK_SOFT, linewidth = 2.5, label = "Puget Sound coastline")

# Volcanic summits, labeled with elevation
scatter!(ax, peaks.lon, peaks.lat;
    marker      = :utriangle,
    markersize  = 16,
    color       = INK,
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
    label       = "Volcanic peak",
)
for p in eachrow(peaks)
    text!(ax, p.lon, p.lat;
        text        = "$(p.name) ($(Int(round(p.elev))) m)",
        fontsize    = 12,
        font        = :bold,
        color       = INK,
        strokecolor = PAGE_BG,
        strokewidth = 0.8,
        align       = (:center, :bottom),
        offset      = (0, 14),
    )
end

axislegend(ax;
    position        = :rb,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    framecolor      = INK_SOFT,
    labelsize       = 11,
)

Colorbar(fig[1, 2], cf;
    label          = ELEV_COL,
    labelcolor     = INK,
    labelsize      = 14,
    tickcolor      = INK_SOFT,
    ticklabelcolor = INK_SOFT,
    ticklabelsize  = 12,
    ticks          = levels,
    width          = 20,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
