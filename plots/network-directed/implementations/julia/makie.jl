# anyplot.ai
# network-directed: Directed Network Graph
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME      = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG    = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK        = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT   = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const EDGE_COLOR = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.55)

# Imprint palette: all eight positions, one per group in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const MIN_DOGLEG_SPAN = 3  # an edge crossing at least this many layers is routed around the middle tiers

const NODE_CLEARANCE = 0.5  # an edge passing closer than this to a third node is bent around it

# Columns: set these to your table's column names
const SOURCE = "source"                # role: source
const TARGET = "target"                # role: target
const SOURCE_GROUP = "source_group"    # role: source_group
const TARGET_GROUP = "target_group"    # role: target_group

# Data: replace this block with your own table, for example df = CSV.read("edges.csv", DataFrame)
# Arrows point from a consumer to what it depends on (the import direction).
Random.seed!(42)
edge_rows = [
    ("webapp", "Applications", "api-client", "Services"),
    ("webapp", "Applications", "auth", "Services"),
    ("webapp", "Applications", "renderer", "Services"),
    ("cli", "Applications", "api-client", "Services"),
    ("cli", "Applications", "auth", "Services"),
    ("cli", "Applications", "logging", "Core"),
    ("api-client", "Services", "http", "Infrastructure/utilities"),
    ("api-client", "Services", "config", "Infrastructure/utilities"),
    ("auth", "Services", "crypto", "Infrastructure/utilities"),
    ("auth", "Services", "config", "Infrastructure/utilities"),
    ("auth", "Services", "cache", "Infrastructure/utilities"),
    ("renderer", "Services", "svg-utils", "Infrastructure/utilities"),
    ("renderer", "Services", "config", "Infrastructure/utilities"),
    ("http", "Infrastructure/utilities", "logging", "Core"),
    ("crypto", "Infrastructure/utilities", "logging", "Core"),
    ("cache", "Infrastructure/utilities", "logging", "Core"),
    ("svg-utils", "Infrastructure/utilities", "json", "Data format"),
    ("config", "Infrastructure/utilities", "logging", "Core"),
    ("json", "Data format", "logging", "Core"),
]
df = DataFrame(
    SOURCE => [r[1] for r in edge_rows],
    SOURCE_GROUP => [r[2] for r in edge_rows],
    TARGET => [r[3] for r in edge_rows],
    TARGET_GROUP => [r[4] for r in edge_rows],
)

# Plot: reads only df and the constants above
edges = collect(zip(df[!, SOURCE], df[!, TARGET]))
nodes = unique(vcat(df[!, SOURCE], df[!, TARGET]))
node_group = Dict{String,String}()
for (n, g) in zip(vcat(df[!, SOURCE], df[!, TARGET]), vcat(df[!, SOURCE_GROUP], df[!, TARGET_GROUP]))
    node_group[n] = g
end

# Layer of a node = length of the longest dependency chain reaching it,
# found by relaxing edges to a fixpoint (the graph is a DAG, so this converges).
layer = Dict(n => 0 for n in nodes)
changed = true
while changed
    global changed = false
    for (src, dst) in edges
        if layer[dst] < layer[src] + 1
            layer[dst] = layer[src] + 1
            global changed = true
        end
    end
end

n_layers = maximum(values(layer)) + 1
layer_nodes = [String[] for _ in 1:n_layers]
for n in nodes
    push!(layer_nodes[layer[n]+1], n)
end

indegree = Dict(n => 0 for n in nodes)
for (_, dst) in edges
    indegree[dst] += 1
end

# Groups in layer order, so legend order follows the hierarchy
groups = unique([node_group[n] for ns in layer_nodes for n in ns])
group_index = Dict(g => i for (i, g) in enumerate(groups))

# Barycenter crossing minimization: reorder each layer by the mean position of
# its neighbours, alternating downward and upward sweeps (Sugiyama style).
neighbors = Dict(n => String[] for n in nodes)
for (src, dst) in edges
    push!(neighbors[src], dst)
    push!(neighbors[dst], src)
end

order_x = Dict{String,Float64}(n => Float64(j) for ns in layer_nodes for (j, n) in enumerate(ns))
for iter in 1:6
    layer_order = isodd(iter) ? (1:n_layers) : reverse(1:n_layers)
    for li in layer_order
        ns = layer_nodes[li]
        length(ns) <= 1 && continue
        bary = Dict(n => begin
            xs = [order_x[m] for m in neighbors[n]]
            isempty(xs) ? order_x[n] : sum(xs) / length(xs)
        end for n in ns)
        sort!(ns, by=n -> bary[n])
        for (j, n) in enumerate(ns)
            order_x[n] = Float64(j)
        end
    end
end

layer_spacing = 2.4
node_spacing = 2.2
pos = Dict{String,Point2f}()
for (li, ns) in enumerate(layer_nodes)
    k = length(ns)
    y = (n_layers - li) * layer_spacing
    for (j, n) in enumerate(ns)
        x = (j - (k + 1) / 2) * node_spacing
        pos[n] = Point2f(x, y)
    end
end

