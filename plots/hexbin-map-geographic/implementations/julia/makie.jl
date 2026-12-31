# anyplot.ai
# hexbin-map-geographic: Hexagonal Binning Map
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID_COLOR  = THEME == "light" ?
    RGBAf(26/255f0, 26/255f0, 23/255f0, 0.12f0) :
    RGBAf(240/255f0, 239/255f0, 232/255f0, 0.12f0)

# Water fill and coastline colors for the geographic base map
const WATER_FILL  = THEME == "light" ?
    RGBAf(0.58f0, 0.75f0, 0.88f0, 0.60f0) :
    RGBAf(0.18f0, 0.35f0, 0.56f0, 0.70f0)
const COAST_LINE  = THEME == "light" ?
    RGBAf(0.20f0, 0.38f0, 0.55f0, 0.95f0) :
    RGBAf(0.50f0, 0.70f0, 0.88f0, 0.90f0)

# Imprint sequential ramp for density (fields: colored cells fill the map)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns
const LON = "Longitude"  # role: lon
const LAT = "Latitude"   # role: lat

# Map extent
const LON_LO, LON_HI = -122.515, -122.360
const LAT_LO, LAT_HI =   37.700,   37.835

# Land of San Francisco County: the shoreline rings (peninsula, Yerba Buena and
# Treasure Island, Alcatraz) from the US Census Bureau cartographic boundary
# file of US counties (2023, 1:500,000), 143 points in total; longitude, latitude.
const LAND_RINGS = [
    Point2f[(-122.51448, 37.78083), (-122.50984, 37.78461), (-122.50531, 37.78831), (-122.49376, 37.78796), (-122.49288, 37.78793), (-122.48578, 37.79063), (-122.48576, 37.79068), (-122.48030, 37.80129), (-122.47817, 37.80835), (-122.47719, 37.80912), (-122.47679, 37.80944), (-122.47070, 37.80855), (-122.46379, 37.80465), (-122.44848, 37.80602), (-122.44103, 37.80669), (-122.43243, 37.80746), (-122.42657, 37.80799), (-122.42092, 37.80849), (-122.42026, 37.80855), (-122.41948, 37.80858), (-122.40953, 37.80890), (-122.40549, 37.80703), (-122.40311, 37.80592), (-122.40179, 37.80531), (-122.40085, 37.80488), (-122.40108, 37.80362), (-122.39733, 37.79947), (-122.39227, 37.79389), (-122.38848, 37.78970), (-122.38777, 37.78892), (-122.38767, 37.78881), (-122.38767, 37.78739), (-122.38767, 37.78718), (-122.38767, 37.78279), (-122.38767, 37.77680), (-122.38522, 37.76877), (-122.38571, 37.76725), (-122.38676, 37.76400), (-122.38685, 37.76371), (-122.38228, 37.76085), (-122.38133, 37.75531), (-122.38285, 37.75359), (-122.38310, 37.75331), (-122.38227, 37.75315), (-122.37656, 37.75207), (-122.37624, 37.74852), (-122.37299, 37.74531), (-122.36780, 37.74018), (-122.36824, 37.73987), (-122.37384, 37.73957), (-122.37578, 37.73582), (-122.37587, 37.73566), (-122.37518, 37.73470), (-122.37498, 37.73386), (-122.37461, 37.73288), (-122.37333, 37.73319), (-122.37202, 37.73421), (-122.37008, 37.73279), (-122.36977, 37.73270), (-122.36739, 37.73200), (-122.36616, 37.73284), (-122.36467, 37.73186), (-122.35928, 37.72859), (-122.36365, 37.72207), (-122.36287, 37.71811), (-122.36477, 37.71639), (-122.37929, 37.72430), (-122.38323, 37.72073), (-122.38304, 37.72061), (-122.37748, 37.71698), (-122.37598, 37.71600), (-122.38006, 37.71087), (-122.37877, 37.70952), (-122.37939, 37.70866), (-122.39155, 37.70976), (-122.39338, 37.70827), (-122.39511, 37.70834), (-122.40468, 37.70833), (-122.40529, 37.70826), (-122.40537, 37.70826), (-122.40648, 37.70832), (-122.41238, 37.70830), (-122.41518, 37.70823), (-122.41622, 37.70833), (-122.42008, 37.70823), (-122.42389, 37.70824), (-122.42535, 37.70862), (-122.43003, 37.70828), (-122.43134, 37.70823), (-122.43338, 37.70823), (-122.43459, 37.70813), (-122.44126, 37.70831), (-122.44208, 37.70823), (-122.44448, 37.70833), (-122.44588, 37.70823), (-122.44975, 37.70821), (-122.45230, 37.70814), (-122.45247, 37.70815), (-122.45436, 37.70823), (-122.45851, 37.70823), (-122.45905, 37.70823), (-122.46490, 37.70819), (-122.46894, 37.70823), (-122.46906, 37.70823), (-122.47133, 37.70823), (-122.48579, 37.70812), (-122.48613, 37.70815), (-122.48638, 37.70816), (-122.49809, 37.70813), (-122.50243, 37.70813), (-122.50648, 37.72373), (-122.50812, 37.73544), (-122.50999, 37.74881), (-122.51207, 37.76366), (-122.51313, 37.77078), (-122.51313, 37.77121)],
    Point2f[(-122.37768, 37.83046), (-122.37345, 37.83230), (-122.36875, 37.83129), (-122.36291, 37.82270), (-122.36429, 37.81887), (-122.35878, 37.81428), (-122.36078, 37.81283), (-122.36111, 37.80803), (-122.36229, 37.80702), (-122.36714, 37.80743), (-122.37165, 37.80938), (-122.37284, 37.81107), (-122.37127, 37.81467), (-122.37896, 37.82690)],
    Point2f[(-122.42523, 37.82859), (-122.42324, 37.82872), (-122.42025, 37.82651), (-122.42072, 37.82525), (-122.42277, 37.82526), (-122.42541, 37.82727)],
]

