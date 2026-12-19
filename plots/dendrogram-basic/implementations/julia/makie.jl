# anyplot.ai
# dendrogram-basic: Basic Dendrogram
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-17

using CairoMakie
using Colors
using DataFrames
using RDatasets
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const LABEL    = "Sample"            # role: labels
const FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"] # role: feature_

# Data: replace this block with your own table, for example df = CSV.read("samples.csv", DataFrame)
iris_data = dataset("datasets", "iris")
picked = vcat([first(g, 5) for g in groupby(iris_data, :Species)]...)
species = string.(picked.Species)
df = DataFrame(
    LABEL => [uppercasefirst(first(s, 2)) * string(count(==(s), species[1:i])) for (i, s) in enumerate(species)],
    [f => Float64.(picked[!, col]) for (f, col) in zip(FEATURES, [:SepalLength, :SepalWidth, :PetalLength, :PetalWidth])]...,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, FEATURES)
raw = Matrix{Float64}(rows[!, FEATURES])
# z-scores, so no single unit dominates the distances
col_sd = [std(raw[:, j]) for j in axes(raw, 2)]
features = (raw .- mean(raw; dims = 1)) ./ replace(col_sd, 0.0 => 1.0)'
leaf_labels = string.(rows[!, LABEL])
n = size(features, 1)

# Pairwise Euclidean distances
D = [sqrt(sum((features[i, :] .- features[j, :]).^2)) for i in 1:n, j in 1:n]

# Complete-linkage agglomerative clustering
members = [[i] for i in 1:n]
active  = collect(1:n)
merges  = Tuple{Int,Int,Float64}[]

while length(active) > 1
    best_d, best_ai, best_bi = Inf, 1, 2
    for ai in 1:length(active), bi in (ai + 1):length(active)
        d = maximum(D[p, q] for p in members[active[ai]] for q in members[active[bi]])
        d < best_d && ((best_d, best_ai, best_bi) = (d, ai, bi))
    end
    ca, cb = active[best_ai], active[best_bi]
    push!(merges, (ca, cb, best_d))
    push!(members, vcat(members[ca], members[cb]))
    deleteat!(active, sort([best_ai, best_bi]))
    push!(active, length(members))
end

n_merges = length(merges)

# Build children map and DFS leaf order
node_children = Dict{Int,Tuple{Int,Int}}(n + i => (ca, cb) for (i, (ca, cb, _)) in enumerate(merges))

stack      = [n + n_merges]
leaf_order = Int[]
while !isempty(stack)
    node = pop!(stack)
    if node <= n
        push!(leaf_order, node)
    else
        ca, cb = node_children[node]
        push!(stack, cb)
        push!(stack, ca)
    end
end

# Node x-positions (leaves at integer positions 1..n; internals at midpoints)
node_x = zeros(n + n_merges)
for (pos, leaf_id) in enumerate(leaf_order)
    node_x[leaf_id] = Float64(pos)
end
for (i, (ca, cb, _)) in enumerate(merges)
    node_x[n + i] = (node_x[ca] + node_x[cb]) / 2
end

# Node y-positions (merge height; leaves at 0)
node_y = zeros(n + n_merges)
for (i, (_, _, h)) in enumerate(merges)
    node_y[n + i] = h
end

# Branch colours: clusters below a cut height (no cut line drawn); links above stay neutral
n_clusters = min(3, n)
heights = sort([h for (_, _, h) in merges])
cut = n_clusters < n ? (heights[end - n_clusters + 1] + heights[end - n_clusters + 2]) / 2 : 0.0
parent = Dict{Int,Int}(c => p for (p, (ca, cb)) in node_children for c in (ca, cb))
node_group = zeros(Int, n + n_merges)
for node in (n + n_merges):-1:1
    if haskey(parent, node) && node_group[parent[node]] > 0
        node_group[node] = node_group[parent[node]]
    elseif node_y[node] <= cut
        node_group[node] = node
    end
end
group_ids = unique(filter(>(0), node_group))
n_groups = length(group_ids)
# Number clusters from left to right
first_pos = Dict(g => minimum(node_x[l] for l in 1:n if node_group[l] == g) for g in group_ids)
group_rank = Dict(g => r for (r, g) in enumerate(sort(group_ids; by = g -> first_pos[g])))
node_colors = [g == 0 ? INK_SOFT : IMPRINT_PALETTE[group_rank[g]] for g in node_group]

ordered_labels = [leaf_labels[leaf_order[pos]] for pos in 1:n]
max_height     = maximum(h for (_, _, h) in merges)

# Figure
title_str = "Iris Clustering · dendrogram-basic · julia · makie · anyplot.ai"
n_title   = length(title_str)
title_fs  = n_title > 67 ? round(Int, 20 * 67 / n_title) : 20

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_fs,
    titlecolor         = INK,
    xlabel             = LABEL,
    ylabel             = "Distance (complete linkage, z-scored features)",
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticks             = (collect(1:n), ordered_labels),
    xticklabelsize     = 13,
    yticklabelsize     = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
)

# Dendrogram branches
for (i, (ca, cb, h)) in enumerate(merges)
    xa, ya = node_x[ca], node_y[ca]
    xb, yb = node_x[cb], node_y[cb]
    lines!(ax, [xa, xa], [ya, h]; color = node_colors[ca], linewidth = 2.2)
    lines!(ax, [xb, xb], [yb, h]; color = node_colors[cb], linewidth = 2.2)
    lines!(ax, [xa, xb], [h, h]; color = node_colors[n + i], linewidth = 2.2)
end

# Leaf node markers — scatter! composing with lines! showcases Makie's geom layering
leaf_x      = [node_x[leaf_order[pos]] for pos in 1:n]
leaf_colors = [node_colors[leaf_order[pos]] for pos in 1:n]
scatter!(ax, leaf_x, zeros(n); color = leaf_colors, markersize = 12, strokewidth = 0)

# Internal merge node markers
merge_x      = [node_x[n + i] for i in 1:n_merges]
merge_y      = [h for (_, _, h) in merges]
merge_colors = [node_colors[n + i] for i in 1:n_merges]
scatter!(ax, merge_x, merge_y; color = merge_colors, markersize = 9, strokewidth = 0)

xlims!(ax, 0.0, Float64(n) + 1.0)
ylims!(ax, 0.0, max_height * 1.07)

# Legend
legend_items = [LineElement(color = IMPRINT_PALETTE[r], linewidth = 3) for r in 1:n_groups]
push!(legend_items, LineElement(color = INK_SOFT, linewidth = 3))
Legend(fig[1, 2], legend_items, [["Cluster $r" for r in 1:n_groups]; "Joined above cut"];
    framevisible    = true,
    framecolor      = INK_MUTED,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 12,
    rowgap          = 4,
)

save(joinpath(@__DIR__, "plot-$(THEME).png"), fig; px_per_unit = 2)
