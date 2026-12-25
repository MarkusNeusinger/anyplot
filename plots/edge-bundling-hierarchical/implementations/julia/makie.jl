# anyplot.ai
# edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per genre in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const BUNDLING = 0.85      # bundling strength: 0 draws straight lines, 1 follows the hierarchy fully
const LINK_ALPHA = 0.38    # translucency of each link, so dense bundles read darker
const GROUP_RADIUS = 0.45  # radius of the group control points on the path leaf, group, center, group, leaf

# Uniform cubic B-spline through the control points, clamped so it starts and ends on them
function bspline(points, steps = 20)
    q = vcat(fill(points[1], 2), points, fill(points[end], 2))
    curve = Point2f[]
    for i in 1:(length(q) - 3), t in range(0, 1; length = steps)
        b = ((1 - t)^3, 3t^3 - 6t^2 + 4, -3t^3 + 3t^2 + 3t + 1, t^3) ./ 6
        push!(curve, b[1] * q[i] + b[2] * q[i + 1] + b[3] * q[i + 2] + b[4] * q[i + 3])
    end
    return curve
end

# Columns: set these to your table's column names
const SOURCE = "Inviting artist"                    # role: source
const SOURCE_GROUP = "Inviting genre"        # role: source_group
const TARGET = "Guest artist"              # role: target
const TARGET_GROUP = "Guest genre"  # role: target_group
const WEIGHT = "Guest tracks"              # role: weight

# Data: replace this block with your own table, for example df = CSV.read("guest_appearances.csv", DataFrame)
Random.seed!(42)
roster = [
    "Jazz" => ["Odile Brask", "Teo Marchetti", "Nkem Afolabi", "Juno Halvorsen", "Rafe Okonjo", "Siv Lindqvist", "Calder Moss"],
    "Soul" => ["Delphine Ware", "Ezra Holloway", "Mavis Tredwell", "Kofi Ansah", "Lulu Barrette", "Otis Fenwick", "Gia Marlowe"],
    "Hip-Hop" => ["Kid Saffron", "Rook Valdez", "MC Tamarind", "Lexi Quartz", "Dray Orlov", "Jinx Mahone", "Nova Kessler"],
    "Electronic" => ["Vektorhaus", "Pale Static", "Lumen Drift", "Okta Bloom", "Neon Fjord", "Sable Echo", "Glasswerk"],
    "Pop" => ["Mira Solenne", "Jasper Vale", "Tilly Arden", "Ronan Pike", "Ivy Castell", "Bea Lomond", "Zane Corrigan"],
    "Folk" => ["Hollis Fenn", "Wren Ashby", "Elsie Marrow", "Abel Thorne", "Ruth Calloway", "Fen & Fiddle", "Owen Larkspur"],
    "Classical" => ["Aurelia Strand", "Kasimir Volk", "Noor Halabi", "Ilse Brandauer", "Viktor Seles", "Hana Okubo", "Lorcan Reyes"],
]
# chance that an artist of the row genre invites an artist of the column genre (genres in roster order);
# the matrix is not symmetric: Soul and Pop invite far more often than they are invited back
affinity = [
    0.14 0.05 0.03 0.01 0.01 0.01 0.03
    0.30 0.14 0.10 0.02 0.04 0.01 0.01
    0.04 0.16 0.14 0.05 0.03 0.00 0.00
    0.01 0.01 0.12 0.14 0.06 0.01 0.02
    0.01 0.05 0.22 0.12 0.14 0.04 0.01
    0.01 0.01 0.00 0.01 0.12 0.14 0.06
    0.03 0.00 0.00 0.04 0.01 0.01 0.12
]
artists = [(name, g, genre) for (g, (genre, names)) in enumerate(roster) for name in names]
rows = NamedTuple[]
for i in eachindex(artists), j in eachindex(artists)
    i == j && continue
    src, dst = artists[i], artists[j]
    rand() < affinity[src[2], dst[2]] || continue
    push!(rows, (s = src[1], sg = src[3], t = dst[1], tg = dst[3], w = rand(1:5)))
end
df = DataFrame(
    SOURCE => [r.s for r in rows],
    SOURCE_GROUP => [r.sg for r in rows],
    TARGET => [r.t for r in rows],
    TARGET_GROUP => [r.tg for r in rows],
    WEIGHT => [r.w for r in rows],
)

# Plot: reads only df and the constants above
links = dropmissing(df, [SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP])

# Leaves in group order, sorted by name inside each group; the first group seen for a leaf is its group
leaf_names = vcat(links[!, SOURCE], links[!, TARGET])
leaf_groups = vcat(links[!, SOURCE_GROUP], links[!, TARGET_GROUP])
leaf_group = Dict()
for (leaf, g) in zip(leaf_names, leaf_groups)
    haskey(leaf_group, leaf) || (leaf_group[leaf] = g)
