# anyplot.ai
# network-weighted: Weighted Network Graph with Edge Thickness
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE = "source"                  # role: source
const TARGET = "target"                  # role: target
const WEIGHT = "Trade volume (B USD)"    # role: weight
const SOURCE_GROUP = "source_region"     # role: source_group
const TARGET_GROUP = "target_region"     # role: target_group

# Data: replace this block with your own table, for example df = CSV.read("edges.csv", DataFrame)
# Bilateral trade network, one row per edge, annual volume in billions USD
Random.seed!(42)
df = DataFrame(
    SOURCE => [
        "USA", "USA", "USA", "USA", "Germany", "India", "Brazil", "South Korea",
        "USA", "USA", "China", "China", "China", "Germany", "Germany", "France",
        "UK", "Japan", "India", "Brazil", "Mexico", "Canada", "Netherlands", "South Korea",
    ],
    TARGET => [
        "China", "Germany", "Japan", "UK", "France", "China", "USA", "China",
        "Canada", "Mexico", "Netherlands", "Germany", "Japan", "Netherlands", "UK", "UK",
        "Netherlands", "South Korea", "USA", "China", "China", "China", "France", "USA",
    ],
    WEIGHT => [
        575, 200, 240, 175, 220, 110, 80, 285,
        520, 460, 155, 265, 330, 185, 165, 140,
        120, 130, 95, 90, 65, 75, 90, 105,
    ],
    SOURCE_GROUP => [
        "Americas", "Americas", "Americas", "Americas", "Europe", "Asia", "Americas", "Asia",
        "Americas", "Americas", "Asia", "Asia", "Asia", "Europe", "Europe", "Europe",
        "Europe", "Asia", "Asia", "Americas", "Americas", "Americas", "Europe", "Asia",
    ],
    TARGET_GROUP => [
        "Asia", "Europe", "Asia", "Europe", "Europe", "Asia", "Americas", "Asia",
        "Americas", "Americas", "Europe", "Europe", "Asia", "Europe", "Europe", "Europe",
        "Europe", "Asia", "Americas", "Asia", "Asia", "Asia", "Europe", "Americas",
    ],
)

# Plot: reads only df and the constants above
edges_df = dropmissing(df, [SOURCE, TARGET, WEIGHT, SOURCE_GROUP, TARGET_GROUP])
src = String.(edges_df[!, SOURCE])
dst = String.(edges_df[!, TARGET])
weights = Float64.(edges_df[!, WEIGHT])

# Nodes and their regions, in order of first appearance (source, then target, row by row)
countries = unique(vec(permutedims(hcat(src, dst))))
n = length(countries)
node_index = Dict(c => i for (i, c) in enumerate(countries))
edges = [(node_index[src[i]], node_index[dst[i]], weights[i]) for i in eachindex(weights)]

node_region = fill("", n)
for i in eachindex(src)
    node_region[node_index[src[i]]] = String(edges_df[i, SOURCE_GROUP])
    node_region[node_index[dst[i]]] = String(edges_df[i, TARGET_GROUP])
end
region_names = unique(node_region)
region = [findfirst(==(r), region_names) for r in node_region]

min_weight, max_weight = extrema(weights)
mean_weight = mean(weights)
weight_span = max(max_weight - min_weight, eps())

weighted_degree = zeros(n)
for (a, b, w) in edges
    weighted_degree[a] += w
    weighted_degree[b] += w
end
degree_span = max(maximum(weighted_degree) - minimum(weighted_degree), eps())

# --- Force-directed layout, weight-scaled attraction (hand-rolled
#     Fruchterman-Reingold — no NetworkLayout.jl, which is not installed
#     in the CI runtime). Heavier edges pull their endpoints closer. --------
pos_x = randn(n) .* 3.0
pos_y = randn(n) .* 3.0
k = sqrt(180.0 / n)

for iter in 0:299
    t_step = max(1.0 * 0.97^iter, 0.005)
    dx = zeros(n)
    dy = zeros(n)

    for i in 1:n, j in 1:n
        if i != j
            δx = pos_x[i] - pos_x[j]
            δy = pos_y[i] - pos_y[j]
            d  = max(sqrt(δx^2 + δy^2), 1e-4)
            f  = k^2 / d
            dx[i] += δx / d * f
            dy[i] += δy / d * f
        end
    end

    for (a, b, w) in edges
        δx = pos_x[a] - pos_x[b]
        δy = pos_y[a] - pos_y[b]
        d  = max(sqrt(δx^2 + δy^2), 1e-4)
        f  = (w / mean_weight) * d^2 / k
        dx[a] -= δx / d * f
        dy[a] -= δy / d * f
        dx[b] += δx / d * f
        dy[b] += δy / d * f
    end

    for i in 1:n
        disp = sqrt(dx[i]^2 + dy[i]^2)
        if disp > 0
            pos_x[i] += dx[i] / disp * min(disp, t_step)
            pos_y[i] += dy[i] / disp * min(disp, t_step)
        end
    end
end

