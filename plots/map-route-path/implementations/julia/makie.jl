# anyplot.ai
# map-route-path: Route Path Map
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-26

using CairoMakie
using Colors
using DataFrames
using Downloads
using Random
import Makie.FileIO

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: first series is the brand green, red is the semantic end marker
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
# Imprint sequential ramp for marks (a colored line on the page)
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Constants
const TILE_URL    = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
const TILE_CREDIT = "Basemap: USGS The National Map"
const TILE_ZOOM   = 15
const TILE_ALPHA  = THEME == "light" ? 0.55 : 0.40   # tiles sit quietly under the route
const SMOOTH_HALF_WINDOW = 3

# Columns: set these to your table's column names
const SEQUENCE  = "Sequence"      # role: sequence
const LONGITUDE = "Longitude"     # role: lon
const LATITUDE  = "Latitude"      # role: lat
const ELEVATION = "Elevation (m)" # role: extra

# Data: replace this block with your own table, for example df = CSV.read("track.csv", DataFrame)
# A hiking trail GPS track that circles a peak but does not close, with measurement noise.
Random.seed!(42)
n_points = 260
centre_lat, centre_lon = 39.9800, -105.6800
radius_deg = 0.0075
harmonic_amp = [0.28, 0.14, 0.08, 0.05]
harmonic_phase = 2π .* rand(length(harmonic_amp))
theta = range(0, 2π * 0.78; length = n_points)
radius = [1.0 + sum(harmonic_amp[k] * sin(k * t + harmonic_phase[k]) for k in eachindex(harmonic_amp)) for t in theta]
lon_true = centre_lon .+ radius_deg .* radius .* cos.(theta)
lat_true = centre_lat .+ radius_deg .* radius .* sin.(theta)
peak_gauss = exp.(-((lon_true .- centre_lon) .^ 2 .+ (lat_true .- centre_lat) .^ 2) ./ (2 * 0.0045^2))
df = DataFrame(
    SEQUENCE => 1:n_points,
    LONGITUDE => lon_true .+ 0.00025 .* (rand(n_points) .- 0.5),
    LATITUDE => lat_true .+ 0.00025 .* (rand(n_points) .- 0.5),
    ELEVATION => 3450.0 .+ 300.0 .* peak_gauss .+ 15.0 .* (rand(n_points) .- 0.5),
)

# Plot: reads only df and the constants above
df = sort(df, SEQUENCE)

# Moving average, as for a noisy recorded track
function smooth_track(v, half_window)
    n = length(v)
    return [sum(v[max(1, i - half_window):min(n, i + half_window)]) / length(max(1, i - half_window):min(n, i + half_window)) for i in 1:n]
end

# Web Mercator in radians: x = longitude, y = asinh(tan(latitude))
merc_x(lon) = deg2rad.(lon)
merc_y(lat) = asinh.(tan.(deg2rad.(lat)))

lon_s = smooth_track(df[!, LONGITUDE], SMOOTH_HALF_WINDOW)
lat_s = smooth_track(df[!, LATITUDE], SMOOTH_HALF_WINDOW)
elev = coalesce.(df[!, ELEVATION], NaN)
px, py = merc_x(lon_s), merc_y(lat_s)

x_pad = 0.18 * (maximum(px) - minimum(px))
y_pad = 0.18 * (maximum(py) - minimum(py))
x_lo, x_hi = minimum(px) - x_pad, maximum(px) + x_pad
y_lo, y_hi = minimum(py) - y_pad, maximum(py) + y_pad

# Stitch the tiles that cover the view
n_tiles = 1 << TILE_ZOOM
tile_x(x) = floor(Int, (x + π) / 2π * n_tiles)
tile_y(y) = floor(Int, (π - y) / 2π * n_tiles)
tx_lo, tx_hi = tile_x(x_lo), tile_x(x_hi)
ty_lo, ty_hi = tile_y(y_hi), tile_y(y_lo)
tile_px = 256
stitched = fill(RGB{Float32}(PAGE_BG), tile_px * (ty_hi - ty_lo + 1), tile_px * (tx_hi - tx_lo + 1))
mktempdir() do tmp
    for ty in ty_lo:ty_hi, tx in tx_lo:tx_hi
        url = replace(TILE_URL, "{z}" => string(TILE_ZOOM), "{y}" => string(ty), "{x}" => string(tx))
        file = joinpath(tmp, "$(tx)_$(ty).jpg")
        try
            Downloads.download(url, file)
            tile = RGB{Float32}.(FileIO.load(file))
            r = (ty - ty_lo) * tile_px .+ (1:tile_px)
            c = (tx - tx_lo) * tile_px .+ (1:tile_px)
            stitched[r, c] = [RGB{Float32}(TILE_ALPHA * t + (1 - TILE_ALPHA) * RGB{Float32}(PAGE_BG)) for t in tile]
        catch e
            @warn "Tile ($tx, $ty) unavailable" exception = e
        end
    end
