# anyplot.ai
# streamline-basic: Basic Streamline Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using LinearAlgebra
using DataFrames

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint continuous ramp (marks: colored lines on the page)
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const X_COL = "East of center (km)"         # role: x
const Y_COL = "North of center (km)"        # role: y
const U_COL = "Eastward wind (m/s)"         # role: u
const V_COL = "Northward wind (m/s)"        # role: v

# Data: wind spiraling into a low-pressure system (Rankine vortex core with a
# mild radial inflow), sampled on a regular grid; replace with your own table
xs = range(-60.0, 60.0; length = 41)
grid = [(x, y) for y in xs for x in xs]
r = [sqrt(x^2 + y^2) + 1.0e-6 for (x, y) in grid]
tangential = [ri <= 20.0 ? 0.6 * ri : 0.6 * 20.0^2 / ri for ri in r]
inflow = -0.05 .* r
theta = [atan(y, x) for (x, y) in grid]
df = DataFrame(
    X_COL => first.(grid),
    Y_COL => last.(grid),
    U_COL => -tangential .* sin.(theta) .+ inflow .* cos.(theta),
    V_COL => tangential .* cos.(theta) .+ inflow .* sin.(theta),
)

# Plot: streamplot! samples a function, so interpolate the table's grid bilinearly
rows = dropmissing(df, [X_COL, Y_COL, U_COL, V_COL])
gx = sort(unique(rows[!, X_COL]))
gy = sort(unique(rows[!, Y_COL]))
u_grid = zeros(length(gx), length(gy))
v_grid = zeros(length(gx), length(gy))
for row in eachrow(rows)
    i = searchsortedfirst(gx, row[X_COL])
    j = searchsortedfirst(gy, row[Y_COL])
    u_grid[i, j] = row[U_COL]
    v_grid[i, j] = row[V_COL]
end
function wind_velocity(x, y)
    i = clamp(searchsortedlast(gx, x), 1, length(gx) - 1)
    j = clamp(searchsortedlast(gy, y), 1, length(gy) - 1)
    tx = clamp((x - gx[i]) / (gx[i + 1] - gx[i]), 0.0, 1.0)
    ty = clamp((y - gy[j]) / (gy[j + 1] - gy[j]), 0.0, 1.0)
    bilinear(g) = (1 - tx) * (1 - ty) * g[i, j] + tx * (1 - ty) * g[i + 1, j] +
                  (1 - tx) * ty * g[i, j + 1] + tx * ty * g[i + 1, j + 1]
    return Point2f(bilinear(u_grid), bilinear(v_grid))
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "streamline-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = X_COL,
    ylabel            = Y_COL,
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
    ax, wind_velocity, -60.0 .. 60.0, -60.0 .. 60.0;
    color = p -> norm(p),
    colormap = ANYPLOT_SEQ_MARKS,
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

# DataAspect() forces the axis into a square; tie the column width to the row
# height (rather than a fixed Relative share of the figure) so the colorbar
# hugs the axis instead of floating in leftover 16:9 whitespace.
colsize!(fig.layout, 1, Aspect(1, 1.0))
colgap!(fig.layout, 1, 16)

# --- Save ----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
