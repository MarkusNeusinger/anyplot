# anyplot.ai
# heatmap-geographic: Geographic Heatmap for Spatial Density
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette (single-series use: position 1 only) and the sequential
# field ramp for density, with its own stops per theme
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants
# Simplified western-US basemap (Pacific coastline + national borders): a small
# set of boundary points, no GeoMakie needed
const BOUNDARY_LON = [-117.2, -118.5, -120.5, -122.5, -124.3, -124.1, -124.0, -124.7,
    -123.2, -116.0, -104.05, -104.05, -104.05, -102.05, -103.0, -106.5, -111.0, -117.2]
const BOUNDARY_LAT = [32.5, 33.9, 34.6, 37.8, 40.3, 43.5, 46.2, 47.9,
    49.0, 49.0, 49.0, 45.0, 41.0, 37.0, 32.0, 31.8, 31.3, 32.5]

# Columns: set these to your table's column names
const LONGITUDE = "Longitude (°)"                # role: longitude
const LATITUDE = "Latitude (°)"                  # role: latitude
const ACRES = "Acres burned"                     # role: value

# Data: replace this block with your own table, for example df = CSV.read("ignitions.csv", DataFrame)
# Simulated wildfire ignitions across the western US: five fire-prone regions,
# each with an average burn severity (acres)
Random.seed!(42)
cluster_lon      = [-119.5, -121.5, -108.0, -116.0, -112.5]
cluster_lat      = [37.5, 44.0, 39.5, 40.5, 33.0]
cluster_spread   = [1.6, 1.3, 1.7, 1.9, 1.4]
cluster_severity = [320.0, 260.0, 220.0, 190.0, 160.0]
points_per_cluster = 300
sim_lon = Float64[]
sim_lat = Float64[]
sim_acres = Float64[]
for c in eachindex(cluster_lon)
    append!(sim_lon, cluster_lon[c] .+ cluster_spread[c] .* randn(points_per_cluster))
    append!(sim_lat, cluster_lat[c] .+ 0.75 * cluster_spread[c] .* randn(points_per_cluster))
    append!(sim_acres, cluster_severity[c] .* exp.(0.6 .* randn(points_per_cluster)))
end
df = DataFrame(LONGITUDE => sim_lon, LATITUDE => sim_lat, ACRES => sim_acres)

# Plot: reads only df and the constants above
# Rows with a missing coordinate or weight cannot enter the density
rows = dropmissing(df, [LONGITUDE, LATITUDE, ACRES])
longitudes = Float64.(rows[!, LONGITUDE])
latitudes = Float64.(rows[!, LATITUDE])
n_points = length(longitudes)
weights = rows[!, ACRES] ./ mean(rows[!, ACRES])

# Plotted region: the data's extent plus a margin of 8 % of its span
lon_pad = 0.08 * (maximum(longitudes) - minimum(longitudes))
lat_pad = 0.08 * (maximum(latitudes) - minimum(latitudes))
lon_lo, lon_hi = minimum(longitudes) - lon_pad, maximum(longitudes) + lon_pad
lat_lo, lat_hi = minimum(latitudes) - lat_pad, maximum(latitudes) + lat_pad

# Kernel density estimation on a regular lon/lat grid (Silverman's rule of
# thumb bandwidth, per dimension)
bw_lon = std(longitudes) * n_points^(-1 / 6)
bw_lat = std(latitudes) * n_points^(-1 / 6)

grid_n = 100
lon_grid = range(lon_lo, lon_hi; length=grid_n)
lat_grid = range(lat_lo, lat_hi; length=grid_n)
norm_factor = 1.0 / (2 * pi * bw_lon * bw_lat)

# Broadcast the (grid_n,) squared-distance vectors into a (grid_n, grid_n)
# outer sum per point, accumulating over points
density = zeros(grid_n, grid_n)
for k in 1:n_points
    dx2 = ((lon_grid .- longitudes[k]) ./ bw_lon) .^ 2
    dy2 = ((lat_grid .- latitudes[k]) ./ bw_lat) .^ 2
    density .+= weights[k] .* exp.(-0.5 .* (dx2 .+ dy2'))
end
density .*= norm_factor

# Title (fontsize scales down once the descriptive prefix pushes past the
# ~67-char mandated-title baseline) -------------------------------------------
title_str = "Wildfire Ignition Density, Western US · heatmap-geographic · julia · makie · anyplot.ai"
title_ratio = length(title_str) > 67 ? 67 / length(title_str) : 1.0
title_size = round(Int, 20 * title_ratio)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_size,
    titlecolor        = INK,
    xlabel            = LONGITUDE,
    ylabel            = LATITUDE,
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 13,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    aspect            = DataAspect(),
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
)

# Basemap: simplified coastline/border outline, drawn first so the
# semi-transparent density layer shows it through underneath
lines!(ax, BOUNDARY_LON, BOUNDARY_LAT; color=INK_SOFT, linewidth=2.2)
xlims!(ax, lon_lo, lon_hi)
ylims!(ax, lat_lo, lat_hi)

hm = heatmap!(ax, lon_grid, lat_grid, density; colormap=ANYPLOT_SEQ_FIELDS, alpha=0.7)

# Raw ignition points, faint, for spatial context under the density layer
scatter!(ax, longitudes, latitudes;
    color       = (PAGE_BG, 0.45),
    markersize  = 5,
    strokewidth = 0,
)

Colorbar(fig[1, 2], hm;
    label          = "Weighted ignition density",
    labelsize      = 15,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit=2)