marker_size_for(d) = 26.0f0 + 6.0f0 * d
marker_size(n) = marker_size_for(indegree[n])
node_radius(n) = 0.06 + 0.0065 * marker_size(n)  # data-space clearance so arrows stop at the node edge
node_color(n) = IMPRINT_PALETTE[group_index[node_group[n]]]

fig = Figure(
    size=(1200, 1200),
    fontsize=14,
    backgroundcolor=PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title="network-directed · julia · makie · anyplot.ai",
    titlesize=20,
    titlecolor=INK,
    backgroundcolor=PAGE_BG,
    aspect=DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

all_x = [p[1] for p in values(pos)]
all_y = [p[2] for p in values(pos)]
x_reach = maximum(all_x) + 0.6 * node_spacing   # the dog-leg runs just outside the widest layer
limits!(ax, -(x_reach + 0.2), x_reach + 0.2, minimum(all_y) - 1.0, maximum(all_y) + 0.6)

# Move `from` toward `to` by clearance `r` (data units) so arrow shafts and
# heads are not hidden under the node markers they connect.
function pull_in(from::Point2f, to::Point2f, r)
    d = to - from
    u = d / hypot(d[1], d[2])
    from + u * Float32(r)
end

function draw_arrow!(ax, src::String, dst::String; waypoint::Union{Point2f,Nothing}=nothing)
    if waypoint === nothing
        tail = pull_in(pos[src], pos[dst], node_radius(src))
    else
        tail = waypoint
        start = pull_in(pos[src], waypoint, node_radius(src))
        lines!(ax, [start, waypoint]; color=EDGE_COLOR, linewidth=2.5)
    end
    head = pull_in(pos[dst], tail, node_radius(dst))
    arrows2d!(ax, [tail], [head - tail]; color=EDGE_COLOR, shaftwidth=2.5, tipwidth=14, tiplength=14)
end

# The edge that spans the most layers (when it spans at least MIN_DOGLEG_SPAN)
# is routed around the middle tiers with a dog-leg instead of cutting through them.
spans = [layer[d] - layer[s] for (s, d) in edges]
skip_edge = maximum(spans) >= MIN_DOGLEG_SPAN ? edges[argmax(spans)] : nothing

# An edge whose straight line passes through a node that is not one of its ends
# is bent around that node instead (distance from the node to the segment).
function blocker(src, dst)
    a, b = pos[src], pos[dst]
    for n in nodes
        n in (src, dst) && continue
        d = b - a
        t = clamp(((pos[n] - a)[1] * d[1] + (pos[n] - a)[2] * d[2]) / (d[1]^2 + d[2]^2), 0, 1)
        hypot((pos[n] - (a + t * d))...) < NODE_CLEARANCE && return n
    end
    return nothing
end

for (src, dst) in edges
    if (src, dst) == skip_edge
        draw_arrow!(ax, src, dst; waypoint=Point2f(x_reach, 0.75 * pos[src][2] + 0.25 * pos[dst][2]))
    elseif (b = blocker(src, dst)) !== nothing
        side = sign((pos[b][1] - (pos[src][1] + pos[dst][1]) / 2) + 1e-6)
        mid = (pos[src] + pos[dst]) / 2
        draw_arrow!(ax, src, dst; waypoint=Point2f(pos[b][1] - side * 1.4, mid[2]))
    else
        draw_arrow!(ax, src, dst)
    end
end

for n in nodes
    scatter!(ax, [pos[n]]; color=node_color(n), markersize=marker_size(n), strokewidth=0)
end

# Labels sit below each node: several ids are wider than even the largest marker.
for n in nodes
    # Labels sit beside their node: arrows leave below and arrive from above.
    label_pos = pos[n] + Point2f(node_radius(n) + 0.12, 0)
    text!(ax, label_pos; text=n, color=INK, fontsize=13, align=(:left, :center))
end

legend_elements = [MarkerElement(color=IMPRINT_PALETTE[i], marker=:circle, markersize=14) for i in eachindex(groups)]

# Size key: node size encodes the number of incoming edges (min, middle and max of the data)
degrees = collect(values(indegree))
size_levels = sort(unique([minimum(degrees), round(Int, (minimum(degrees) + maximum(degrees)) / 2), maximum(degrees)]))
size_elements = [MarkerElement(color=INK_SOFT, marker=:circle, markersize=marker_size_for(d)) for d in size_levels]

legend_grid = fig[2, 1] = GridLayout()
Legend(legend_grid[1, 1], legend_elements, groups, "Group";
    orientation=:horizontal, framevisible=false, labelcolor=INK, titlecolor=INK, nbanks=2)
Legend(legend_grid[1, 2], size_elements, string.(size_levels), "Incoming edges (node size)";
    orientation=:horizontal, framevisible=false, labelcolor=INK, titlecolor=INK,
    patchsize=(marker_size_for(maximum(size_levels)), marker_size_for(maximum(size_levels))),
    patchlabelgap=6, colgap=18, titlegap=10)
rowgap!(fig.layout, 0)

# Save
save("plot-$(THEME).png", fig; px_per_unit=2)
