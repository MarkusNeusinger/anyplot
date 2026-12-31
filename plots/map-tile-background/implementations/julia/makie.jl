# anyplot.ai
# map-tile-background: Map with Tile Background
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-27

using CairoMakie
using Colors
using Random
using Downloads

Random.seed!(42)

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint sequential ramp for marks (colored points on the page)
const ANYPLOT_SEQ = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# USGS The National Map topographic tiles (no dark variant): the same tiles in both
# themes, drawn translucent over the page color so the map stays quieter than the data
const TILE_URL     = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
const TILE_CREDIT  = "Basemap: USGS The National Map"
const TILE_ALPHA   = THEME == "light" ? 0.55f0 : 0.72f0
const CAPTION      = "Illustrative visitor numbers, not published statistics."

# City data: major tourist destinations with annual visitor counts (millions)
const city_names = [
    "Paris", "London", "New York", "Tokyo", "Barcelona",
    "Rome", "Dubai", "Istanbul", "Amsterdam", "Singapore",
    "Sydney", "Bangkok", "Mumbai", "Berlin", "Prague",
    "Vienna", "Budapest", "Lisbon", "Copenhagen", "Stockholm",
]
const lons = Float64[
    2.35, -0.12, -74.0, 139.7, 2.17,
    12.5, 55.3, 28.98, 4.9, 103.8,
    151.2, 100.5, 72.88, 13.41, 14.42,
    16.37, 19.04, -9.14, 12.57, 18.07,
]
const lats = Float64[
    48.85, 51.51, 40.71, 35.68, 41.39,
    41.9, 25.2, 41.01, 52.37, 1.35,
    -33.87, 13.75, 19.08, 52.52, 50.08,
    48.21, 47.5, 38.72, 55.68, 59.33,
]
const visitors = Float64[
    34.0, 31.0, 13.6, 12.9, 9.0,
    9.7, 16.7, 14.0, 8.6, 19.1,
    3.8, 22.8, 7.0, 5.3, 4.4,
    6.8, 4.4, 4.1, 2.7, 2.9,
]

# Convert latitudes to Mercator Y for correct Web Mercator projection
y_merc       = log.(tan.(lats .* π ./ 180) .+ 1 ./ cos.(lats .* π ./ 180))
v_min        = minimum(visitors)
v_max        = maximum(visitors)
v_norm       = (visitors .- v_min) ./ (v_max - v_min)
marker_sizes = 10.0 .+ 28.0 .* v_norm

# Padded axis extent (12 % padding in each direction)
lon_pad      = (maximum(lons)   - minimum(lons))   * 0.12
merc_pad     = (maximum(y_merc) - minimum(y_merc)) * 0.12
ax_lon_min   = minimum(lons)   - lon_pad
ax_lon_max   = maximum(lons)   + lon_pad
ax_merc_min  = minimum(y_merc) - merc_pad
ax_merc_max  = maximum(y_merc) + merc_pad
pad_lat_north = atan(sinh(ax_merc_max)) * 180 / π
pad_lat_south = atan(sinh(ax_merc_min)) * 180 / π

# Tile grid parameters
const ZOOM    = 3
const TILE_PX = 256

n_zoom = 1 << ZOOM   # tiles per axis (EPSG:3857 slippy-map convention)
tx_min = clamp(floor(Int, (ax_lon_min + 180) / 360 * n_zoom), 0, n_zoom - 1)
tx_max = clamp(floor(Int, (ax_lon_max + 180) / 360 * n_zoom), 0, n_zoom - 1)
# north edge → smaller tile y index, south edge → larger
ty_min = clamp(floor(Int, (π - log(tan(pad_lat_north * π / 180) + 1 / cos(pad_lat_north * π / 180))) / (2π) * n_zoom), 0, n_zoom - 1)
ty_max = clamp(floor(Int, (π - log(tan(pad_lat_south * π / 180) + 1 / cos(pad_lat_south * π / 180))) / (2π) * n_zoom), 0, n_zoom - 1)

n_tx = tx_max - tx_min + 1
n_ty = ty_max - ty_min + 1

# Stitched raster: [pixel_x, pixel_y] where x = west→east, y = north→south
stitched = fill(RGBA{Float32}(0.87f0, 0.87f0, 0.87f0, 0.0f0), TILE_PX * n_tx, TILE_PX * n_ty)

mktempdir() do tmpdir
    for iy in 0:(n_ty - 1), ix in 0:(n_tx - 1)
        tx  = tx_min + ix
        ty  = ty_min + iy
        url = replace(TILE_URL,
            "{z}" => string(ZOOM), "{x}" => string(tx), "{y}" => string(ty))
        fpath = joinpath(tmpdir, "$(tx)_$(ty).png")
        try
            Downloads.download(url, fpath)
            tile_mat = Makie.FileIO.load(fpath)   # size = (height, width) = [row, col] = [y, x]
            # Transpose to [x, y] layout expected by the stitched array
            tile_rgba = RGBA{Float32}.(RGB{Float32}.(tile_mat), TILE_ALPHA)
            tile_t = permutedims(tile_rgba, (2, 1))
            stitched[ix*TILE_PX+1:(ix+1)*TILE_PX, iy*TILE_PX+1:(iy+1)*TILE_PX] = tile_t
        catch e
            @warn "Tile ($tx, $ty) unavailable" exception = e
        end
    end
