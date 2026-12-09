# anyplot.ai
# streamline-basic: Basic Streamline Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using DataFrames
using LinearAlgebra

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for colored marks (lines), each theme with its own stops
const IMPRINT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const EAST  = "Distance East of Center (km)"   # role: x
const NORTH = "Distance North of Center (km)"  # role: y
const WIND_U = "Eastward wind (m/s)"           # role: u
const WIND_V = "Northward wind (m/s)"          # role: v

# Data: replace this block with your own table, for example df = CSV.read("wind.csv", DataFrame)
# Wind spiraling into a low-pressure system: Rankine vortex core with a mild
# radial inflow, the classic cyclone pattern in synoptic charts.
function wind_velocity(x, y)
    r = sqrt(x^2 + y^2) + 1.0e-6
    core_radius = 20.0
    omega = 0.6
    tangential = r <= core_radius ? omega * r : omega * core_radius^2 / r
    inflow = -0.05 * r
    theta = atan(y, x)
    return (-tangential * sin(theta) + inflow * cos(theta),
            tangential * cos(theta) + inflow * sin(theta))
end
grid_km = collect(-60.0:2.0:60.0)
df = DataFrame(
    EAST => repeat(grid_km; inner = length(grid_km)),
    NORTH => repeat(grid_km; outer = length(grid_km)),
)
df[!, WIND_U] = [wind_velocity(x, y)[1] for (x, y) in zip(df[!, EAST], df[!, NORTH])]
df[!, WIND_V] = [wind_velocity(x, y)[2] for (x, y) in zip(df[!, EAST], df[!, NORTH])]

# Plot: reads only df and the constants above
rows = dropmissing(df, [EAST, NORTH, WIND_U, WIND_V])  # a cell without a reading stays calm (0)
xs = sort(unique(rows[!, EAST]))
ys = sort(unique(rows[!, NORTH]))
ix = [searchsortedfirst(xs, x) for x in rows[!, EAST]]
iy = [searchsortedfirst(ys, y) for y in rows[!, NORTH]]
U = zeros(length(xs), length(ys))
V = zeros(length(xs), length(ys))
for k in eachindex(ix)
    U[ix[k], iy[k]] = rows[k, WIND_U]
    V[ix[k], iy[k]] = rows[k, WIND_V]
end

# Bilinear interpolation of the gridded wind at a point
function wind_at(p, xs, ys, U, V)
    i = clamp(searchsortedlast(xs, p[1]), 1, length(xs) - 1)
    j = clamp(searchsortedlast(ys, p[2]), 1, length(ys) - 1)
    tx = clamp((p[1] - xs[i]) / (xs[i + 1] - xs[i]), 0, 1)
    ty = clamp((p[2] - ys[j]) / (ys[j + 1] - ys[j]), 0, 1)
    u = (1 - tx) * (1 - ty) * U[i, j] + tx * (1 - ty) * U[i + 1, j] + (1 - tx) * ty * U[i, j + 1] + tx * ty * U[i + 1, j + 1]
    v = (1 - tx) * (1 - ty) * V[i, j] + tx * (1 - ty) * V[i + 1, j] + (1 - tx) * ty * V[i, j + 1] + tx * ty * V[i + 1, j + 1]
    return Point2f(u, v)
end

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "streamline-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = EAST,
    ylabel            = NORTH,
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
    aspect            = DataAspect(),
)

streamlines = streamplot!(
    ax, p -> wind_at(p, xs, ys, U, V), first(xs) .. last(xs), first(ys) .. last(ys);
    color = p -> norm(p),
    colormap = IMPRINT_SEQ_MARKS,
    gridsize = (32, 32),
    arrow_size = 14,
    linewidth = 2.5,
)

Colorbar(
    fig[1, 2], streamlines;
    label = "Wind Speed (m/s)",
    labelsize = 14,
    labelcolor = INK,
    ticklabelsize = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
    width = 18,
)

colgap!(fig.layout, 1, 16)

# --- Save ----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
