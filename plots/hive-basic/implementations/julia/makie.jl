# anyplot.ai
# hive-basic: Basic Hive Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ----
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE = "source"              # role: source
const TARGET = "target"              # role: target
const SOURCE_GROUP = "source_group"  # role: source_group
const TARGET_GROUP = "target_group"  # role: target_group
const WEIGHT = "weight"              # role: weight

# Data: a software module dependency network
# Replace this block with your own edge table, for example df = CSV.read("edges.csv", DataFrame)
Random.seed!(42)
group_names = ["Core", "Utility", "Interface"]
n_per_group = 12
node_ids = [["$g $k" for k in 1:n_per_group] for g in group_names]
edge_rows = NamedTuple[]
# Dependency edges only connect modules on different axes, the hive-plot convention.
all_nodes = [(g, id) for (gi, g) in enumerate(group_names) for id in node_ids[gi]]
for i in 1:length(all_nodes), j in (i + 1):length(all_nodes)
    gi = findfirst(==(all_nodes[i][1]), group_names)
    gj = findfirst(==(all_nodes[j][1]), group_names)
    if gi != gj
        edge_probability = (gi, gj) == (1, 2) ? 0.16 : (gi, gj) == (2, 3) ? 0.12 : 0.06
        if rand() < edge_probability
            push!(edge_rows, (
                s = all_nodes[i][2], t = all_nodes[j][2],
                sg = all_nodes[i][1], tg = all_nodes[j][1],
                w = 1.0 + 4.0 * rand(),  # dependency strength, 1 (weak) – 5 (strong)
            ))
        end
    end
end
df = DataFrame(
    SOURCE => [e.s for e in edge_rows],
    TARGET => [e.t for e in edge_rows],
    SOURCE_GROUP => [e.sg for e in edge_rows],
    TARGET_GROUP => [e.tg for e in edge_rows],
    WEIGHT => [e.w for e in edge_rows],
)

# Plot: reads only df and the constants above
# --- Radial layout (shared scale across all axes) -----------------------------
# Nodes are the distinct values of source and target; a node's group gives its
# axis and its weighted degree (sum of the weights of its edges) its distance
# from the center, on one scale for every axis.
edges = dropmissing(df, [SOURCE, TARGET, SOURCE_GROUP, TARGET_GROUP, WEIGHT])  # rows with a missing cell have no edge to draw
groups = unique(vcat(edges[!, SOURCE_GROUP], edges[!, TARGET_GROUP]))
nodes = unique(vcat(edges[!, SOURCE], edges[!, TARGET]))
node_index = Dict(n => k for (k, n) in enumerate(nodes))
node_group = zeros(Int, length(nodes))
strength = zeros(length(nodes))
for row in eachrow(edges)
    node_group[node_index[row[SOURCE]]] = findfirst(==(row[SOURCE_GROUP]), groups)
    node_group[node_index[row[TARGET]]] = findfirst(==(row[TARGET_GROUP]), groups)
    strength[node_index[row[SOURCE]]] += row[WEIGHT]
    strength[node_index[row[TARGET]]] += row[WEIGHT]
end

const MIN_R = 0.15
const MAX_R = 0.95
axis_angles = [pi / 2 + 2pi * (k - 1) / length(groups) for k in eachindex(groups)]  # first axis up, then counter-clockwise
radii = MIN_R .+ (MAX_R - MIN_R) .* (strength .- minimum(strength)) ./ (maximum(strength) - minimum(strength))
node_x = radii .* cos.(axis_angles[node_group])
node_y = radii .* sin.(axis_angles[node_group])

title_text = "hive-basic · julia · makie · anyplot.ai"

fig = Figure(
    size = (1200, 1200),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = title_text,
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
label_r = MAX_R + 0.14
caption_y = minimum(label_r .* sin.(axis_angles)) - 0.17
limits!(
    ax,
    -(label_r * maximum(cos.(axis_angles)) + 0.2), label_r * maximum(cos.(axis_angles)) + 0.2,
    caption_y - 0.1, label_r + 0.12,
)

# Axis reference lines (subtle, structural — not data)
for angle in axis_angles
    lines!(
        ax, [0.0, MAX_R * cos(angle)], [0.0, MAX_R * sin(angle)];
        color = (INK_SOFT, 0.5), linewidth = 1.5,
    )
end

# Axis tip labels
for (i, angle) in enumerate(axis_angles)
    text!(
        ax, label_r * cos(angle), label_r * sin(angle);
        text = groups[i], color = INK, fontsize = 16,
        align = (:center, :center),
    )
end

# Caption spelling out what radial position means — without it, the
# center→tip degree ordering (the whole point of a hive plot) is invisible
text!(
    ax, 0.0, caption_y;
    text = "distance from center ∝ weighted degree (sum of edge strength)",
    color = INK_SOFT, fontsize = 13, align = (:center, :center),
)

# Edges — quadratic Bezier curves bowed toward the origin (never through
# nodes on the third axis). Weak edges drawn first and kept faint/thin,
# strong edges drawn last and bolder — both de-clutters the base region and
# visualizes the optional edge-weight field via width/opacity.
for row in eachrow(sort(edges, WEIGHT))
    source, target, weight = node_index[row[SOURCE]], node_index[row[TARGET]], row[WEIGHT]
    angle_a = axis_angles[node_group[source]]
    angle_b = axis_angles[node_group[target]]
    control_angle = atan(sin(angle_a) + sin(angle_b), cos(angle_a) + cos(angle_b))
    control_r = 0.32 * MAX_R
    p0x, p0y = node_x[source], node_y[source]
    p1x, p1y = control_r * cos(control_angle), control_r * sin(control_angle)
    p2x, p2y = node_x[target], node_y[target]
    t = range(0.0, 1.0, length = 30)
    curve_x = @. (1 - t)^2 * p0x + 2 * (1 - t) * t * p1x + t^2 * p2x
    curve_y = @. (1 - t)^2 * p0y + 2 * (1 - t) * t * p1y + t^2 * p2y
    weight_frac = (weight - 1.0) / 4.0  # 0 (weak) .. 1 (strong)
    edge_alpha = 0.14 + 0.34 * weight_frac
    edge_width = 0.8 + 1.4 * weight_frac
    lines!(ax, curve_x, curve_y; color = (INK_SOFT, edge_alpha), linewidth = edge_width)
end

# Nodes — colored by axis category (Imprint palette, first series always brand green)
for (i, name) in enumerate(groups)
    members = findall(==(i), node_group)
    scatter!(
        ax, node_x[members], node_y[members];
        color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], markersize = 16,
        strokewidth = 1, strokecolor = PAGE_BG, label = name,
    )
end

axislegend(ax; position = :lt, framevisible = false, labelcolor = INK, patchsize = (18, 18))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
