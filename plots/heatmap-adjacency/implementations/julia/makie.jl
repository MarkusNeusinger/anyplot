# anyplot.ai
# heatmap-adjacency: Network Adjacency Matrix Heatmap
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for filled cells (fields stops), per theme
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const SOURCE = "Source"                          # role: source
const TARGET = "Target"                          # role: target
const WEIGHT = "Collaboration strength"          # role: weight

# Data: replace this block with your own edge list, for example df = CSV.read("edges.csv", DataFrame)
# Cross-team collaboration network: employees grouped by team, weight = frequency of
# joint project work. Undirected, so every edge is listed in both directions.
Random.seed!(42)
team_names = ["Engineering", "Design", "Sales", "Marketing"]
team_sizes = [9, 6, 7, 8]
node_team = vcat([fill(i, team_sizes[i]) for i in eachindex(team_sizes)]...)
node_name = vcat([["$(team_names[i]) $(k)" for k in 1:team_sizes[i]] for i in eachindex(team_sizes)]...)
sources, targets, weights = String[], String[], Float64[]
for i in eachindex(node_name), j in (i + 1):length(node_name)
    same_team = node_team[i] == node_team[j]
    connected = same_team ? rand() < 0.75 : rand() < 0.12
    if connected
        weight = same_team ? 0.55 + rand() * 0.45 : 0.05 + rand() * 0.30
        append!(sources, [node_name[i], node_name[j]])
        append!(targets, [node_name[j], node_name[i]])
        append!(weights, [weight, weight])
    end
end
df = DataFrame(
    SOURCE => sources,
    TARGET => targets,
    WEIGHT => weights,
)

# Plot: reads only df and the constants above
# Nodes grouped by team (in order of first appearance), then by name
# Only complete rows whose target is also a known source node are drawn
rows = dropmissing(df, [SOURCE, TARGET, WEIGHT])
rows = rows[in.(rows[!, TARGET], Ref(Set(rows[!, SOURCE]))), :]
# A node is named "<team> <number>"; its team is the name without the number
team_label(name) = join(split(name)[1:(end - 1)], " ")
node_team_of = Dict(n => team_label(n) for n in rows[!, SOURCE])  # edges are listed both ways, so every node is a source
teams = unique([node_team_of[n] for n in rows[!, SOURCE]])
nodes = sort(collect(keys(node_team_of)); by = n -> (findfirst(==(node_team_of[n]), teams), n))
n_nodes = length(nodes)
position = Dict(nodes .=> eachindex(nodes))

# Both triangles come from the edge list; absent edges (and the diagonal) stay NaN
matrix = fill(NaN, n_nodes, n_nodes)
for row in eachrow(rows)
    matrix[position[row[SOURCE]], position[row[TARGET]]] = row[WEIGHT]
end

# Group boundaries (between blocks) and centers (for tick labels)
block_sizes = [count(n -> node_team_of[n] == t, nodes) for t in teams]
cum_sizes = cumsum(block_sizes)
boundaries = cum_sizes[1:(end - 1)] .+ 0.5
centers = cum_sizes .- block_sizes ./ 2 .+ 0.5

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "heatmap-adjacency · julia · makie · anyplot.ai",
    titlesize          = 24,
    titlecolor         = INK,
    subtitle           = "$(n_nodes) nodes, ordered by team",
    subtitlesize       = 15,
    subtitlecolor      = INK_SOFT,
    xlabel             = TARGET,
    ylabel             = SOURCE,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticks             = (centers, teams),
    yticks             = (centers, teams),
    xticklabelsize     = 14,
    yticklabelsize     = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    # Unlabeled per-node minor ticks hint at the true node density underneath the team blocks.
    xminorticksvisible = true,
    yminorticksvisible = true,
    xminorticks        = 0.5:1:(n_nodes + 0.5),
    yminorticks        = 0.5:1:(n_nodes + 0.5),
    xminortickalign    = 1,
    yminortickalign    = 1,
    xminortickcolor    = INK_SOFT,
    yminortickcolor    = INK_SOFT,
    xminorticksize     = 3,
    yminorticksize     = 3,
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
    # Enclosed heatmap — style-guide spine exception keeps all four sides.
    topspinevisible    = true,
    rightspinevisible  = true,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    topspinecolor      = INK_SOFT,
    rightspinecolor    = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
)
ax.yreversed = true

hm = heatmap!(
    ax, matrix;
    colormap   = IMPRINT_SEQ,
    colorrange = extrema(rows[!, WEIGHT]),
    nan_color  = PAGE_BG,
)

# A single group has no boundary, and an empty line plot cannot be saved
if !isempty(boundaries)
    vlines!(ax, boundaries; color = INK_SOFT, linewidth = 1.5)
    hlines!(ax, boundaries; color = INK_SOFT, linewidth = 1.5)
end

Colorbar(
    fig[1, 2], hm;
    label           = WEIGHT,
    labelcolor      = INK,
    labelsize       = 16,
    ticklabelcolor  = INK_SOFT,
    ticklabelsize   = 14,
    tickcolor       = INK_SOFT,
    width           = 25,
)
colgap!(fig.layout, 20)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
