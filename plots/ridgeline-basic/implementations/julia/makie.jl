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
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for marks (colored lines and bars on the page), with
# its own stops per theme. The 12 ridges form a seasonal cycle, so a gradient
# keyed to the monthly mean reads better than 12 discrete hues.
const IMPRINT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const MONTH = "Month"                   # role: group
const TEMPERATURE = "Temperature (°C)"  # role: value

# Data
# Daily mean temperature normals for a temperate climate (approx. Berlin, DE)
Random.seed!(42)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
mean_temp = [1.6, 2.5, 6.1, 10.4, 14.6, 17.9, 19.8, 19.4, 14.9, 10.2, 5.5, 2.5]
std_temp = [4.0, 4.0, 3.7, 3.3, 3.0, 2.7, 2.5, 2.5, 2.8, 3.2, 3.6, 3.9]
n_obs = 250
n_bump = 40

# Most months are a single symmetric Gaussian; Jan and Jul get an extra
# minority component (a cold-snap / heat-spike bump) so the ridgeline also
# shows shape differences, not just shift and spread differences.
daily_temps = Vector{Vector{Float64}}(undef, 12)
for m in 1:12
    main = randn(n_obs - (m in (1, 7) ? n_bump : 0)) .* std_temp[m] .+ mean_temp[m]
    if m == 1
        daily_temps[m] = vcat(main, randn(n_bump) .* (std_temp[m] * 0.5) .+ (mean_temp[m] - 9.0))
    elseif m == 7
        daily_temps[m] = vcat(main, randn(n_bump) .* (std_temp[m] * 0.5) .+ (mean_temp[m] + 7.5))
    else
        daily_temps[m] = main
    end
end

df = DataFrame(
    MONTH => reduce(vcat, [fill(months[m], length(daily_temps[m])) for m in 1:12]),
    TEMPERATURE => reduce(vcat, daily_temps),
)

# Plot
rows = dropmissing(df, [MONTH, TEMPERATURE])
groups = unique(rows[!, MONTH])
values_by_group = [rows[rows[!, MONTH] .== g, TEMPERATURE] for g in groups]
group_means = mean.(values_by_group)

# Even baselines; the step is half the tallest density peak (a Gaussian of the
# narrowest group), so each ridge rises about twice the spacing and overlaps
# its neighbour.
ridge_step = 0.5 / (sqrt(2π) * minimum(std.(values_by_group)))
baselines = [(i - 1) * ridge_step for i in eachindex(groups)]

# Colour keyed to the group's mean temperature, so the gradient reinforces the
# warm/cold story instead of re-encoding the order the y axis already shows.
mean_norm = (group_means .- minimum(group_means)) ./ (maximum(group_means) - minimum(group_means))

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

# Back to front: nearer ridges cover the lower slopes of the ridges behind
# them. A page-coloured crest line separates each ridge from the one behind it
# on every fill of the ramp, dark or light.
for i in length(groups):-1:1
    density!(ax, values_by_group[i]; offset = baselines[i],
             color = get(IMPRINT_SEQ_MARKS, mean_norm[i]),
             strokecolor = PAGE_BG, strokewidth = 1.6)
end

xlims!(ax, minimum(rows[!, TEMPERATURE]) - 3, maximum(rows[!, TEMPERATURE]) + 3)
ylims!(ax, -0.5 * ridge_step, baselines[end] + 2.2 * ridge_step)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