# Ray-casting point-in-polygon test, used to keep ride starts on land
function in_polygon(x, y, poly)
    inside = false
    j = length(poly)
    for i in eachindex(poly)
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi
            inside = !inside
        end
        j = i
    end
    return inside
end

# Data: synthetic bike-share ride starts in San Francisco, land only
Random.seed!(42)
cluster_centers = [
    (-122.4090, 37.7830),  # Union Square / Downtown
    (-122.4194, 37.7599),  # Mission District
    (-122.4030, 37.7700),  # SoMa
    (-122.4352, 37.7940),  # Marina
    (-122.4447, 37.7698),  # Haight-Ashbury
]
cluster_weights = [0.33, 0.22, 0.20, 0.13, 0.12]
cluster_stds    = [0.011, 0.012, 0.009, 0.008, 0.013]

n_total = 14000
lons = Float64[]
lats = Float64[]
for ((cx, cy), w, σ) in zip(cluster_centers, cluster_weights, cluster_stds)
    n_i = round(Int, n_total * w)
    append!(lons, cx .+ σ .* randn(n_i))
    append!(lats, cy .+ σ .* randn(n_i))
end

on_land = [
    LON_LO <= x <= LON_HI && LAT_LO <= y <= LAT_HI &&
    any(ring -> in_polygon(x, y, ring), LAND_RINGS)
    for (x, y) in zip(lons, lats)
]
df = DataFrame(LON => lons[on_land], LAT => lats[on_land])

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "SF Bike-Share · hexbin-map-geographic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = LON,
    ylabel             = LAT,
    xlabelsize         = 21,
    ylabelsize         = 21,
    xticklabelsize     = 18,
    yticklabelsize     = 18,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = GRID_COLOR,
    ygridcolor         = GRID_COLOR,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Base map: the water fills the extent, the land is drawn over it in the page
# color with the Census shoreline as its outline, all before the hexbins
poly!(ax, Rect2f(LON_LO, LAT_LO, LON_HI - LON_LO, LAT_HI - LAT_LO); color = WATER_FILL)
for ring in LAND_RINGS
    poly!(ax, ring; color = PAGE_BG, strokecolor = COAST_LINE, strokewidth = 1.2)
end

# Hexagonal density map overlaid on the base map
rows = dropmissing(df, [LON, LAT])
hb = hexbin!(ax, rows[!, LON], rows[!, LAT];
    cellsize    = 0.009,
    colormap    = ANYPLOT_SEQ_FIELDS,
    alpha       = 0.82,
    threshold   = 1,
    strokecolor = PAGE_BG,
    strokewidth = 0.5,
)

Colorbar(fig[1, 2], hb;
    label           = "Ride Count",
    labelsize       = 20,
    labelcolor      = INK,
    ticklabelsize   = 17,
    ticklabelcolor  = INK_SOFT,
    tickcolor       = INK_SOFT,
    width           = 24,
)

limits!(ax, LON_LO, LON_HI, LAT_LO, LAT_HI)
colgap!(fig.layout, 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