pos_x = 0.06 .+ 0.88 .* (pos_x .- minimum(pos_x)) ./ max(maximum(pos_x) - minimum(pos_x), eps())
pos_y = 0.10 .+ 0.82 .* (pos_y .- minimum(pos_y)) ./ max(maximum(pos_y) - minimum(pos_y), eps())

node_colors = [IMPRINT_PALETTE[mod1(region[i], length(IMPRINT_PALETTE))] for i in 1:n]
node_sizes  = 20.0 .+ 40.0 .* (weighted_degree .- minimum(weighted_degree)) ./ degree_span

# --- Figure -------------------------------------------------------------
title_text = "Global Trade Network · network-weighted · julia · makie · anyplot.ai"
title_size = length(title_text) > 67 ? round(Int, 20 * 67 / length(title_text)) : 20

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_text,
    titlesize          = title_size,
    titlecolor         = INK,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

limits!(ax, 0, 1, 0, 1)

# Edges — linewidth encodes trade volume, the spec's primary signal. Each
# edge is a 2-segment polyline bowed through a perpendicular-offset midpoint
# (sign alternating by index) so near-parallel edges converging on the same
# hub node stay visually separable instead of overlapping — still a single
# batched linesegments! call.
edge_points = Vector{Point2f}(undef, 4 * length(edges))
edge_widths = Vector{Float32}(undef, 4 * length(edges))
edge_mid    = Vector{Point2f}(undef, length(edges))
top_idx     = argmax(weights)
for (idx, (a, b, w)) in enumerate(edges)
    p1 = Point2f(pos_x[a], pos_y[a])
    p2 = Point2f(pos_x[b], pos_y[b])
    edx, edy = pos_x[b] - pos_x[a], pos_y[b] - pos_y[a]
    ed = max(sqrt(edx^2 + edy^2), 1e-4)
    perp_x, perp_y = -edy / ed, edx / ed
    curve_sign = isodd(idx) ? 1.0 : -1.0
    mx, my = (pos_x[a] + pos_x[b]) / 2, (pos_y[a] + pos_y[b]) / 2
    mid = Point2f(mx + perp_x * 0.028 * curve_sign, my + perp_y * 0.028 * curve_sign)
    edge_mid[idx] = mid

    width = 1.4 + (w - min_weight) / weight_span * (9.0 - 1.4)
    edge_points[4idx - 3] = p1
    edge_points[4idx - 2] = mid
    edge_points[4idx - 1] = mid
    edge_points[4idx]     = p2
    edge_widths[4idx - 3] = width
    edge_widths[4idx - 2] = width
    edge_widths[4idx - 1] = width
    edge_widths[4idx]     = width
end
linesegments!(ax, edge_points; color = (INK_SOFT, 0.4), linewidth = edge_widths)

# Highlight the single strongest trade corridor as a sharper storytelling focal point
top_a, top_b, top_w = edges[top_idx]
top_width = 1.4 + (top_w - min_weight) / weight_span * (9.0 - 1.4)
lines!(
    ax,
    [Point2f(pos_x[top_a], pos_y[top_a]), edge_mid[top_idx], Point2f(pos_x[top_b], pos_y[top_b])];
    color     = (IMPRINT_PALETTE[1], 0.85),
    linewidth = top_width + 1.5,
)
text!(
    ax, [edge_mid[top_idx][1]], [edge_mid[top_idx][2]];
    text     = ["Top corridor: \$$(round(Int, top_w))B"],
    fontsize = 12,
    font     = :bold,
    color    = IMPRINT_PALETTE[1],
    align    = (:center, :bottom),
    offset   = (0.0f0, 6.0f0),
)

# Nodes — size encodes weighted degree (total trade volume), color encodes region
scatter!(
    ax, pos_x, pos_y;
    color       = node_colors,
    markersize  = node_sizes,
    strokewidth = 2.0,
    strokecolor = PAGE_BG,
)

text!(
    ax, pos_x, pos_y;
    text     = countries,
    align    = (:center, :top),
    fontsize = 13,
    color    = INK,
    offset   = [(0.0f0, -(node_sizes[i] / 2 + 9)) for i in 1:n],
)

# Legend — region color + trade-volume line-width scale
region_elems = [
    MarkerElement(color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], marker = :circle, markersize = 16, strokewidth = 0)
    for i in eachindex(region_names)
]
weight_samples = round.(Int, range(min_weight, max_weight; length = 3))
weight_elems = [
    LineElement(color = INK_SOFT, linewidth = 1.4 + (w - min_weight) / weight_span * (9.0 - 1.4))
    for w in weight_samples
]
weight_labels = ["\$$(w)B" for w in weight_samples]

Legend(
    fig[1, 2],
    [region_elems, weight_elems],
    [region_names, weight_labels],
    ["Region", "Trade volume"];
    titlesize       = 13,
    titlecolor      = INK,
    labelsize       = 12,
    labelcolor      = INK,
    framevisible    = true,
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
)

colsize!(fig.layout, 1, Relative(0.82))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
