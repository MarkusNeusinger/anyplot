# anyplot.ai
# streamline-basic: Basic Streamline Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using DataFrames
using LinearAlgebra

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for colored marks (lines), with each theme's stops
const IMPRINT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const EAST  = "Distance East of Center (km)"   # role: x
const NORTH = "Distance North of Center (km)"  # role: y
const WIND_U = "Eastward wind (m/s)"           # role: u
const WIND_V = "Northward wind (m/s)"          # role: v

# Data: replace this block with your own table, for example df = CSV.read("wind.csv", DataFrame)
# Wind spiraling into a low-pressure system (Rankine vortex core with a mild
# radial inflow), the classic cyclone pattern in synoptic charts.
xs = collect(range(-60.0, 60.0; length = 121))
grid_x = repeat(xs; outer = length(xs))
grid_y = repeat(xs; inner = length(xs))
r = sqrt.(grid_x .^ 2 .+ grid_y .^ 2) .+ 1.0e-6
tangential = ifelse.(r .<= 20.0, 0.6 .* r, 0.6 * 20.0^2 ./ r)
inflow = -0.05 .* r
theta = atan.(grid_y, grid_x)
df = DataFrame(
    EAST => grid_x,
    NORTH => grid_y,
    WIND_U => -tangential .* sin.(theta) .+ inflow .* cos.(theta),
    WIND_V => tangential .* cos.(theta) .+ inflow .* sin.(theta),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [EAST, NORTH, WIND_U, WIND_V])
x_axis = sort(unique(rows[!, EAST]))
y_axis = sort(unique(rows[!, NORTH]))
ix = searchsortedfirst.(Ref(x_axis), rows[!, EAST])
iy = searchsortedfirst.(Ref(y_axis), rows[!, NORTH])
u_grid = zeros(length(x_axis), length(y_axis))
v_grid = zeros(length(x_axis), length(y_axis))
counts = zeros(Int, length(x_axis), length(y_axis))
for (row, i, j) in zip(eachrow(rows), ix, iy)
    u_grid[i, j] += row[WIND_U]
    v_grid[i, j] += row[WIND_V]
    counts[i, j] += 1
end
u_grid ./= max.(counts, 1)
v_grid ./= max.(counts, 1)
dx = (x_axis[end] - x_axis[1]) / (length(x_axis) - 1)
dy = (y_axis[end] - y_axis[1]) / (length(y_axis) - 1)

# Bilinear lookup of the tabulated wind at any point of the grid
function wind_at(x, y)
    fx = clamp((x - x_axis[1]) / dx + 1, 1, length(x_axis) - 1e-9)
    fy = clamp((y - y_axis[1]) / dy + 1, 1, length(y_axis) - 1e-9)
    i, j = floor(Int, fx), floor(Int, fy)
    tx, ty = fx - i, fy - j
    blend(g) = (1 - tx) * (1 - ty) * g[i, j] + tx * (1 - ty) * g[i + 1, j] +
               (1 - tx) * ty * g[i, j + 1] + tx * ty * g[i + 1, j + 1]
    return Point2f(blend(u_grid), blend(v_grid))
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
    xticks            = -60:20:60,
    yticks            = -60:20:60,
)

streamlines = streamplot!(
    ax, wind_at,
    minimum(x_axis) .. maximum(x_axis), minimum(y_axis) .. maximum(y_axis);
    color = p -> norm(p),
    colormap = IMPRINT_SEQ_MARKS,
    gridsize = (16, 16),
    stepsize = 0.2,
    maxsteps = 1000,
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

# --- Save ----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
