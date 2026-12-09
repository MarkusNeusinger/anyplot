# anyplot.ai
# network-basic: Basic Network Graph
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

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
const WEIGHT = "weight"                  # role: weight
const SOURCE_GROUP = "source_group"      # role: source_group
const TARGET_GROUP = "target_group"      # role: target_group

# Data: replace this block with your own edge table, for example df = CSV.read("edges.csv", DataFrame)
# Software module dependencies: "source depends on target"; weight 1 = light, 2 = normal, 3 = critical
Random.seed!(42)
layers = Dict(
    "Core" => ["Auth", "Config", "Logger", "Cache", "EventBus"],
    "Data" => ["UserRepo", "OrderRepo", "PaymentRepo", "Schema", "Migrations"],
    "API"  => ["UserAPI", "OrderAPI", "PaymentAPI", "SearchAPI", "NotifyAPI", "Gateway"],
    "UI"   => ["Dashboard", "Checkout", "Profile", "Admin", "Reports", "MobileApp"],
)
layer_of = Dict(m => l for (l, ms) in layers for m in ms)
links = [
    # Core internals
    ("Auth", "Config", 2), ("Auth", "Logger", 2), ("Config", "Cache", 1), ("Auth", "EventBus", 2),
    # Data depends on Core
    ("UserRepo", "Auth", 3), ("UserRepo", "Cache", 1), ("OrderRepo", "Auth", 2),
    ("PaymentRepo", "Auth", 3), ("Schema", "Cache", 1), ("Migrations", "Schema", 2),
    # API depends on Data + Core
    ("UserAPI", "UserRepo", 3), ("UserAPI", "Auth", 2), ("OrderAPI", "OrderRepo", 3),
    ("PaymentAPI", "PaymentRepo", 3), ("SearchAPI", "UserRepo", 2), ("SearchAPI", "OrderRepo", 1),
    ("NotifyAPI", "EventBus", 2), ("Gateway", "UserAPI", 2), ("Gateway", "OrderAPI", 2),
    ("Gateway", "PaymentAPI", 2),
    # UI depends on API
    ("Dashboard", "Gateway", 3), ("Dashboard", "UserAPI", 1), ("Checkout", "OrderAPI", 3),
    ("Checkout", "PaymentAPI", 3), ("Profile", "UserAPI", 2), ("Admin", "Gateway", 2),
    ("Reports", "SearchAPI", 1), ("Reports", "OrderAPI", 2), ("MobileApp", "Gateway", 2),
]
df = DataFrame(
    SOURCE => [l[1] for l in links],
    TARGET => [l[2] for l in links],
    WEIGHT => [l[3] for l in links],
    SOURCE_GROUP => [layer_of[l[1]] for l in links],
    TARGET_GROUP => [layer_of[l[2]] for l in links],
)

# Plot: reads only df and the constants above
# --- Nodes, groups and degrees derived from df --------------------------------
module_names = unique(vec(permutedims(hcat(df[!, SOURCE], df[!, TARGET]))))
n = length(module_names)
node_index = Dict(name => i for (i, name) in enumerate(module_names))
group_of = Dict{String, String}()
for r in eachrow(df)
    group_of[r[SOURCE]] = r[SOURCE_GROUP]
    group_of[r[TARGET]] = r[TARGET_GROUP]
end
group_names = unique([group_of[m] for m in module_names])
group = [findfirst(==(group_of[m]), group_names) for m in module_names]

edge_src = [node_index[s] for s in df[!, SOURCE]]
edge_dst = [node_index[t] for t in df[!, TARGET]]
edge_weight = df[!, WEIGHT]
max_weight = maximum(edge_weight)
edges = collect(zip(edge_src, edge_dst, edge_weight))

degrees = zeros(Int, n)
for (a, b, _) in edges
    degrees[a] += 1
    degrees[b] += 1
end

# --- Force-directed layout (Fruchterman-Reingold, hand-rolled — no
#     NetworkLayout.jl, which is not installed in the CI runtime) -----------
angles = range(0, 2π; length = n + 1)[1:n] .+ randn(n) .* 0.15
radius = 0.4
positions = hcat(0.5 .+ radius .* cos.(angles), 0.5 .+ radius .* sin.(angles))

k = sqrt(1.0 / n)
iterations = 200
for iter in 1:iterations
    disp = zeros(n, 2)
    for i in 1:n, j in 1:n
        i == j && continue
        dx, dy = positions[i, 1] - positions[j, 1], positions[i, 2] - positions[j, 2]
        dist = max(hypot(dx, dy), 0.01)
        force = k^2 / dist
        disp[i, 1] += (dx / dist) * force
        disp[i, 2] += (dy / dist) * force
    end
    for (a, b, _) in edges
        dx, dy = positions[a, 1] - positions[b, 1], positions[a, 2] - positions[b, 2]
        dist = max(hypot(dx, dy), 0.01)
        force = dist^2 / k
        disp[a, 1] -= (dx / dist) * force
        disp[a, 2] -= (dy / dist) * force
        disp[b, 1] += (dx / dist) * force
        disp[b, 2] += (dy / dist) * force
    end
    temperature = 0.1 * (1 - iter / iterations)
    for i in 1:n
        dn = hypot(disp[i, 1], disp[i, 2])
        if dn > 0
            step = min(dn, temperature) / dn
            positions[i, 1] += disp[i, 1] * step
            positions[i, 2] += disp[i, 2] * step
        end
    end
