# anyplot.ai
# line-lorenz: Lorenz Curve with Gini Coefficient
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 85/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Printf
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per town in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const EQUALITY_LABEL_AT = 0.47  # where the diagonal's name sits along the 0 to 1 share axes

# Columns: set these to your table's column names
const TOWN = "Town"                                            # role: group
const HOUSEHOLD_SHARE = "Cumulative share of households"       # role: population_share
const FLOOR_SHARE = "Cumulative share of residential floor area"  # role: income_share

# Data: replace this block with your own table, for example df = CSV.read("floor_area.csv", DataFrame)
Random.seed!(42)
towns = ["Marlow Bay", "Kestrel Hill", "Oran Vale"]
spread = [0.35, 0.6, 0.9]  # log-normal spread of dwelling floor area per household
households = 60
floor_areas = [sort(exp.(log(85.0) .+ sigma .* randn(households))) for sigma in spread]  # m² per household, smallest first
df = reduce(vcat, [
    DataFrame(
        TOWN => town,
        HOUSEHOLD_SHARE => (0:households) ./ households,
        FLOOR_SHARE => [0.0; cumsum(area) ./ sum(area)],
    ) for (town, area) in zip(towns, floor_areas)
])

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [TOWN, HOUSEHOLD_SHARE, FLOOR_SHARE]), [TOWN, HOUSEHOLD_SHARE])
groups = unique(dropmissing(df, TOWN)[!, TOWN])
percent_ticks = (0:0.2:1, ["$(round(Int, 100 * t)) %" for t in 0:0.2:1])

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG, figure_padding = (20, 40, 20, 20))

ax = Axis(
    fig[1, 1];
    title = "line-lorenz · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    titlegap = 14,
    xlabel = HOUSEHOLD_SHARE * " (smallest dwelling first)",
    ylabel = FLOOR_SHARE,
    xlabelsize = 16,
    ylabelsize = 16,
    xticklabelsize = 14,
    yticklabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xticks = percent_ticks,
    yticks = percent_ticks,
    xticksvisible = false,
    yticksvisible = false,
    aspect = 1,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
)
limits!(ax, 0, 1, 0, 1)

# Line of equality
equality = lines!(ax, [0, 1], [0, 1]; color = INK, linewidth = 2.5, linestyle = :dash)
text!(ax, EQUALITY_LABEL_AT, EQUALITY_LABEL_AT; text = "Line of equality", rotation = π / 4, align = (:center, :bottom),
    offset = (-10, 10), fontsize = 16, color = INK_SOFT)

# Gini per town from the trapezoidal rule: G = 1 − 2 × area under the curve
curves = [rows[rows[!, TOWN] .== town, :] for town in groups]
ginis = map(curves) do curve
    p, share = curve[!, HOUSEHOLD_SHARE], curve[!, FLOOR_SHARE]
    1 - 2 * sum((p[2:end] .- p[1:end-1]) .* (share[2:end] .+ share[1:end-1]) ./ 2)
end

# Gaps shaded widest first, so each narrower gap keeps its own tint on top; curves drawn last
for i in sortperm(ginis; rev = true)
    p = curves[i][!, HOUSEHOLD_SHARE]
    band!(ax, p, curves[i][!, FLOOR_SHARE], p; color = (IMPRINT_PALETTE[i], 0.14))
end
legend_entries = Any[]
legend_labels = String[]
for (i, town) in enumerate(groups)
    color = IMPRINT_PALETTE[i]
    lines!(ax, curves[i][!, HOUSEHOLD_SHARE], curves[i][!, FLOOR_SHARE]; color = color, linewidth = 3.5)
    push!(legend_entries, [PolyElement(color = (color, 0.14)), LineElement(color = color, linewidth = 3.5)])
    push!(legend_labels, @sprintf("%s · Gini %.2f", town, ginis[i]))
end
push!(legend_entries, LineElement(color = INK, linewidth = 2.5, linestyle = :dash))
push!(legend_labels, "Line of equality")

axislegend(ax, legend_entries, legend_labels, TOWN;
    position = :lt, margin = (24, 24, 24, 24), padding = (16, 16, 12, 12),
    labelsize = 15, titlesize = 16, titlecolor = INK, labelcolor = INK_SOFT,
    backgroundcolor = ELEVATED_BG, framevisible = true,
    framecolor = RGBAf(INK.r, INK.g, INK.b, 0.15), patchsize = (36, 22), rowgap = 6)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