end
groups = unique(leaf_group[l] for l in unique(leaf_names))
# every arc is named, so past the eighth genre the colours repeat instead of failing
group_color = Dict(g => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, g) in enumerate(groups))
leaves = vcat([sort(unique(filter(l -> leaf_group[l] == g, leaf_names))) for g in groups]...)

# Angles around the circle, clockwise from the top, with an empty gap of two slots after each group
gap_slots = 2
slot = 2π / (length(leaves) + gap_slots * length(groups))
leaf_slot = [findfirst(==(leaf), leaves) - 1 + gap_slots * (findfirst(==(leaf_group[leaf]), groups) - 1) for leaf in leaves]
leaf_angle = Dict(leaf => π / 2 - s * slot for (leaf, s) in zip(leaves, leaf_slot))
group_angle = Dict(g => mean(leaf_angle[l] for l in leaves if leaf_group[l] == g) for g in groups)
on_circle(θ, r = 1.0) = Point2f(r * cos(θ), r * sin(θ))

# Link widths from the weight; a missing weight draws the thinnest link
weights = Float64.(coalesce.(links[!, WEIGHT], NaN))
w_lo, w_hi = extrema(filter(!isnan, weights))
link_width(w) = isnan(w) ? 0.8 : 0.8 + 3.2 * (w - w_lo) / max(w_hi - w_lo, eps())

title = "Guest Appearances by Genre · edge-bundling-hierarchical · julia · makie · anyplot.ai"
fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    subtitle = "Links take the color of the inviting artist's genre",
    subtitlecolor = INK_SOFT,
    subtitlesize = 16,
    titlesize = round(Int, 20 * 67 / length(title)),
    titlecolor = INK,
    titlegap = 16,
    aspect = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

# Links, thin ones first so strong collaborations stay on top
for k in sortperm(weights; by = w -> isnan(w) ? -Inf : w)
    s, t = links[k, SOURCE], links[k, TARGET]
    sg, tg = leaf_group[s], leaf_group[t]
    p_start, p_end = on_circle(leaf_angle[s]), on_circle(leaf_angle[t])
    path = sg == tg ?
        [p_start, on_circle(group_angle[sg], GROUP_RADIUS), p_end] :
        [p_start, on_circle(group_angle[sg], GROUP_RADIUS), Point2f(0, 0), on_circle(group_angle[tg], GROUP_RADIUS), p_end]
    n = length(path) - 1
    path = [BUNDLING * p + (1 - BUNDLING) * (p_start + (i - 1) / n * (p_end - p_start)) for (i, p) in enumerate(path)]
    lines!(ax, bspline(path); color = (group_color[sg], LINK_ALPHA), linewidth = link_width(weights[k]))
end

# Group arcs, leaf dots and leaf names standing outside the circle along the radius
for g in groups
    θs = [leaf_angle[l] for l in leaves if leaf_group[l] == g]
    arc = [on_circle(θ, 1.035) for θ in range(maximum(θs) + 0.4slot, minimum(θs) - 0.4slot; length = 40)]
    lines!(ax, arc; color = group_color[g], linewidth = 6)
end
scatter!(ax, [on_circle(leaf_angle[l]) for l in leaves]; color = [group_color[leaf_group[l]] for l in leaves],
    markersize = 9, strokecolor = PAGE_BG, strokewidth = 1)
for l in leaves
    θ = leaf_angle[l]
    right = cos(θ) >= 0
    text!(ax, on_circle(θ, 1.07); text = string(l), rotation = right ? θ : θ + π,
        align = (right ? :left : :right, :center), fontsize = 12, color = INK_SOFT)
end

# Group names beyond the longest leaf name, at the middle of each arc
label_radius = 1.12 + 0.022 * maximum(length.(string.(leaves)))
for g in groups
    θ = group_angle[g]
    halign = abs(cos(θ)) < 0.2 ? :center : (cos(θ) > 0 ? :left : :right)
    valign = abs(sin(θ)) < 0.2 ? :center : (sin(θ) > 0 ? :bottom : :top)
    text!(ax, on_circle(θ, label_radius); text = string(g), align = (halign, valign), fontsize = 17,
        font = :bold, color = group_color[g])
end
lim = label_radius + 0.26
limits!(ax, -lim, lim, -lim, lim)

# Width key for the weight column
widths = unique(round.(Int, quantile(filter(!isnan, weights), [0, 0.5, 1])))
axislegend(ax, [LineElement(color = INK_SOFT, linewidth = link_width(w)) for w in widths], string.(widths), WEIGHT;
    position = :rb, framevisible = false, labelcolor = INK_SOFT, titlecolor = INK, labelsize = 12, titlesize = 13,
    backgroundcolor = PAGE_BG)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
