# anyplot.ai
# ridgeline-basic: Basic Ridgeline Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-25

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens ------------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette (canonical order)
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Imprint sequential ramp for marks (the 12 ridges form a seasonal cycle, so a
# gradient keyed to each group's mean reads better than 12 discrete hues)
IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const MONTH = "Month"                    # role: group
const TEMPERATURE = "Temperature (°C)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("temperatures.csv", DataFrame)
Random.seed!(42)
# Daily mean temperature normals for a temperate climate (approx. Berlin, DE)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
mean_temp = [1.6, 2.5, 6.1, 10.4, 14.6, 17.9, 19.8, 19.4, 14.9, 10.2, 5.5, 2.5]
std_temp = [4.0, 4.0, 3.7, 3.3, 3.0, 2.7, 2.5, 2.5, 2.8, 3.2, 3.6, 3.9]
n_obs = 250
n_bump = 40
daily_temps = Vector{Vector{Float64}}(undef, 12)
for m in 1:12
    main = randn(n_obs - (m in (1, 7) ? n_bump : 0)) .* std_temp[m] .+ mean_temp[m]
    if m == 1
        # cold-snap minority component
        cold_snap = randn(n_bump) .* (std_temp[m] * 0.5) .+ (mean_temp[m] - 9.0)
        daily_temps[m] = vcat(main, cold_snap)
    elseif m == 7
        # heat-spike minority component
        heat_spike = randn(n_bump) .* (std_temp[m] * 0.5) .+ (mean_temp[m] + 7.5)
        daily_temps[m] = vcat(main, heat_spike)
    else
        daily_temps[m] = main
    end
end
df = DataFrame(
    MONTH => reduce(vcat, [fill(month_names[m], length(daily_temps[m])) for m in 1:12]),
    TEMPERATURE => reduce(vcat, daily_temps),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [MONTH, TEMPERATURE])
months = unique(rows[!, MONTH])
n_groups = length(months)
samples = [Float64.(rows[rows[!, MONTH] .== g, TEMPERATURE]) for g in months]

# Shared temperature grid for the kernel density estimate
grid_min = minimum(rows[!, TEMPERATURE]) - 3.0
grid_max = maximum(rows[!, TEMPERATURE]) + 3.0
temp_grid = range(grid_min, grid_max; length = 300)

# Gaussian KDE per group (Silverman bandwidth), each normalized to a shared
# ridge height so the vertical overlap stays consistent across all ridges
ridge_step = 1.0
ridge_height = 2.3
baselines = [(m - 1) * ridge_step for m in 1:n_groups]
ridge_curves = Vector{Vector{Float64}}(undef, n_groups)
for m in 1:n_groups
    data = samples[m]
    bandwidth = 1.06 * std(data) * length(data)^(-1 / 5)
    density = [sum(exp.(-0.5 .* ((t .- data) ./ bandwidth) .^ 2)) for t in temp_grid]
    density ./= (length(data) * bandwidth * sqrt(2π))
    ridge_curves[m] = density ./ maximum(density) .* ridge_height .+ baselines[m]
end

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "ridgeline-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = TEMPERATURE,
    xlabelsize = 16,
    xlabelcolor = INK,
    xticklabelsize = 13,
    xticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    yticks = (baselines, months),
    yticklabelsize = 13,
    yticklabelcolor = INK_SOFT,
    yticksvisible = false,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible = false,
)

# Color keyed to each group's mean (min-max normalized), not its position, so
# the gradient reinforces the warm/cold story instead of re-encoding the order
# the Y-axis already shows.
group_mean = mean.(samples)
mean_norm = (group_mean .- minimum(group_mean)) ./ (maximum(group_mean) - minimum(group_mean))

# Drawn back to front so nearer ridges occlude farther ones
for m in n_groups:-1:1
    band!(ax, temp_grid, fill(baselines[m], length(temp_grid)), ridge_curves[m];
          color = get(IMPRINT_SEQ, mean_norm[m]))
    lines!(ax, temp_grid, ridge_curves[m]; color = INK, linewidth = 1.3)
end

ylims!(ax, -0.5, baselines[end] + ridge_height + 0.4)
xlims!(ax, grid_min, grid_max)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
