# anyplot.ai
# arc-basic: Basic Arc Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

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

# Constants
const ARC_HEIGHT_RATIO = 0.55  # arc height as a share of its half-span

# Columns: set these to your table's column names
const SOURCE = "Researcher A"   # role: source
const TARGET = "Researcher B"   # role: target
const WEIGHT = "Joint papers"   # role: weights
const KIND   = "Link type"      # optional extra column: colors the arcs by link type

# Data: replace this block with your own table, for example df = CSV.read("links.csv", DataFrame)
# Research collaboration network: 12 researchers in three teams of four, 17 co-authorship links
df = DataFrame(
    SOURCE => ["Okafor", "Okafor", "Lindqvist", "Tanaka",
               "Haddad", "Haddad", "Novak", "Silva",
               "Mensah", "Mensah", "Petrov", "Ito",
               "Lindqvist", "Moreau", "Silva", "Tanaka", "Okafor"],
    TARGET => ["Lindqvist", "Tanaka", "Moreau", "Moreau",
               "Novak", "Kowalski", "Silva", "Kowalski",
               "Petrov", "Ito", "Fischer", "Fischer",
               "Haddad", "Kowalski", "Mensah", "Ito", "Fischer"],
    WEIGHT => [5, 4, 3, 4, 4, 5, 3, 4, 5, 3, 4, 3, 2, 2, 1, 1, 1],
    KIND   => [fill("Within-group", 12); fill("Cross-group", 5)],
)

# Plot: reads only df and the constants above
link_kind = KIND in names(df) ? string.(df[!, KIND]) : fill("Connection", nrow(df))  # optional column
kinds = unique(link_kind)
nodes = unique(vcat(permutedims(hcat(df[!, SOURCE], df[!, TARGET]))...))
n_nodes = length(nodes)
node_x = Float64.(0:(n_nodes - 1))
pos = Dict(name => node_x[i] for (i, name) in enumerate(nodes))
max_weight = maximum(df[!, WEIGHT])
max_height = maximum(abs(pos[t] - pos[s]) / 2 * ARC_HEIGHT_RATIO for (s, t) in zip(df[!, SOURCE], df[!, TARGET]))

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

# Arcs — color by link type; weight encodes opacity and linewidth
for (row, kind) in zip(eachrow(df), link_kind)
    xi, xj = pos[row[SOURCE]], pos[row[TARGET]]
    r = abs(xj - xi) / 2.0
    h = r * ARC_HEIGHT_RATIO

    t     = range(0.0, π; length = 300)
    arc_x = (xi + xj) / 2.0 .+ r .* cos.(t)
    arc_y = h .* sin.(t)

    alpha = 0.5 + 0.4 * (row[WEIGHT] / max_weight)
    lw    = 1.5 + 2.5 * (row[WEIGHT] / max_weight)
    col   = IMPRINT_PALETTE[mod1(findfirst(isequal(kind), kinds), length(IMPRINT_PALETTE))]

    lines!(ax, arc_x, arc_y; color = (col, alpha), linewidth = lw)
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
      text     = string.(nodes),
      fontsize = 16,
      color    = INK_SOFT,
      align    = (:center, :top))

ylims!(ax, -0.5, max_height * 1.25)
xlims!(ax, -0.8, n_nodes)

# Legend: typed LineElement + MarkerElement entries, weight range read from each type's rows
leg_elements = Any[
    [LineElement(color = (IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], i == 1 ? 0.9 : 0.7), linewidth = i == 1 ? 4.0 : 2.0)]
    for i in eachindex(kinds)
]
push!(leg_elements, [MarkerElement(color = IMPRINT_PALETTE[1], marker = :circle, markersize = 14,
                                   strokewidth = 1.5, strokecolor = PAGE_BG)])
leg_labels = String[
    let w = extrema(df[link_kind .== k, WEIGHT])
        "$k (weight $(w[1])–$(w[2]))"
    end
    for k in kinds
]
push!(leg_labels, "Researcher")

Legend(
    fig[1, 2],
    leg_elements,
    leg_labels;
    title           = "Connection type",
    titlesize       = 16,
    labelsize       = 15,
    titlecolor      = INK,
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