end

# Geographic bounds of the full stitched raster
img_lon_west   = tx_min / n_zoom * 360 - 180
img_lon_east   = (tx_max + 1) / n_zoom * 360 - 180
img_merc_north = π * (1 - 2 * ty_min / n_zoom)
img_merc_south = π * (1 - 2 * (ty_max + 1) / n_zoom)

# Flip y so index 1 maps to the south (Makie image! convention: y increases upward)
img_makie = reverse(stitched, dims = 2)

# Latitude tick marks in Mercator Y with degree labels
lat_ticks_deg = filter(l -> pad_lat_south < l < pad_lat_north, [-30.0, 0.0, 30.0, 60.0])
lat_tick_merc = log.(tan.(lat_ticks_deg .* π ./ 180) .+ 1 ./ cos.(lat_ticks_deg .* π ./ 180))
lat_tick_strs = [l >= 0 ? "$(round(Int, l))°N" : "$(round(Int, -l))°S" for l in lat_ticks_deg]

lon_ticks_deg = filter(l -> ax_lon_min < l < ax_lon_max, [-60.0, 0.0, 60.0, 120.0])
lon_tick_strs = [l >= 0 ? "$(round(Int, l))°E" : "$(round(Int, -l))°W" for l in lon_ticks_deg]

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "map-tile-background · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Longitude",
    ylabel             = "Latitude",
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
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    xticks             = (lon_ticks_deg, lon_tick_strs),
    yticks             = (lat_tick_merc, lat_tick_strs),
    limits             = (ax_lon_min, ax_lon_max, ax_merc_min, ax_merc_max),
)

# Tile background layer
image!(ax, (img_lon_west, img_lon_east), (img_merc_south, img_merc_north), img_makie)

# Data layer: scatter by visitor count (size + color)
scatter!(ax, lons, y_merc;
    color       = v_norm,
    colormap    = ANYPLOT_SEQ,
    markersize  = marker_sizes,
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
)

# Labels for top 8 most-visited cities
top8 = sortperm(visitors, rev = true)[1:8]
# Each label sits on a small translucent plate in the page color; (dx, dy) in {-1, 0, 1}
# picks the side of the marker, chosen to stay clear of neighbouring markers and tile names
label_side = Dict(
    "Paris" => (1, -1), "London" => (-1, 1), "New York" => (1, 1), "Tokyo" => (-1, 1),
    "Dubai" => (1, 1), "Istanbul" => (1, 1), "Singapore" => (1, -1), "Bangkok" => (-1, 0),
)
label_fs = 11
const PLATE_K = 1.6   # a :rect marker draws smaller than its markersize
for i in top8
    w = 0.58 * label_fs * length(city_names[i]) + 10
    h = label_fs + 8
    dx, dy = label_side[city_names[i]]
    r = marker_sizes[i] / 2 + 3
    centre = (dx * (r + w / 2), dy * (r + h / 2))
    scatter!(ax, [lons[i]], [y_merc[i]];
        marker        = :rect,
        markersize    = Vec2f(w, h) .* PLATE_K,
        marker_offset = Vec2f(centre...),
        color         = (PAGE_BG, 0.78),
    )
    text!(ax, lons[i], y_merc[i];
        text     = city_names[i],
        fontsize = label_fs,
        color    = INK,
        offset   = centre,
        align    = (:center, :center),
    )
end

# Tile credit and caption on one plate in the bottom-right corner of the map
credit_w = 0.55 * 10 * length(CAPTION) + 12
scatter!(ax, [ax_lon_max], [ax_merc_min];
    marker        = :rect,
    markersize    = Vec2f(credit_w, 32) .* PLATE_K,
    marker_offset = Vec2f(-credit_w / 2 - 2, 18),
    color         = (PAGE_BG, 0.78),
)
text!(ax, ax_lon_max, ax_merc_min;
    text     = TILE_CREDIT * "\n" * CAPTION,
    fontsize = 10,
    color    = INK,
    align    = (:right, :bottom),
    offset   = (-6, 5),
)

Colorbar(
    fig[1, 2];
    colormap       = ANYPLOT_SEQ,
    limits         = (v_min, v_max),
    label          = "Annual Visitors (millions)",
    labelcolor     = INK,
    tickcolor      = INK_SOFT,
    ticklabelcolor = INK_SOFT,
    width          = 20,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
