# anyplot.ai
# bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 89/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per component in stacking order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const CLUSTER_GAP = 0.9  # empty space between clusters, in stack widths

# Columns: set these to your table's column names
const REGION = "Farming region"           # role: category
const SEASON = "Harvest season"           # role: group
const CROP = "Crop"                       # role: component
const HARVEST = "Harvest (thousand t)"    # role: value

# Data: replace this block with your own table, for example df = CSV.read("harvest.csv", DataFrame)
Random.seed!(42)
regions = ["Northern Plains", "River Delta", "Upland Valleys", "Coastal Belt"]
seasons = ["2022", "2023", "2024"]
crops = ["Wheat", "Barley", "Maize", "Rapeseed", "Potatoes"]
base = [
    420 180 260 95 140;   # Northern Plains
    210 90 380 60 220;    # River Delta
    150 230 0 40 175;     # Upland Valleys: too cool for grain maize
    260 120 190 130 90;   # Coastal Belt
]
season_factor = [0.92, 1.05, 0.98]
rows = [
    (r, s, c, round(base[i, k] * season_factor[j] * (1 + 0.06 * randn())))
    for (i, r) in enumerate(regions) for (j, s) in enumerate(seasons) for (k, c) in enumerate(crops)
]
df = DataFrame(
    REGION => getindex.(rows, 1),
    SEASON => getindex.(rows, 2),
    CROP => getindex.(rows, 3),
    HARVEST => getindex.(rows, 4),
)

# Plot: reads only df and the constants above
labelled = dropmissing(df, [REGION, SEASON, CROP])
categories = unique(labelled[!, REGION])
groups = unique(labelled[!, SEASON])
components = unique(labelled[!, CROP])
n_groups = length(groups)
cluster_step = n_groups + CLUSTER_GAP

# x position of every stack: groups side by side, a wider gap between clusters
stack_x(c, g) = (c - 1) * cluster_step + g

drawn = filter(r -> !ismissing(r[HARVEST]) && r[HARVEST] > 0, labelled)
cat_idx = [findfirst(==(v), categories) for v in drawn[!, REGION]]
grp_idx = [findfirst(==(v), groups) for v in drawn[!, SEASON]]
comp_idx = [findfirst(==(v), components) for v in drawn[!, CROP]]
xs = stack_x.(cat_idx, grp_idx)

totals = combine(groupby(drawn, [REGION, SEASON]; sort = false), HARVEST => sum => :total)
total_x = stack_x.(
    [findfirst(==(v), categories) for v in totals[!, REGION]],
    [findfirst(==(v), groups) for v in totals[!, SEASON]],
)
top = maximum(totals.total)

stack_positions = [stack_x(c, g) for c in eachindex(categories) for g in eachindex(groups)]
stack_labels = [String(g) for _ in categories for g in groups]
cluster_centers = [stack_x(c, (n_groups + 1) / 2) for c in eachindex(categories)]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "bar-stacked-grouped · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    ylabel = HARVEST,
    ylabelsize = 14,
    ylabelcolor = INK,
    xticks = (stack_positions, stack_labels),
    yticks = WilkinsonTicks(7; k_min = 5),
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
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
)

barplot!(
    ax, xs, drawn[!, HARVEST];
    stack = comp_idx,
    color = IMPRINT_PALETTE[mod1.(comp_idx, length(IMPRINT_PALETTE))],
    width = 0.92,
    gap = 0,
    strokecolor = PAGE_BG,
    strokewidth = 1,
)

text!(
    ax, total_x, totals.total;
    text = string.(round.(Int, totals.total)),
    align = (:center, :bottom),
    offset = (0, 4),
    fontsize = 11,
    color = INK_SOFT,
)

xlims!(ax, stack_x(1, 0.5) - CLUSTER_GAP / 2, stack_x(length(categories), n_groups + 0.5) + CLUSTER_GAP / 2)
ylims!(ax, 0, top * 1.08)

# Second axis tier: one category label centred under each cluster
tier = Axis(
    fig[2, 1];
    height = 4,
    xlabel = REGION,
    xlabelsize = 14,
    xlabelcolor = INK,
    xticks = (cluster_centers, String.(categories)),
    xticklabelsize = 14,
    xticklabelfont = :bold,
    xticklabelcolor = INK,
    xticksvisible = false,
    backgroundcolor = PAGE_BG,
    leftspinevisible = false,
    rightspinevisible = false,
    topspinevisible = false,
    bottomspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
    yticksvisible = false,
    yticklabelsvisible = false,
)
linkxaxes!(ax, tier)
rowgap!(fig.layout, 1, 0)

Legend(
    fig[1, 2],
    reverse([PolyElement(color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor = PAGE_BG, strokewidth = 1) for i in eachindex(components)]),
    reverse(String.(components)),
    CROP;
    titlesize = 14,
    titlecolor = INK,
    labelsize = 13,
    labelcolor = INK,
    backgroundcolor = ELEVATED_BG,
    framecolor = RGBAf(INK.r, INK.g, INK.b, 0.2),
    patchsize = (22, 22),
    rowgap = 6,
    tellheight = false,
    valign = :top,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
