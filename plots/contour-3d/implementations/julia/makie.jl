# anyplot.ai
# contour-3d: 3D Contour Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (a colored surface), theme-specific stops.
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const EASTING   = "Easting (km)"    # role: x
const NORTHING  = "Northing (km)"   # role: y
const ELEVATION = "Elevation (m)"   # role: z

# Data: replace this block with your own grid table, for example df = CSV.read("terrain.csv", DataFrame)
# Synthetic mountain-range survey: three peaks plus a gentle ripple, no RNG.
grid = range(-5, 5, length = 45)
terrain(e, n) =
    100 +
    1200 * exp(-((e - 1.5)^2) / 4 - ((n - 1.0)^2) / 3) +
    900 * exp(-((e + 2.0)^2) / 3 - ((n + 1.5)^2) / 2.5) +
    600 * exp(-((e - 0.5)^2) / 2 - ((n - 2.5)^2) / 2) +
    35 * sin(e) * cos(n)
df = DataFrame(
    EASTING => repeat(grid; outer = length(grid)),
    NORTHING => repeat(grid; inner = length(grid)),
)
df[!, ELEVATION] = terrain.(df[!, EASTING], df[!, NORTHING])

# Plot: reads only df and the constants above
rows = dropmissing(df, [EASTING, NORTHING])
easting = Float64.(sort(unique(rows[!, EASTING])))
northing = Float64.(sort(unique(rows[!, NORTHING])))
z = fill(NaN, length(easting), length(northing))
for row in eachrow(rows)
    z[searchsortedfirst(easting, row[EASTING]), searchsortedfirst(northing, row[NORTHING])] =
        coalesce(row[ELEVATION], NaN)
end
levels = range(extrema(filter(!isnan, z))...; length = 8)[2:(end - 1)]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title              = "contour-3d · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = EASTING,
    ylabel             = NORTHING,
    zlabel             = ELEVATION,
    xlabelsize         = 14,
    ylabelsize         = 14,
    zlabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    zlabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    zticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    zticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    ztickcolor         = INK_SOFT,
    xspinecolor_1      = INK_SOFT,
    yspinecolor_1      = INK_SOFT,
    zspinecolor_1      = INK_SOFT,
    xspinecolor_2      = INK_SOFT,
    yspinecolor_2      = INK_SOFT,
    zspinecolor_2      = INK_SOFT,
    xspinecolor_3      = INK_SOFT,
    yspinecolor_3      = INK_SOFT,
    zspinecolor_3      = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    zgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xypanelcolor       = PAGE_BG,
    xzpanelcolor       = PAGE_BG,
    yzpanelcolor       = PAGE_BG,
    backgroundcolor    = PAGE_BG,
    aspect             = (1, 1, 0.55),
    azimuth            = 1.28 * pi,
    elevation          = 0.16 * pi,
    protrusions        = (60, 60, 10, 60),
)

surf = surface!(ax, easting, northing, z; colormap = ANYPLOT_SEQ_FIELDS, shading = false)

# Level curves at their true heights; a wider page-colored line under the ink
# line keeps the rings visible against both ends of the ramp.
contour3d!(ax, easting, northing, z; levels = levels, color = PAGE_BG, linewidth = 4)
contour3d!(ax, easting, northing, z; levels = levels, color = INK, linewidth = 1.6)

Colorbar(
    fig[1, 2], surf;
    label = ELEVATION, width = 22,
    labelcolor = INK, ticklabelcolor = INK_SOFT, tickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT, rightspinecolor = INK_SOFT,
    topspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.88))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
