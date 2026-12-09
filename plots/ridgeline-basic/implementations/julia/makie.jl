# anyplot.ai
# ridgeline-basic: Basic Ridgeline Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 87/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp, marks stops (colored shapes on the page); the 12 ridges
# form a seasonal cycle, so a gradient reads better here than 12 discrete hues.
IMPRINT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const MONTH = "Month"                   # role: group
const TEMP = "Temperature (°C)"         # role: value

# Data: replace this block with your own table, for example df = CSV.read("temps.csv", DataFrame)
Random.seed!(42)
# Daily mean temperatures for a temperate climate (approx. Berlin, DE). Jan gets
# a cold-snap minority and Jul a heat-spike minority, so shapes differ, not only shifts.
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
mean_temp = [1.6, 2.5, 6.1, 10.4, 14.6, 17.9, 19.8, 19.4, 14.9, 10.2, 5.5, 2.5]
std_temp = [4.0, 4.0, 3.7, 3.3, 3.0, 2.7, 2.5, 2.5, 2.8, 3.2, 3.6, 3.9]
n_obs = 250
n_bump = 40
daily_temps = map(1:12) do m
    bump = m in (1, 7) ? n_bump : 0
    main = randn(n_obs - bump) .* std_temp[m] .+ mean_temp[m]
    extra = m == 1 ? randn(bump) .* (std_temp[m] * 0.5) .+ (mean_temp[m] - 9.0) :
            randn(bump) .* (std_temp[m] * 0.5) .+ (mean_temp[m] + 7.5)
    vcat(main, extra)
end
df = DataFrame(
    MONTH => repeat(months; inner = n_obs),
    TEMP => reduce(vcat, daily_temps),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [MONTH, TEMP])
groups = unique(rows[!, MONTH])
samples = [rows[rows[!, MONTH] .== g, TEMP] for g in groups]
group_mean = mean.(samples)
x_lo = minimum(rows[!, TEMP]) - 3.0
x_hi = maximum(rows[!, TEMP]) + 3.0

# Baselines sit one step apart in density units, so a ridge peak (0.10-0.16)
# reaches roughly one to two baselines up and neighbouring ridges overlap.
ridge_step = 0.085
baselines = [(i - 1) * ridge_step for i in eachindex(groups)]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "ridgeline-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = TEMP,
    xlabelsize = 16,
    xlabelcolor = INK,
    xticklabelsize = 13,
    xticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    yticks = (baselines, groups),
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

# Colour keyed to each group's mean (min-max normalized), kept off the extreme
# ends of the ramp so the outline stays visible against every fill.
mean_norm = (group_mean .- minimum(group_mean)) ./ max(maximum(group_mean) - minimum(group_mean), eps())

# Back to front: nearer (lower) ridges cover the ones behind them
for i in length(groups):-1:1
    density!(
        ax, samples[i];
        offset = baselines[i],
        boundary = (x_lo, x_hi),
        npoints = 300,
        color = get(IMPRINT_SEQ_MARKS, 0.85 * mean_norm[i]),
        strokecolor = INK,
        strokewidth = 1.3,
    )
end

xlims!(ax, x_lo, x_hi)
ylims!(ax, -0.02, baselines[end] + 0.19)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