end

pos_min = vec(minimum(positions; dims = 1))
pos_max = vec(maximum(positions; dims = 1))
positions = (positions .- pos_min') ./ (pos_max' .- pos_min') .* 0.86 .+ 0.07

# --- Figure ---------------------------------------------------------------
title_text = "Software Module Dependencies · network-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title            = title_text,
    titlesize        = 20,
    titlecolor       = INK,
    backgroundcolor  = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -0.05, 1.05)
ylims!(ax, -0.11, 1.05)

node_colors = IMPRINT_PALETTE[group]
node_sizes = [26.0 + degrees[i] * 5.0 for i in 1:n]

# Edges drawn per-segment so linewidth/alpha can be keyed to coupling strength
edge_points = Vector{Point2f}(undef, 2 * length(edges))
edge_widths = Vector{Float32}(undef, 2 * length(edges))
edge_colors = Vector{RGBAf}(undef, 2 * length(edges))
for (idx, (a, b, w)) in enumerate(edges)
    edge_points[2idx - 1] = Point2f(positions[a, 1], positions[a, 2])
    edge_points[2idx]     = Point2f(positions[b, 1], positions[b, 2])
    width = 1.2 + w * 0.75
    alpha = 0.28 + w * 0.11
    edge_widths[2idx - 1] = width
    edge_widths[2idx]     = width
    edge_colors[2idx - 1] = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, alpha)
    edge_colors[2idx]     = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, alpha)
end
linesegments!(ax, edge_points; color = edge_colors, linewidth = edge_widths)

scatter!(
    ax, positions[:, 1], positions[:, 2];
    color       = node_colors,
    markersize  = node_sizes,
    strokecolor = PAGE_BG,
    strokewidth = 2.5,
)

# Each label sits on the side of its node that points furthest from the node's
# edges (distances in approximate screen pixels)
candidate_angles = range(0, 2π; length = 9)[1:8]
label_offsets = Vector{Tuple{Float32, Float32}}(undef, n)
label_aligns = Vector{Tuple{Symbol, Symbol}}(undef, n)
for i in 1:n
    gap = node_sizes[i] / 2 + 6
    half_width = 0.0048 * length(module_names[i]) / 2
    clearance = Float64[]
    for c in candidate_angles
        cdx, cdy = cos(c), sin(c)
        # estimated label centre in data units, then its distance to every edge segment
        cx = positions[i, 1] + cdx * gap / 1450 + (cdx > 0.3 ? half_width : cdx < -0.3 ? -half_width : 0.0)
        cy = positions[i, 2] + cdy * (gap + 7) / 730
        nearest = Inf
        for (a, b, _) in edges
            ax_, ay_ = positions[a, 1], positions[a, 2]
            ex, ey = positions[b, 1] - ax_, positions[b, 2] - ay_
            t = clamp(((cx - ax_) * ex + (cy - ay_) * ey) / (ex^2 + ey^2), 0, 1)
            nearest = min(nearest, hypot((cx - ax_ - t * ex) * 1450, (cy - ay_ - t * ey) * 730))
        end
        push!(clearance, nearest)
    end
    best = candidate_angles[argmax(clearance)]
    dx, dy = cos(best), sin(best)
    label_offsets[i] = (Float32(dx * gap), Float32(dy * gap))
    label_aligns[i] = (dx > 0.3 ? :left : dx < -0.3 ? :right : :center, dy > 0.3 ? :bottom : dy < -0.3 ? :top : :center)
end
text!(
    ax, positions[:, 1], positions[:, 2];
    text        = module_names,
    align       = label_aligns,
    fontsize    = 14,
    color       = INK,
    offset      = label_offsets,
)

for (i, name) in enumerate(group_names)
    scatter!(ax, [NaN], [NaN]; color = IMPRINT_PALETTE[i], markersize = 20, label = name)
end
axislegend(ax, "Layer"; position = :lt, backgroundcolor = ELEVATED_BG, labelcolor = INK_SOFT, titlecolor = INK)

text!(
    ax, 0.5, -0.065;
    text     = "Node size ∝ degree · edge width/opacity ∝ coupling strength (1–$(max_weight))",
    align    = (:center, :top),
    fontsize = 12,
    color    = INK_SOFT,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
