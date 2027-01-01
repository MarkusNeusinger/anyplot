# anyplot.ai
# phase-diagram: Phase Diagram (State Space Plot)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Continuous data (elapsed time on a line): Imprint sequential ramp, marks stops
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const THETA = "Angular Displacement θ (rad)"        # role: x
const OMEGA = "Angular Velocity dθ/dt (rad/s)"      # role: dx_dt
const TIME  = "Time (s)"                            # role: t

# Data: replace this block with your own table, for example df = CSV.read("trajectory.csv", DataFrame)
Random.seed!(42)
# Damped pendulum, RK4: theta'' + damping * theta' + (gravity / arm_length) * sin(theta) = 0
gravity = 9.81
arm_length = 1.0
damping = 0.4
dt = 0.01
n_steps = 2000

theta = zeros(n_steps + 1)
omega = zeros(n_steps + 1)
elapsed = zeros(n_steps + 1)
theta[1] = 2.2
omega[1] = 0.0

for i in 1:n_steps
    th = theta[i]
    om = omega[i]

    k1_theta = om
    k1_omega = -damping * om - (gravity / arm_length) * sin(th)

    k2_theta = om + 0.5 * dt * k1_omega
    k2_omega = -damping * (om + 0.5 * dt * k1_omega) -
               (gravity / arm_length) * sin(th + 0.5 * dt * k1_theta)

    k3_theta = om + 0.5 * dt * k2_omega
    k3_omega = -damping * (om + 0.5 * dt * k2_omega) -
               (gravity / arm_length) * sin(th + 0.5 * dt * k2_theta)

    k4_theta = om + dt * k3_omega
    k4_omega = -damping * (om + dt * k3_omega) -
               (gravity / arm_length) * sin(th + dt * k3_theta)

    theta[i + 1] = th + dt / 6 * (k1_theta + 2 * k2_theta + 2 * k3_theta + k4_theta)
    omega[i + 1] = om + dt / 6 * (k1_omega + 2 * k2_omega + 2 * k3_omega + k4_omega)
    elapsed[i + 1] = elapsed[i] + dt
end

df = DataFrame(THETA => theta, OMEGA => omega, TIME => elapsed)

# Plot: reads only df and the constants above
title_text = "Damped Pendulum · phase-diagram · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_text,
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = THETA,
    ylabel            = OMEGA,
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
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

time_values = collect(skipmissing(df[!, TIME]))
time_range = (minimum(time_values), maximum(time_values))

lines!(
    ax, coalesce.(df[!, THETA], NaN), coalesce.(df[!, OMEGA], NaN);
    color = coalesce.(df[!, TIME], NaN), colormap = ANYPLOT_SEQ_MARKS, colorrange = time_range, linewidth = 3.5,
    linecap = :round, joinstyle = :round,
)

scatter!(
    ax, [0.0], [0.0];
    marker = :star5, markersize = 30, color = INK, strokewidth = 0,
    label = "Equilibrium (stable fixed point)",
)

Colorbar(
    fig[1, 2];
    colormap       = ANYPLOT_SEQ_MARKS,
    limits         = time_range,
    ticks          = 0:5:20,
    label         = TIME,
    labelcolor     = INK,
    labelsize      = 14,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    width          = 18,
)

axislegend(
    ax;
    position        = :rt,
    backgroundcolor = ELEVATED_BG,
    framevisible    = false,
    labelcolor      = INK,
    labelsize       = 12,
)

# --- Save ---------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
