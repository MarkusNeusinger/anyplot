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

# Constants: classic Lorenz system parameters and one Runge-Kutta 4 step
SIGMA, RHO, BETA = 10.0, 28.0, 8.0 / 3.0

lorenz(x, y, z) = (SIGMA * (y - x), x * (RHO - z) - y, x * y - BETA * z)

function rk4_step(x, y, z, dt)
    k1 = lorenz(x, y, z)
    k2 = lorenz(x + 0.5dt * k1[1], y + 0.5dt * k1[2], z + 0.5dt * k1[3])
    k3 = lorenz(x + 0.5dt * k2[1], y + 0.5dt * k2[2], z + 0.5dt * k2[3])
    k4 = lorenz(x + dt * k3[1], y + dt * k3[2], z + dt * k3[3])
    return (
        x + dt / 6 * (k1[1] + 2k2[1] + 2k3[1] + k4[1]),
        y + dt / 6 * (k1[2] + 2k2[2] + 2k3[2] + k4[2]),
        z + dt / 6 * (k1[3] + 2k2[3] + 2k3[3] + k4[3]),
    )
end

# Columns: set these to your table's column names
const TIME = "Time"                                  # role: color
const X = "X (convection rate)"                      # role: x
const Y = "Y (horizontal temperature difference)"    # role: y
const Z = "Z (vertical temperature deviation)"       # role: z
const X_PERT = "X, perturbed run"                    # role: extra
const Y_PERT = "Y, perturbed run"                    # role: extra
const Z_PERT = "Z, perturbed run"                    # role: extra

# Data: replace this block with your own table, for example df = CSV.read("trajectory.csv", DataFrame)
# Two Lorenz runs whose starting points differ by 0.001 in x: they stay together,
# then fork apart (the butterfly effect).
n_steps = 2000
dt = 0.014
state = (0.1, 0.0, 0.0)
state_pert = (0.1 + 1.0e-3, 0.0, 0.0)
path = Vector{NTuple{3, Float64}}(undef, n_steps)
path_pert = Vector{NTuple{3, Float64}}(undef, n_steps)
for i in 1:n_steps
    path[i] = state
    path_pert[i] = state_pert
    global state = rk4_step(state..., dt)
    global state_pert = rk4_step(state_pert..., dt)
end
df = DataFrame(
    TIME => (0:(n_steps - 1)) .* dt,
    X => first.(path), Y => getindex.(path, 2), Z => last.(path),
    X_PERT => first.(path_pert), Y_PERT => getindex.(path_pert, 2), Z_PERT => last.(path_pert),
)

# Plot: reads only df and the constants above
n_rows = nrow(df)
separation = sqrt.((df[!, X] .- df[!, X_PERT]) .^ 2 .+ (df[!, Y] .- df[!, Y_PERT]) .^ 2 .+ (df[!, Z] .- df[!, Z_PERT]) .^ 2)
fork_idx = something(findfirst(>(2.0), coalesce.(separation, 0.0)), max(1, n_rows ÷ 2))
perturbation = df[1, X_PERT] - df[1, X]
tail = fork_idx:n_rows

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

grid_color = RGBAf(INK.r, INK.g, INK.b, 0.15)
ax = Axis3(
    fig[1, 1];
    title           = "line-3d-trajectory · julia · makie · anyplot.ai",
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
    xspinecolor_2   = INK_SOFT,
    yspinecolor_2   = INK_SOFT,
    zspinecolor_2   = INK_SOFT,
    xspinecolor_3   = INK_SOFT,
    yspinecolor_3   = INK_SOFT,
    zspinecolor_3   = INK_SOFT,
    xypanelcolor    = PAGE_BG,
    yzpanelcolor    = PAGE_BG,
    xzpanelcolor    = PAGE_BG,
    backgroundcolor = PAGE_BG,
    aspect          = :data,
    perspectiveness = 0.4,
    elevation       = 0.22 * pi,
    azimuth         = -0.32 * pi,
)

lines!(ax, coalesce.(df[!, X], NaN), coalesce.(df[!, Y], NaN), coalesce.(df[!, Z], NaN); color = coalesce.(df[!, TIME], NaN), colormap = ANYPLOT_SEQ_MARKS, linewidth = 2.5)
scatter!(ax, [df[1, X]], [df[1, Y]], [df[1, Z]]; color = IMPRINT_PALETTE[1], markersize = 16, strokewidth = 0)

# Only the diverged tail of the perturbed run is drawn, so the fork is the focal point
pert_line = lines!(
    ax, coalesce.(df[tail, X_PERT], NaN), coalesce.(df[tail, Y_PERT], NaN), coalesce.(df[tail, Z_PERT], NaN);
    color = IMPRINT_PALETTE[2], linewidth = 3.0, linestyle = :dash,
)
scatter!(ax, [df[fork_idx, X_PERT]], [df[fork_idx, Y_PERT]], [df[fork_idx, Z_PERT]]; color = IMPRINT_PALETTE[2], markersize = 14, strokewidth = 0)

Colorbar(
    fig[2, 1];
    vertical       = false,
    flipaxis       = false,
    width          = Relative(0.35),
    limits         = extrema(skipmissing(df[!, TIME])),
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
    [pert_line],
    ["Diverged path from a perturbed initial condition (Δx₀ = $(round(perturbation; digits = 3)))"];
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
