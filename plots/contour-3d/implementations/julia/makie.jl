# anyplot.ai
# contour-3d: 3D Contour Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-10

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot). Terrain
# height is single-polarity, so the diverging ramp does not apply.
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants
const CONTOUR_STEP = 200   # metres between level curves

# Columns: set these to your table's column names
const EASTING = "Easting (km)"      # role: x
const NORTHING = "Northing (km)"    # role: y
const ELEVATION = "Elevation (m)"   # role: z

# Data: replace this block with your own table, for example df = CSV.read("terrain.csv", DataFrame)
# Synthetic mountain-range survey: three well-separated peaks plus a gentle
# ripple for surface texture. Deterministic, no RNG needed.
grid = range(-5, 5, length = 45)
elevation(e, n) =
    100 +
    1200 * exp(-((e - 2.0)^2) / 3 - ((n - 1.5)^2) / 3) +
    850 * exp(-((e + 2.5)^2) / 3 - ((n + 2.0)^2) / 3) +
    550 * exp(-((e + 2.0)^2) / 2 - ((n - 3.0)^2) / 2) +
    35 * sin(e) * cos(n)
df = DataFrame(
    EASTING => repeat(grid; inner = length(grid)),
    NORTHING => repeat(grid; outer = length(grid)),
    ELEVATION => [elevation(e, n) for e in grid for n in grid],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [EASTING, NORTHING, ELEVATION])
easting = sort(unique(rows[!, EASTING]))
northing = sort(unique(rows[!, NORTHING]))
ix = [searchsortedfirst(easting, e) for e in rows[!, EASTING]]
iy = [searchsortedfirst(northing, n) for n in rows[!, NORTHING]]
z = fill(NaN, length(easting), length(northing))
for (k, v) in enumerate(rows[!, ELEVATION])
    z[ix[k], iy[k]] = v
end
z_min, z_max = extrema(filter(!isnan, z))
levels = (floor(Int, z_min / CONTOUR_STEP) + 1) * CONTOUR_STEP:CONTOUR_STEP:z_max

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title = "contour-3d · julia · makie · anyplot.ai",
    titlesize = 28,
    titlecolor = INK,
    xlabel = EASTING,
    ylabel = NORTHING,
    zlabel = ELEVATION,
    xlabelsize = 16,
    ylabelsize = 16,
    zlabelsize = 16,
    xlabelcolor = INK,
    ylabelcolor = INK,
    zlabelcolor = INK,
    xticklabelsize = 13,
    yticklabelsize = 13,
    zticklabelsize = 13,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    zticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    ztickcolor = INK_SOFT,
    xspinecolor_1 = INK_SOFT,
    yspinecolor_1 = INK_SOFT,
    zspinecolor_1 = INK_SOFT,
    xspinecolor_2 = INK_SOFT,
    yspinecolor_2 = INK_SOFT,
    zspinecolor_2 = INK_SOFT,
    xspinecolor_3 = INK_SOFT,
    yspinecolor_3 = INK_SOFT,
    zspinecolor_3 = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    zgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xypanelvisible = false,
    xypanelcolor = PAGE_BG,
    xzpanelcolor = PAGE_BG,
    yzpanelcolor = PAGE_BG,
    backgroundcolor = PAGE_BG,
    aspect = (1, 1, 0.55),
    azimuth = 1.28 * pi,
    elevation = 0.16 * pi,
    protrusions = (60, 60, 10, 60),
)

# Shaded surface keeps the terrain's 3D geometry
surf = surface!(
    ax, easting, northing, z;
    colormap = IMPRINT_SEQ, colorrange = (z_min, z_max), shading = false,
)

# Level curves at regular intervals, traced on the surface at their true elevation
contour3d!(ax, easting, northing, z; levels = levels, color = INK, linewidth = 1.5)

Colorbar(
    fig[1, 2], surf;
    label = ELEVATION, width = 22,
    labelsize = 16, ticklabelsize = 13,
    labelcolor = INK, ticklabelcolor = INK_SOFT, tickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT, rightspinecolor = INK_SOFT,
    topspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.88))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
