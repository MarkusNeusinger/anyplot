# anyplot.ai
# line-3d-trajectory: 3D Line Plot for Trajectory Visualization
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# Theme tokens
THEME       = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette (position 1 = brand green)
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
# Imprint sequential ramp for marks (lines coloured by time)
ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Constants: Aizawa attractor parameters and one Runge-Kutta 4 step
A, B, C, D, E, F = 0.95, 0.7, 0.6, 3.5, 0.25, 0.1

function aizawa(x, y, z)
    return (
        (z - B) * x - D * y,
        D * x + (z - B) * y,
        C + A * z - z^3 / 3 - (x^2 + y^2) * (1 + E * z) + F * z * x^3,
    )
end

function rk4_step(x, y, z, dt)
    k1 = aizawa(x, y, z)
    k2 = aizawa(x + 0.5dt * k1[1], y + 0.5dt * k1[2], z + 0.5dt * k1[3])
    k3 = aizawa(x + 0.5dt * k2[1], y + 0.5dt * k2[2], z + 0.5dt * k2[3])
    k4 = aizawa(x + dt * k3[1], y + dt * k3[2], z + dt * k3[3])
    return (
        x + dt / 6 * (k1[1] + 2k2[1] + 2k3[1] + k4[1]),
        y + dt / 6 * (k1[2] + 2k2[2] + 2k3[2] + k4[2]),
        z + dt / 6 * (k1[3] + 2k2[3] + 2k3[3] + k4[3]),
    )
end

# Columns: set these to your table's column names
const TIME = "Time (dimensionless)"   # role: color
const X = "x"                         # role: x
const Y = "y"                         # role: y
const Z = "z"                         # role: z

# Data: replace this block with your own table, for example df = CSV.read("trajectory.csv", DataFrame)
# One run of the Aizawa attractor: a warm-up lets the start settle onto the attractor,
# then 2,001 points are recorded over time 0 to 30.
n_points = 2001
dt = 30.0 / (n_points - 1)
state = (0.1, 0.0, 0.0)
for _ in 1:2000
    global state = rk4_step(state..., 0.01)
end
path = Vector{NTuple{3, Float64}}(undef, n_points)
for i in 1:n_points
    path[i] = state
    global state = rk4_step(state..., dt)
end
df = DataFrame(
    TIME => (0:(n_points - 1)) .* dt,
    X => first.(path), Y => getindex.(path, 2), Z => last.(path),
)

# Plot: reads only df and the constants above
xs, ys, zs = (coalesce.(df[!, c], NaN) for c in (X, Y, Z))
ts = coalesce.(df[!, TIME], NaN)
t_lo, t_hi = extrema(skipmissing(df[!, TIME]))
first_row, last_row = 1, nrow(df)
start_color, end_color = ANYPLOT_SEQ_MARKS[0.0], ANYPLOT_SEQ_MARKS[1.0]

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

grid_color = RGBAf(INK.r, INK.g, INK.b, 0.15)
edge_color = RGBAf(INK.r, INK.g, INK.b, 0.2)
ax = Axis3(
    fig[1, 1];
    title           = "Aizawa Attractor · line-3d-trajectory · julia · makie · anyplot.ai",
    titlesize       = 22,
    titlecolor      = INK,
    xlabel          = X,
    ylabel          = Y,
    zlabel          = Z,
    xlabelsize      = 15,
    ylabelsize      = 15,
    zlabelsize      = 15,
    xlabelcolor     = INK,
    ylabelcolor     = INK,
    zlabelcolor     = INK,
    xticklabelsize  = 13,
    yticklabelsize  = 13,
    zticklabelsize  = 13,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    zticklabelcolor = INK_SOFT,
    xtickcolor      = INK_SOFT,
    ytickcolor      = INK_SOFT,
    ztickcolor      = INK_SOFT,
    xgridcolor      = grid_color,
    ygridcolor      = grid_color,
    zgridcolor      = grid_color,
    xspinecolor_1   = INK_SOFT,
    yspinecolor_1   = INK_SOFT,
    zspinecolor_1   = INK_SOFT,
    xspinecolor_2   = edge_color,
    yspinecolor_2   = edge_color,
    zspinecolor_2   = edge_color,
    xspinecolor_3   = edge_color,
    yspinecolor_3   = edge_color,
    zspinecolor_3   = edge_color,
    xypanelcolor    = PAGE_BG,
    yzpanelcolor    = PAGE_BG,
    xzpanelcolor    = PAGE_BG,
    backgroundcolor = PAGE_BG,
    aspect          = :data,
    viewmode        = :fit,
    perspectiveness = 0.4,
    elevation       = 0.22 * pi,
    azimuth         = -0.32 * pi,
)

lines!(ax, xs, ys, zs; color = ts, colormap = ANYPLOT_SEQ_MARKS, colorrange = (t_lo, t_hi), linewidth = 2.5)
start_mark = scatter!(ax, [xs[first_row]], [ys[first_row]], [zs[first_row]]; color = start_color, marker = :circle, markersize = 16, strokewidth = 0)
end_mark = scatter!(ax, [xs[last_row]], [ys[last_row]], [zs[last_row]]; color = end_color, marker = :rect, markersize = 16, strokewidth = 0)

Colorbar(
    fig[2, 1];
    vertical       = false,
    flipaxis       = false,
    width          = Relative(0.35),
    limits         = (t_lo, t_hi),
    ticks          = range(t_lo, t_hi; length = 4),
    colormap       = ANYPLOT_SEQ_MARKS,
    label          = TIME,
    labelsize      = 15,
    labelcolor     = INK,
    ticklabelsize  = 13,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

Legend(
    fig[3, 1],
    [start_mark, end_mark],
    ["Start", "End"];
    orientation     = :horizontal,
    labelsize       = 15,
    framevisible    = false,
    backgroundcolor = :transparent,
    labelcolor      = INK,
    tellwidth       = false,
    tellheight      = true,
)

rowgap!(fig.layout, 1, 4)
rowgap!(fig.layout, 2, 4)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
