# anyplot.ai
# quiver-basic: Basic Quiver Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for marks (colored arrows on the page)
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const X_KM = "X position (km)"        # role: x
const Y_KM = "Y position (km)"        # role: y
const U_MS = "Eastward wind (m/s)"    # role: u
const V_MS = "Northward wind (m/s)"   # role: v
const SPEED_LABEL = "Wind speed (m/s)"

# Data: replace this block with your own table, for example df = CSV.read("wind.csv", DataFrame)
# Rankine vortex: solid-body rotation inside the eyewall, 1/r decay outside it;
# peak speed 33 m/s matches the Category-1 hurricane threshold.
Random.seed!(42)
xs = range(-8.0, 8.0; length = 20)
ys = range(-4.5, 4.5; length = 12)
gx = vec([xi for xi in xs, yi in ys])
gy = vec([yi for xi in xs, yi in ys])
r = sqrt.(gx .^ 2 .+ gy .^ 2)
theta = atan.(gy, gx)
core_radius = 3.0
v_max = 33.0
speed_true = ifelse.(r .<= core_radius, v_max .* r ./ core_radius, v_max .* core_radius ./ max.(r, 1e-6))
df = DataFrame(
    X_KM => gx,
    Y_KM => gy,
    U_MS => -speed_true .* sin.(theta),
    V_MS => speed_true .* cos.(theta),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [X_KM, Y_KM, U_MS, V_MS])
x = Float64.(rows[!, X_KM])
y = Float64.(rows[!, Y_KM])
u = Float64.(rows[!, U_MS])
v = Float64.(rows[!, V_MS])
speed = hypot.(u, v)

# One length scale for the whole field: the longest arrow spans 85 % of the grid spacing
spacing = minimum(diff(sort(unique(x))))
lengthscale = 0.85 * spacing / maximum(speed)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "quiver-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = X_KM,
    ylabel = Y_KM,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    aspect = DataAspect(),
)

arrow_plot = arrows2d!(
    ax,
    x,
    y,
    u,
    v;
    lengthscale = lengthscale,
    shaftwidth = 2.5,
    tipwidth = 11,
    tiplength = 11,
    color = speed,
    colormap = ANYPLOT_SEQ_MARKS,
    colorrange = (0, maximum(speed)),
)

Colorbar(
    fig[1, 2],
    arrow_plot;
    label = SPEED_LABEL,
    labelcolor = INK,
    labelsize = 14,
    ticklabelsize = 13,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
)

xlims!(ax, minimum(x) - spacing, maximum(x) + spacing)
ylims!(ax, minimum(y) - spacing, maximum(y) + spacing)

colsize!(fig.layout, 1, Relative(0.88))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
