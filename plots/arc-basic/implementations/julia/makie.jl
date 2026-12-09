# anyplot.ai
# arc-basic: Basic Arc Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-02

using CairoMakie
using Colors
using DataFrames

# Theme tokens — Imprint palette
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE = "source"          # role: source
const TARGET = "target"          # role: target
const WEIGHT = "weight"          # role: weights
const KIND   = "connection type" # colors the arcs; not a spec role

# Data: replace this block with your own table, for example df = CSV.read("edges.csv", DataFrame)
# Research collaboration network: 12 researchers in three teams, 17 co-authorship links
df = DataFrame(
    SOURCE => [
        "Alice", "Alice", "Bob", "Carol",
        "Eve", "Eve", "Frank", "Grace",
        "Iris", "Iris", "Jack", "Kim",
        "Bob", "Dave", "Hank", "Carol", "Alice",
    ],
    TARGET => [
        "Bob", "Carol", "Dave", "Dave",
        "Frank", "Grace", "Hank", "Hank",
        "Jack", "Kim", "Leo", "Leo",
        "Eve", "Grace", "Iris", "Kim", "Leo",
    ],
    WEIGHT => [5, 4, 3, 4, 4, 5, 3, 4, 5, 3, 4, 3, 2, 2, 1, 1, 1],
    KIND => [fill("Within-group", 12); fill("Cross-group", 5)],
)

# Plot: reads only df and the constants above
nodes = unique(reduce(vcat, [[s, t] for (s, t) in zip(df[!, SOURCE], df[!, TARGET])]))  # order of first appearance
n_nodes = length(nodes)
kinds = unique(df[!, KIND])
weights = coalesce.(df[!, WEIGHT], 1)
max_weight = maximum(weights)
node_x = Float64.(0:(n_nodes - 1))
kind_color = Dict(k => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, k) in enumerate(kinds))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    backgroundcolor    = PAGE_BG,
    title              = "arc-basic · julia · makie · anyplot.ai",
    titlesize          = 24,
    titlecolor         = INK,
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

# Arcs — color-coded by connection type; weight encodes opacity and linewidth
max_height = 0.0
for (src, tgt, weight, kind) in zip(df[!, SOURCE], df[!, TARGET], weights, df[!, KIND])
    xi = node_x[findfirst(==(src), nodes)]
    xj = node_x[findfirst(==(tgt), nodes)]
    cx = (xi + xj) / 2.0
    r  = abs(xj - xi) / 2.0
    h  = r * 0.55
    global max_height = max(max_height, h)

    t     = range(0.0, π; length = 300)
    arc_x = cx .+ r .* cos.(t)
    arc_y = h .* sin.(t)

    alpha = 0.5 + 0.4 * (weight / max_weight)
    lw    = 1.5 + 2.5 * (weight / max_weight)
    lines!(ax, arc_x, arc_y; color = (kind_color[kind], alpha), linewidth = lw)
end

# Horizontal baseline
lines!(ax, [node_x[1] - 0.5, node_x[end] + 0.5], [0.0, 0.0];
       color = INK_SOFT, linewidth = 1.5)

# Node dots
scatter!(ax, node_x, zeros(n_nodes);
         color       = IMPRINT_PALETTE[1],
         markersize  = 16,
         strokewidth = 1.5,
         strokecolor = PAGE_BG)

# Node labels
text!(ax, node_x, fill(-0.1, n_nodes);
      text     = nodes,
      fontsize = 16,
      color    = INK_SOFT,
      align    = (:center, :top))

ylims!(ax, -0.5, max_height * 1.26)
xlims!(ax, -0.8, n_nodes)

# Legend: one typed line entry per connection type, plus the node marker
leg_elements = Vector{Vector{LegendElement}}([
    [LineElement(
        color = (kind_color[k], 0.5 + 0.4 * (maximum(weights[df[!, KIND] .== k]) / max_weight)),
        linewidth = 1.5 + 2.5 * (maximum(weights[df[!, KIND] .== k]) / max_weight),
    )] for k in kinds
])
push!(leg_elements, [MarkerElement(color = IMPRINT_PALETTE[1], marker = :circle, markersize = 14,
                                   strokewidth = 1.5, strokecolor = PAGE_BG)])
leg_labels = [
    "$k (weight $(minimum(weights[df[!, KIND] .== k]))–$(maximum(weights[df[!, KIND] .== k])))" for k in kinds
]
push!(leg_labels, "Researcher")

Legend(
    fig[1, 2],
    leg_elements,
    leg_labels;
    labelsize       = 15,
    labelcolor      = INK_SOFT,
    framevisible    = false,
    backgroundcolor = PAGE_BG,
    tellheight      = false,
    patchsize       = (30, 12),
    padding         = (8, 8, 8, 8),
    rowgap          = 6,
)

colsize!(fig.layout, 1, Relative(0.80))

save("plot-$(THEME).png", fig; px_per_unit = 2)
