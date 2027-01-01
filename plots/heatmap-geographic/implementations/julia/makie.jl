# anyplot.ai
# heatmap-geographic: Geographic Heatmap for Spatial Density
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2027-01-01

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

# Imprint sequential ramp (fields stops): density is single-polarity
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants
const BANDWIDTH_KM   = 60.0     # Gaussian smoothing scale of the density layer
const KM_PER_DEGREE  = 111.2    # length of one degree of latitude
const GRID_N         = 260      # cells per side of the density grid
const ALPHA_MAX      = 0.85     # layer opacity where the density is high
const ALPHA_FULL_AT  = 0.25     # share of the peak at which the opacity is reached
const MAP_PAD        = 1.0      # degrees of empty map around the outline and the points

# Simplified western-US outline: Pacific coastline and national borders,
# closed polygon of hardcoded points
const OUTLINE_LON = [-117.2, -118.5, -120.5, -122.5, -124.3, -124.1, -124.0, -124.7,
    -123.2, -116.0, -104.05, -104.05, -104.05, -102.05, -103.0, -106.5, -111.0, -117.2]
const OUTLINE_LAT = [32.5, 33.9, 34.6, 37.8, 40.3, 43.5, 46.2, 47.9,
    49.0, 49.0, 49.0, 45.0, 41.0, 37.0, 32.0, 31.8, 31.3, 32.5]

# Even-odd test: is the point (x, y) inside the closed polygon (px, py)?
function inside_polygon(x, y, px, py)
    inside = false
    j = length(px)
    for i in eachindex(px)
        if (py[i] > y) != (py[j] > y) && x < (px[j] - px[i]) * (y - py[i]) / (py[j] - py[i]) + px[i]
            inside = !inside
        end
        j = i
    end
    return inside
end

# Columns: set these to your table's column names
const LONGITUDE = "Longitude (°)"   # role: longitude
const LATITUDE  = "Latitude (°)"    # role: latitude
const ACRES     = "Acres burned"    # role: value

# Data: replace this block with your own table, for example df = CSV.read("ignitions.csv", DataFrame)
# Simulated wildfire ignitions: 300 per region, each inside the outline
Random.seed!(42)
cluster_lon        = [-119.5, -121.5, -108.0, -116.0, -112.5]
cluster_lat        = [37.5, 44.0, 39.5, 40.5, 33.0]
cluster_spread     = [1.6, 1.3, 1.7, 1.9, 1.4]
cluster_severity   = [320.0, 260.0, 220.0, 190.0, 160.0]
points_per_cluster = 300

longitudes   = Float64[]
latitudes    = Float64[]
acres_burned = Float64[]
for c in eachindex(cluster_lon)
    lon_c = Float64[]
    lat_c = Float64[]
    while length(lon_c) < points_per_cluster
        lon = cluster_lon[c] .+ cluster_spread[c] .* randn(points_per_cluster)
        lat = cluster_lat[c] .+ 0.75 * cluster_spread[c] .* randn(points_per_cluster)
        keep = [inside_polygon(lon[i], lat[i], OUTLINE_LON, OUTLINE_LAT) for i in eachindex(lon)]
        append!(lon_c, lon[keep])
        append!(lat_c, lat[keep])
    end
    append!(longitudes, lon_c[1:points_per_cluster])
    append!(latitudes, lat_c[1:points_per_cluster])
    append!(acres_burned, cluster_severity[c] .* exp.(0.6 .* randn(points_per_cluster)))
end
df = DataFrame(LONGITUDE => longitudes, LATITUDE => latitudes, ACRES => acres_burned)

# Plot: reads only df and the constants above
rows = dropmissing(df, [LONGITUDE, LATITUDE])
lon = rows[!, LONGITUDE]
lat = rows[!, LATITUDE]
acres = coalesce.(rows[!, ACRES], 0.0)
weights = acres ./ max(mean(acres), eps())

# Map extent: the outline and every point, plus a margin, so nothing touches the frame
lon_min = min(minimum(OUTLINE_LON), minimum(lon)) - MAP_PAD
lon_max = max(maximum(OUTLINE_LON), maximum(lon)) + MAP_PAD
lat_min = min(minimum(OUTLINE_LAT), minimum(lat)) - MAP_PAD
lat_max = max(maximum(OUTLINE_LAT), maximum(lat)) + MAP_PAD

# One kilometre spans the same length east-west and north-south: a degree of
# longitude is cos(latitude) as long as a degree of latitude
cos_mid = cosd((lat_min + lat_max) / 2)
map_aspect = (lon_max - lon_min) * cos_mid / (lat_max - lat_min)

# Gaussian kernel density, smoothed over BANDWIDTH_KM, in weighted ignitions per 10,000 km²
bw_lat = BANDWIDTH_KM / KM_PER_DEGREE
bw_lon = bw_lat / cos_mid
lon_grid = range(lon_min, lon_max; length = GRID_N)
lat_grid = range(lat_min, lat_max; length = GRID_N)
density = zeros(GRID_N, GRID_N)
for k in eachindex(lon)
    dx2 = ((lon_grid .- lon[k]) ./ bw_lon) .^ 2
    dy2 = ((lat_grid .- lat[k]) ./ bw_lat) .^ 2
    density .+= weights[k] .* exp.(-0.5 .* (dx2 .+ dy2'))
end
density .*= 1e4 / (2 * pi * BANDWIDTH_KM^2)
peak = maximum(density)

# Opacity rises from zero to ALPHA_MAX at ALPHA_FULL_AT of the peak, in the ramp's own colours
ramp_t = range(0, 1; length = 256)
density_cmap = [
    RGBAf(ANYPLOT_SEQ_FIELDS[t].r, ANYPLOT_SEQ_FIELDS[t].g, ANYPLOT_SEQ_FIELDS[t].b,
        ALPHA_MAX * min(t / ALPHA_FULL_AT, 1.0))
    for t in ramp_t
]

# Colorbar ticks: round values from 0
mag = 10.0^floor(log10(peak))
tick_step = peak / mag < 2.5 ? mag / 2 : mag
tick_values = collect(0:tick_step:peak)

title_str = "Wildfire Ignition Density, Western US · heatmap-geographic · julia · makie · anyplot.ai"
title_size = round(Int, 20 * (length(title_str) > 67 ? 67 / length(title_str) : 1.0))

fig = Figure(
    size            = (1200, 1200),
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
    limits            = (lon_min, lon_max, lat_min, lat_max),
    aspect            = map_aspect,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
)

# Basemap outline first, so the translucent density layer lies over it
lines!(ax, OUTLINE_LON, OUTLINE_LAT; color = INK, linewidth = 2.2)

heatmap!(ax, lon_grid, lat_grid, density;
    colormap    = density_cmap,
    colorrange  = (0, peak),
    interpolate = true,
)

# Every ignition at its own coordinates, small ink dots
scatter!(ax, lon, lat;
    color       = (INK, 0.3),
    markersize  = 4,
    strokewidth = 0,
)

Colorbar(fig[1, 2];
    colormap       = density_cmap,
    limits         = (0, peak),
    ticks          = tick_values,
    label          = "Acre-weighted ignitions per 10,000 km²",
    labelsize      = 15,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
