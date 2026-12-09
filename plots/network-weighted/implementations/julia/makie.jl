# anyplot.ai
# network-weighted: Weighted Network Graph with Edge Thickness
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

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
const SOURCE = "Source country"          # role: source
const TARGET = "Target country"          # role: target
const WEIGHT = "Trade volume (USD bn)"   # role: weight
const SOURCE_GROUP = "Source region"     # role: source_group
const TARGET_GROUP = "Target region"     # role: target_group

# Data: replace this block with your own edge table, for example df = CSV.read("edges.csv", DataFrame)
Random.seed!(42)
region_of = Dict(
    "USA" => "Americas", "Canada" => "Americas", "Mexico" => "Americas", "Brazil" => "Americas",
    "China" => "Asia", "Japan" => "Asia", "India" => "Asia", "South Korea" => "Asia",
    "Germany" => "Europe", "UK" => "Europe", "France" => "Europe", "Netherlands" => "Europe",
)
trade = [
    ("USA", "China", 575), ("USA", "Canada", 520), ("USA", "Mexico", 460), ("USA", "Germany", 200),
    ("USA", "Japan", 240), ("USA", "UK", 175), ("China", "Germany", 265), ("China", "Japan", 330),
    ("China", "South Korea", 285), ("China", "Netherlands", 155), ("Germany", "France", 220),
    ("Germany", "Netherlands", 185), ("Germany", "UK", 165), ("France", "UK", 140),
    ("UK", "Netherlands", 120), ("Japan", "South Korea", 130), ("India", "China", 110),
    ("India", "USA", 95), ("Brazil", "USA", 80), ("Brazil", "China", 90), ("Mexico", "China", 65),
    ("Canada", "China", 75), ("Netherlands", "France", 90), ("South Korea", "USA", 105),
]
df = DataFrame(
    SOURCE => [s for (s, _, _) in trade],
    TARGET => [t for (_, t, _) in trade],
    WEIGHT => [w for (_, _, w) in trade],
    SOURCE_GROUP => [region_of[s] for (s, _, _) in trade],
    TARGET_GROUP => [region_of[t] for (_, t, _) in trade],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [SOURCE, TARGET, WEIGHT])
nodes = unique(vcat(rows[!, SOURCE], rows[!, TARGET]))
n = length(nodes)
node_index = Dict(name => i for (i, name) in enumerate(nodes))
node_group = Dict(vcat(rows[!, SOURCE] .=> rows[!, SOURCE_GROUP], rows[!, TARGET] .=> rows[!, TARGET_GROUP]))
groups = unique([node_group[name] for name in nodes])
group_of = [findfirst(==(node_group[name]), groups) for name in nodes]

src = [node_index[s] for s in rows[!, SOURCE]]
dst = [node_index[t] for t in rows[!, TARGET]]
weights = Float64.(rows[!, WEIGHT])
n_edges = length(weights)
min_weight, max_weight = extrema(weights)
mean_weight = mean(weights)

weighted_degree = zeros(n)
for e in 1:n_edges
    weighted_degree[src[e]] += weights[e]
    weighted_degree[dst[e]] += weights[e]
end
deg_lo, deg_hi = extrema(weighted_degree)

# Force-directed layout (Fruchterman-Reingold, hand-rolled because
# NetworkLayout.jl is not installed): heavier edges pull endpoints closer.
pos_x = randn(n) .* 3.0
pos_y = randn(n) .* 3.0
k = sqrt(180.0 / n)
for iter in 0:299
    t_step = max(0.97^iter, 0.005)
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
    for e in 1:n_edges
        a, b = src[e], dst[e]
        δx = pos_x[a] - pos_x[b]
        δy = pos_y[a] - pos_y[b]
        d  = max(sqrt(δx^2 + δy^2), 1e-4)
        f  = (weights[e] / mean_weight) * d^2 / k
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
pos_x = 0.06 .+ 0.88 .* (pos_x .- minimum(pos_x)) ./ (maximum(pos_x) - minimum(pos_x))
pos_y = 0.10 .+ 0.82 .* (pos_y .- minimum(pos_y)) ./ (maximum(pos_y) - minimum(pos_y))