end
img = rotr90(stitched)   # [x west to east, y south to north]
img_x = (tx_lo / n_tiles * 2π - π, (tx_hi + 1) / n_tiles * 2π - π)
img_y = (π - (ty_hi + 1) / n_tiles * 2π, π - ty_lo / n_tiles * 2π)

# Direction-of-travel markers, sparse along the track
arrow_idx = 25:45:(length(px) - 10)
arrow_rot = [atan(py[i + 5] - py[i], px[i + 5] - px[i]) - π / 2 for i in arrow_idx]

# Ticks in degrees at round values, placed in Mercator coordinates
lon_ticks = filter(l -> rad2deg(x_lo) < l < rad2deg(x_hi), collect(floor(rad2deg(x_lo), digits = 3):0.005:ceil(rad2deg(x_hi), digits = 3)))
lat_ticks = filter(l -> rad2deg(atan(sinh(y_lo))) < l < rad2deg(atan(sinh(y_hi))), collect(floor(rad2deg(atan(sinh(y_lo))), digits = 3):0.005:ceil(rad2deg(atan(sinh(y_hi))), digits = 3)))
lon_labels = [string(round(abs(l); digits = 3), "°", l < 0 ? "W" : "E") for l in lon_ticks]
lat_labels = [string(round(abs(l); digits = 3), "°", l < 0 ? "S" : "N") for l in lat_ticks]

title_str = "Alpine Loop Trail · map-route-path · julia · makie · anyplot.ai"

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = 21,
    titlecolor        = INK,
    xlabel            = LONGITUDE,
    ylabel            = LATITUDE,
    xlabelsize        = 20,
    ylabelsize        = 20,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 16,
    yticklabelsize    = 16,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    xticks            = (merc_x(lon_ticks), lon_labels),
    yticks            = (merc_y(lat_ticks), lat_labels),
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
    aspect            = DataAspect(),
)

image!(ax, img_x[1] .. img_x[2], img_y[1] .. img_y[2], img; interpolate = true)

# Route: one continuous line, colored by elevation
lines!(ax, px, py; color = elev, colormap = ANYPLOT_SEQ_MARKS, linewidth = 6)
scatter!(ax, px[arrow_idx], py[arrow_idx]; marker = :utriangle, markersize = 22, rotation = arrow_rot,
    color = INK, strokewidth = 1.5, strokecolor = PAGE_BG)
scatter!(ax, [px[1]], [py[1]]; marker = :circle, markersize = 34, color = IMPRINT_PALETTE[1],
    strokewidth = 3, strokecolor = PAGE_BG)
scatter!(ax, [px[end]], [py[end]]; marker = :rect, markersize = 30, color = IMPRINT_PALETTE[5],
    strokewidth = 3, strokecolor = PAGE_BG)

# Fit the view to the route, the tiles reach beyond it
limits!(ax, x_lo, x_hi, y_lo, y_hi)

text!(ax, 0.99, 0.01; text = TILE_CREDIT, space = :relative, align = (:right, :bottom),
    fontsize = 14, color = INK_SOFT)

axislegend(ax,
    [
        MarkerElement(marker = :circle, color = IMPRINT_PALETTE[1], markersize = 22, strokewidth = 2, strokecolor = PAGE_BG),
        MarkerElement(marker = :rect, color = IMPRINT_PALETTE[5], markersize = 20, strokewidth = 2, strokecolor = PAGE_BG),
        MarkerElement(marker = :utriangle, color = INK, markersize = 16),
    ],
    ["Start (trailhead)", "End (exit)", "Direction of travel"];
    position = :rt, labelsize = 16, labelcolor = INK, framecolor = INK_SOFT, backgroundcolor = ELEVATED_BG,
    padding = (12, 12, 10, 10))

Colorbar(fig[1, 2]; colormap = ANYPLOT_SEQ_MARKS, limits = (minimum(skipmissing(elev)), maximum(skipmissing(elev))),
    label = ELEVATION, labelsize = 20, labelcolor = INK, ticklabelsize = 16, ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT, width = 22)
colsize!(fig.layout, 2, Fixed(110))

save("plot-$(THEME).png", fig; px_per_unit = 2)
