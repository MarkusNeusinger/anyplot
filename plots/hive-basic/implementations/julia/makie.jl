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
# Imprint palette, canonical order (position 1 is always the brand green)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const MIN_R = 0.15  # radius of the lowest-degree node on every axis
const MAX_R = 0.95  # radius of the highest-degree node on every axis

# Columns: set these to your table's column names
const SOURCE = "source"            # role: source
const TARGET = "target"            # role: target
const SOURCE_GROUP = "source_group"  # role: source_group
const TARGET_GROUP = "target_group"  # role: target_group
const WEIGHT = "weight"            # role: weight

# Data: replace this block with your own edge list, for example df = CSV.read("edges.csv", DataFrame)
# A software module dependency network: 36 modules in three groups of 12.
# Edges only connect modules of different groups, the classic hive-plot convention.
Random.seed!(42)
group_names = ["Core", "Utility", "Interface"]
modules_per_group = 12
module_group = repeat(1:length(group_names), inner = modules_per_group)
edge_rows = NamedTuple{(:source, :target, :source_group, :target_group, :weight), Tuple{Int, Int, String, String, Float64}}[]
for i in eachindex(module_group), j in (i + 1):length(module_group)
    if module_group[i] != module_group[j]
        pair = sort([module_group[i], module_group[j]])
        edge_probability = pair == [1, 2] ? 0.16 : pair == [2, 3] ? 0.12 : 0.06
        if rand() < edge_probability
            dependency_strength = 1.0 + 4.0 * rand()  # 1 (weak) - 5 (strong)
            push!(edge_rows, (source = i, target = j, source_group = group_names[module_group[i]],
                target_group = group_names[module_group[j]], weight = dependency_strength))
        end
    end
end
df = DataFrame(
    SOURCE => [e.source for e in edge_rows],
    TARGET => [e.target for e in edge_rows],
    SOURCE_GROUP => [e.source_group for e in edge_rows],
    TARGET_GROUP => [e.target_group for e in edge_rows],
    WEIGHT => [e.weight for e in edge_rows],
)

# Plot
# Plot: reads only df and the constants above
# Nodes and their axes come from the edge list; degree is counted from the edges
nodes = sort(unique(vcat(df[!, SOURCE], df[!, TARGET])))
node_index = Dict(n => k for (k, n) in enumerate(nodes))
axis_names = unique(vcat(df[!, SOURCE_GROUP], df[!, TARGET_GROUP]))
axis_angles = [pi / 2 + 2pi * (k - 1) / length(axis_names) for k in eachindex(axis_names)]  # first axis up, then evenly spaced
node_axis = zeros(Int, length(nodes))
degree = zeros(Int, length(nodes))
for row in eachrow(df)
    s, t = node_index[row[SOURCE]], node_index[row[TARGET]]
    node_axis[s] = findfirst(==(row[SOURCE_GROUP]), axis_names)
    node_axis[t] = findfirst(==(row[TARGET_GROUP]), axis_names)
    degree[s] += 1
    degree[t] += 1
end

# Radial layout: shared degree scale across all axes, low degree near the center
node_x = zeros(length(nodes))
node_y = zeros(length(nodes))
for axis_idx in eachindex(axis_names)
    members = findall(==(axis_idx), node_axis)
    ranked = sort(members, by = n -> (degree[n], n))  # low to high degree, stable tie-break
    radii = length(ranked) == 1 ? [MIN_R] : range(MIN_R, MAX_R, length = length(ranked))
    angle = axis_angles[axis_idx]
    for (rank, n) in enumerate(ranked)
        node_x[n] = radii[rank] * cos(angle)
        node_y[n] = radii[rank] * sin(angle)
    end
end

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
limit = MAX_R + 0.25
limits!(ax, -limit, limit, -limit, limit)

# Axis reference lines (subtle, structural — not data)
for angle in axis_angles
    lines!(
        ax, [0.0, MAX_R * cos(angle)], [0.0, MAX_R * sin(angle)];
        color = (INK_SOFT, 0.5), linewidth = 1.5,
    )
end

# Axis tip labels
label_r = MAX_R + 0.14
for (i, angle) in enumerate(axis_angles)
    text!(
        ax, label_r * cos(angle), label_r * sin(angle);
        text = axis_names[i], color = INK, fontsize = 16,
        align = (:center, :center),
    )
end

# Caption spelling out what radial position means — without it, the
# center→tip degree ordering (the whole point of a hive plot) is invisible
text!(
    ax, 0.0, -(MAX_R + 0.13);
    text = "position ∝ degree (center = low, tip = high)",
    color = INK_SOFT, fontsize = 13, align = (:center, :center),
)

# Edges: quadratic Bezier curves bowed toward the origin (never through
# nodes on the third axis). Weak edges drawn first and kept faint/thin,
# strong edges drawn last and bolder — both de-clutters the base region and
# visualizes the optional edge-weight field via width/opacity.
weights = df[!, WEIGHT]
weight_min, weight_max = extrema(skipmissing(weights))
weight_span = max(weight_max - weight_min, eps())
for k in sortperm(coalesce.(weights, weight_min))
    source, target = node_index[df[k, SOURCE]], node_index[df[k, TARGET]]
    angle_a = axis_angles[node_axis[source]]
    angle_b = axis_angles[node_axis[target]]
    control_angle = atan(sin(angle_a) + sin(angle_b), cos(angle_a) + cos(angle_b))
    control_r = 0.32 * MAX_R
    p0x, p0y = node_x[source], node_y[source]
    p1x, p1y = control_r * cos(control_angle), control_r * sin(control_angle)
    p2x, p2y = node_x[target], node_y[target]
    t = range(0.0, 1.0, length = 30)
    curve_x = @. (1 - t)^2 * p0x + 2 * (1 - t) * t * p1x + t^2 * p2x
    curve_y = @. (1 - t)^2 * p0y + 2 * (1 - t) * t * p1y + t^2 * p2y
    weight_frac = ismissing(weights[k]) ? 0.0 : (weights[k] - weight_min) / weight_span  # 0 (weak) .. 1 (strong)
    edge_alpha = 0.14 + 0.34 * weight_frac
    edge_width = 0.8 + 1.4 * weight_frac
    lines!(ax, curve_x, curve_y; color = (INK_SOFT, edge_alpha), linewidth = edge_width)
end

# Nodes — colored by axis category (Imprint palette, first series always brand green)
for (i, name) in enumerate(axis_names)
    members = findall(==(i), node_axis)
    scatter!(
        ax, node_x[members], node_y[members];
        color = IMPRINT_PALETTE[i], markersize = 16,
        strokewidth = 1, strokecolor = PAGE_BG, label = name,
    )
end

axislegend(ax; position = :lt, framevisible = false, labelcolor = INK, patchsize = (18, 18))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