node_size(d) = 20.0 + 40.0 * (d - deg_lo) / (deg_hi - deg_lo)
edge_width(w) = 1.4 + (w - min_weight) / (max_weight - min_weight) * (9.0 - 1.4)
node_sizes = node_size.(weighted_degree)

# Edge routing: each edge is two segments through a bent midpoint. The bend
# is the smallest sideways offset (in approximate screen pixels) that keeps
# both segments clear of every node that is not one of the edge's endpoints.
AX_W, AX_H = 1250.0, 780.0
to_px(x, y) = (x * AX_W, y * AX_H)

function seg_dist(p, a, b)
    abx, aby = b[1] - a[1], b[2] - a[2]
    t = clamp(((p[1] - a[1]) * abx + (p[2] - a[2]) * aby) / max(abx^2 + aby^2, 1e-9), 0.0, 1.0)
    return hypot(p[1] - a[1] - t * abx, p[2] - a[2] - t * aby)
end

bends = [0.0, 30.0, -30.0, 60.0, -60.0, 100.0, -100.0, 150.0, -150.0, 210.0, -210.0]
edge_mid = Vector{Point2f}(undef, n_edges)
for e in 1:n_edges
    a, b = src[e], dst[e]
    pa, pb = to_px(pos_x[a], pos_y[a]), to_px(pos_x[b], pos_y[b])
    len = max(hypot(pb[1] - pa[1], pb[2] - pa[2]), 1e-4)
    perp = (-(pb[2] - pa[2]) / len, (pb[1] - pa[1]) / len)
    sgn = isodd(e) ? 1.0 : -1.0
    chosen = bends[end]
    for bend in bends
        mid = ((pa[1] + pb[1]) / 2 + perp[1] * bend * sgn, (pa[2] + pb[2]) / 2 + perp[2] * bend * sgn)
        clear = all(setdiff(1:n, (a, b))) do i
            c = to_px(pos_x[i], pos_y[i])
            clearance = node_sizes[i] / 2 + edge_width(weights[e]) / 2 + 6
            min(seg_dist(c, pa, mid), seg_dist(c, mid, pb)) > clearance
        end
        if clear
            chosen = bend
            break
        end
    end
    mx = ((pa[1] + pb[1]) / 2 + perp[1] * chosen * sgn) / AX_W
    my = ((pa[2] + pb[2]) / 2 + perp[2] * chosen * sgn) / AX_H
    edge_mid[e] = Point2f(mx, my)
end

edge_points = Vector{Point2f}(undef, 4 * n_edges)
edge_widths = Vector{Float32}(undef, 4 * n_edges)
for e in 1:n_edges
    p1 = Point2f(pos_x[src[e]], pos_y[src[e]])
    p2 = Point2f(pos_x[dst[e]], pos_y[dst[e]])
    edge_points[(4 * e - 3):(4 * e)] = [p1, edge_mid[e], edge_mid[e], p2]
    edge_widths[(4 * e - 3):(4 * e)] .= edge_width(weights[e])
end

top_idx = argmax(weights)
group_color(g) = IMPRINT_PALETTE[mod1(g, length(IMPRINT_PALETTE))]
node_colors = group_color.(group_of)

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

# Edges: linewidth encodes trade volume
linesegments!(ax, edge_points; color = (INK_SOFT, 0.4), linewidth = edge_widths)

# Strongest corridor highlighted with its value
lines!(
    ax,
    [Point2f(pos_x[src[top_idx]], pos_y[src[top_idx]]), edge_mid[top_idx], Point2f(pos_x[dst[top_idx]], pos_y[dst[top_idx]])];
    color     = (IMPRINT_PALETTE[1], 0.85),
    linewidth = edge_width(weights[top_idx]) + 1.5,
)

