# anyplot.ai
# box-grouped: Grouped Box Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Box layout, shared by boxplot! and the bracket position
const BOX_WIDTH     = 0.7
const BOX_GAP       = 0.3
const BOX_DODGE_GAP = 0.05

# Mirrors Makie's dodge formula so the bracket lines up with the dodged boxes
dodge_x(category, subgroup, n_sub) =
    category + BOX_WIDTH * (1 - BOX_GAP) * (
        ((1 - (n_sub - 1) * BOX_DODGE_GAP) / n_sub - 1) / 2 +
        (subgroup - 1) * ((1 - (n_sub - 1) * BOX_DODGE_GAP) / n_sub + BOX_DODGE_GAP)
    )

# Columns: set these to your table's column names
const DEPARTMENT = "Department"               # role: category
const LEVEL      = "Experience Level"         # role: subcategory
const SCORE      = "Performance Score (0-100)" # role: value

# Data: quarterly performance review scores by department and experience level
Random.seed!(42)
departments = ["Engineering", "Sales", "Marketing", "Support"]
levels = ["Junior", "Mid-Level", "Senior"]
baselines = [72.0, 68.0, 70.0, 65.0]
bonuses = [0.0, 7.0, 15.0]
n_per_group = 45

dept_col = String[]
level_col = String[]
scores = Float64[]
for (d, baseline) in zip(departments, baselines), (l, bonus) in zip(levels, bonuses)
    append!(scores, clamp.(baseline .+ bonus .+ randn(n_per_group) .* 7.0, 20.0, 100.0))
    append!(dept_col, fill(d, n_per_group))
    append!(level_col, fill(l, n_per_group))
end
df = DataFrame(DEPARTMENT => dept_col, LEVEL => level_col, SCORE => scores)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DEPARTMENT, LEVEL, SCORE])
cats = unique(rows[!, DEPARTMENT])
subs = unique(rows[!, LEVEL])
category_idx = [findfirst(==(c), cats) for c in rows[!, DEPARTMENT]]
subgroup_idx = [findfirst(==(s), subs) for s in rows[!, LEVEL]]
values = rows[!, SCORE]
sub_colors = IMPRINT_PALETTE[mod1.(1:length(subs), length(IMPRINT_PALETTE))]

# Focal point: the category with the widest gap between last and first subgroup medians
cell_median(ci, si) = median(values[(category_idx .== ci) .& (subgroup_idx .== si)])
gaps = [
    any((category_idx .== ci) .& (subgroup_idx .== 1)) && any((category_idx .== ci) .& (subgroup_idx .== length(subs))) ?
    cell_median(ci, length(subs)) - cell_median(ci, 1) : -Inf
    for ci in eachindex(cats)
]
standout = argmax(gaps)
bracket_y = maximum(values[category_idx .== standout]) + 4.0

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "box-grouped · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DEPARTMENT,
    ylabel            = SCORE,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticks            = (1:length(cats), cats),
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

boxplot!(
    ax, category_idx, values;
    dodge        = subgroup_idx,
    color        = sub_colors[subgroup_idx],
    width        = BOX_WIDTH,
    dodge_gap    = BOX_DODGE_GAP,
    gap          = BOX_GAP,
    strokecolor  = INK,
    strokewidth  = 1,
    mediancolor  = INK,
    whiskercolor = INK_SOFT,
    markersize   = 14,
    outlierstrokecolor = PAGE_BG,
    outlierstrokewidth = 0.75,
)

bracket!(
    ax,
    dodge_x(standout, 1, length(subs)), bracket_y, dodge_x(standout, length(subs), length(subs)), bracket_y;
    text        = "$(cats[standout]): $(subs[end]) +$(round(Int, gaps[standout])) vs $(subs[1])",
    offset      = 6,
    width       = 10,
    orientation = :up,
    color       = INK_SOFT,
    textcolor   = INK,
    fontsize    = 13,
)
ylims!(ax, minimum(values) - 5.0, maximum(values) + 16.0)

Legend(
    fig[1, 2], [PolyElement(color = c, strokecolor = :transparent) for c in sub_colors], subs, LEVEL;
    framevisible = false,
    labelcolor   = INK,
    titlecolor   = INK,
    labelsize    = 12,
    titlesize    = 12,
)
colsize!(fig.layout, 2, Relative(0.14))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
