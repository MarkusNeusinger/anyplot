# anyplot.ai
# heatmap-missingness: Missing Data Matrix (Nullity Matrix)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 87/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Printf
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: position 1 marks a present cell
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const PRESENT_FILL = IMPRINT_PALETTE[1]
# An empty cell is a faint ink tint, lighter than green on light and darker on dark
const MISSING_FILL = weighted_color_mean(0.14, RGB(INK), RGB(PAGE_BG))

# Columns: set these to your table's column names
const PART = "Part (inspection order)"  # role: record
const VARIABLES = [                     # role: variable_
    "Cycle time (s)",
    "Spindle speed (rpm)",
    "Spindle temp (°C)",
    "Vibration (mm/s)",
    "Coolant pressure (bar)",
    "Feed rate (mm/min)",
    "Tool wear (µm)",
    "Bore diameter (mm)",
    "Defects (count)",
    "Operator",
]

# Data: replace this block with your own table, for example df = CSV.read("inspection_log.csv", DataFrame)
Random.seed!(42)
n_parts = 200
outage = 121:138  # the sensor gateway of the machining cell dropped out for these parts
dropout(values, share) = Union{Missing, eltype(values)}[rand() < share ? missing : v for v in values]

spindle_temp = dropout(round.(38 .+ 2.5 .* randn(n_parts); digits = 1), 0.03)
vibration = dropout(round.(2.1 .+ 0.4 .* randn(n_parts); digits = 2), 0.04)
coolant = dropout(round.(6.0 .+ 0.3 .* randn(n_parts); digits = 2), 0.02)
feed_rate = dropout(round.(850 .+ 40 .* randn(n_parts)), 0.03)
for sensor in (spindle_temp, vibration, coolant, feed_rate)
    sensor[outage] .= missing
end

df = DataFrame(
    PART => 1:n_parts,
    VARIABLES[1] => round.(42 .+ 1.5 .* randn(n_parts); digits = 1),
    VARIABLES[2] => dropout(round.(12000 .+ 150 .* randn(n_parts)), 0.02),
    VARIABLES[3] => spindle_temp,
    VARIABLES[4] => vibration,
    VARIABLES[5] => coolant,
    VARIABLES[6] => feed_rate,
    VARIABLES[7] => dropout(round.(cumsum(0.6 .+ 0.2 .* rand(n_parts)); digits = 1), 0.12),
    VARIABLES[8] => dropout(round.(25.0 .+ 0.008 .* randn(n_parts); digits = 3), 0.06),
    VARIABLES[9] => dropout(rand([0, 0, 0, 0, 0, 0, 1, 1, 2], n_parts), 0.05),
    VARIABLES[10] => dropout(rand(["OP-14", "OP-22", "OP-31"], n_parts), 0.08),
)

# Plot: reads only df and the constants above
n_rows = nrow(df)
n_vars = length(VARIABLES)
presence = Float64[!ismissing(df[r, v]) for v in VARIABLES, r in 1:n_rows]  # 1 = present, 0 = missing
share_present = vec(sum(presence; dims = 2)) ./ n_rows
present_per_row = vec(sum(presence; dims = 1))
share_labels = [@sprintf("%.1f%%", 100 * s) for s in share_present]

row_ticks = filter(t -> 1 <= t <= n_rows && isinteger(t), Makie.get_tickvalues(WilkinsonTicks(9; k_min = 6), 0.0, Float64(n_rows)))
row_ticks = unique(vcat(1.0, row_ticks))
row_tick_labels = string.(df[Int.(row_ticks), PART])

grid_color = RGBAf(INK.r, INK.g, INK.b, 0.15)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    xlabel = "",
    ylabel = PART,
    xticks = (1:n_vars, VARIABLES),
    yticks = (row_ticks, row_tick_labels),
    xticklabelrotation = π / 6,
    xticklabelalign = (:right, :center),
    yreversed = true,
    backgroundcolor = PAGE_BG,
    ylabelcolor = INK,
    ylabelsize = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK,
    yticklabelcolor = INK_SOFT,
    xticksvisible = false,
    ytickcolor = INK_SOFT,
    leftspinevisible = false,
    rightspinevisible = false,
    topspinevisible = false,
    bottomspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
)

heatmap!(
    ax, 1:n_vars, 1:n_rows, presence;
    colormap = cgrad([MISSING_FILL, PRESENT_FILL], 2; categorical = true),
    colorrange = (0, 1),
)
# A page-coloured gap between neighbouring variables
vlines!(ax, (1:(n_vars - 1)) .+ 0.5; color = PAGE_BG, linewidth = 5)
xlims!(ax, 0.5, n_vars + 0.5)
ylims!(ax, n_rows + 0.5, 0.5)

# Share of present values on top of every column
ax_share = Axis(
    fig[1, 1];
    title = "heatmap-missingness · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    titlegap = 14,
    xaxisposition = :top,
    xticks = (1:n_vars, share_labels),
    xticklabelsize = 13,
    xticklabelcolor = INK,
    xticksvisible = false,
    backgroundcolor = :transparent,
    leftspinevisible = false,
    rightspinevisible = false,
    topspinevisible = false,
    bottomspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
    yticksvisible = false,
    yticklabelsvisible = false,
)
linkxaxes!(ax, ax_share)
hidespines!(ax_share)

# Sparkline: how many variables each record has
ax_spark = Axis(
    fig[1, 2];
    width = 120,
    xlabel = "Variables\npresent",
    xticks = [0, n_vars],
    yreversed = true,
    backgroundcolor = PAGE_BG,
    xlabelcolor = INK,
    xlabelsize = 13,
    xticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    yticksvisible = false,
    yticklabelsvisible = false,
    leftspinevisible = false,
    rightspinevisible = false,
    topspinevisible = false,
    bottomspinecolor = INK_SOFT,
    xgridcolor = grid_color,
    ygridvisible = false,
)
lines!(ax_spark, present_per_row, 1:n_rows; color = PRESENT_FILL, linewidth = 1.5)
linkyaxes!(ax, ax_spark)
xlims!(ax_spark, 0, n_vars + 0.3)

Legend(
    fig[1, 3],
    [PolyElement(color = PRESENT_FILL, strokecolor = INK_SOFT, strokewidth = 1),
     PolyElement(color = MISSING_FILL, strokecolor = INK_SOFT, strokewidth = 1)],
    ["Present", "Missing"],
    "Cell";
    tellheight = false,
    valign = :top,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    titlecolor = INK,
    labelsize = 13,
    titlesize = 14,
    patchsize = (22, 22),
)
colgap!(fig.layout, 1, 18)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