# Corridor label: the free spot nearest the corridor's midpoint, where a label
# box (approximate screen pixels) stays clear of every edge segment and node.
LABEL_HALF_W, LABEL_HALF_H = 62.0, 11.0
segments_px = [(to_px(edge_points[i]...), to_px(edge_points[i + 1]...)) for e in 1:n_edges for i in (4 * e - 3, 4 * e - 1)]
segment_widths = [edge_width(weights[e]) for e in 1:n_edges for _ in 1:2]
node_px = [to_px(pos_x[i], pos_y[i]) for i in 1:n]
mid_px = to_px(edge_mid[top_idx]...)
function label_is_free(c)
    box = [(c[1] + sx * LABEL_HALF_W * f, c[2] + sy * LABEL_HALF_H * g) for sx in (-1, 1), sy in (-1, 1), f in (0.0, 0.5, 1.0), g in (0.0, 1.0)]
    return all(box) do p
        all(eachindex(segments_px)) do s
            seg_dist(p, segments_px[s]...) > segment_widths[s] / 2 + 8
        end && all(i -> hypot(p[1] - node_px[i][1], p[2] - node_px[i][2]) > node_sizes[i] / 2 + 8, 1:n)
    end
end
candidates = [to_px(cx, cy) for cx in 0.04:0.005:0.96 for cy in 0.04:0.005:0.96]
free_spots = filter(label_is_free, candidates)
label_px = isempty(free_spots) ? mid_px : free_spots[argmin([hypot(c[1] - mid_px[1], c[2] - mid_px[2]) for c in free_spots])]
label_pos = Point2f(label_px[1] / AX_W, label_px[2] / AX_H)
lines!(ax, [edge_mid[top_idx], label_pos]; color = (IMPRINT_PALETTE[1], 0.85), linewidth = 1.5)
for halo in (true, false)
    text!(
        ax, [label_pos[1]], [label_pos[2]];
        text        = ["Top corridor: \$$(round(Int, weights[top_idx]))B"],
        fontsize    = 12,
        font        = :bold,
        color       = halo ? PAGE_BG : IMPRINT_PALETTE[1],
        strokewidth = halo ? 4 : 0,
        strokecolor = PAGE_BG,
        align       = (:center, :center),
    )
end

# Nodes: size encodes weighted degree, color encodes region
scatter!(
    ax, pos_x, pos_y;
    color       = node_colors,
    markersize  = node_sizes,
    strokewidth = 2.0,
    strokecolor = PAGE_BG,
)
for halo in (true, false)
    text!(
        ax, pos_x, pos_y;
        text        = nodes,
        align       = (:center, :top),
        fontsize    = 13,
        color       = halo ? PAGE_BG : INK,
        strokewidth = halo ? 4 : 0,
        strokecolor = PAGE_BG,
        offset      = [(0.0f0, -(node_sizes[i] / 2 + 9)) for i in 1:n],
    )
end

# Legend: region color, node size, trade-volume line width
region_elems = [
    MarkerElement(color = group_color(i), marker = :circle, markersize = 16, strokewidth = 0)
    for i in eachindex(groups)
]
degree_samples = round.(Int, range(deg_lo, deg_hi; length = 3))
degree_elems = [
    MarkerElement(color = (INK_SOFT, 0.6), marker = :circle, markersize = node_size(d), strokewidth = 0)
    for d in degree_samples
]
weight_samples = round.(Int, range(min_weight, max_weight; length = 3))
weight_elems = [
    LineElement(color = (INK_SOFT, 0.4), linewidth = edge_width(w))
    for w in weight_samples
]

Legend(
    fig[1, 2],
    [region_elems, degree_elems, weight_elems],
    [groups, ["\$$(d)B" for d in degree_samples], ["\$$(w)B" for w in weight_samples]],
    ["Region", "Node size: total trade", "Edge width: trade volume"];
    titlesize       = 13,
    titlecolor      = INK,
    labelsize       = 12,
    labelcolor      = INK,
    framevisible    = true,
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
    rowgap          = 12,
    patchsize       = (64, 30),
)
colsize!(fig.layout, 1, Relative(0.8))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
