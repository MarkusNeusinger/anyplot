# anyplot.ai
# map-street-network: City Street Network Map by Road Class
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Road classes from the lowest to the highest: drawn in this order, so higher classes lie on top
const ROAD_CLASSES = ["residential", "tertiary", "secondary", "primary"]
const ROAD_WIDTH = Dict("residential" => 0.9, "tertiary" => 1.8, "secondary" => 3.0, "primary" => 4.6)
# Area classes with their semantic Imprint colours: water is blue, parks are green
const AREA_COLOR = Dict("water" => IMPRINT_PALETTE[3], "park" => IMPRINT_PALETTE[1])
const AREA_ALPHA = THEME == "light" ? 0.26 : 0.34

# Columns: set these to your table's column names
const FEATURE = "Feature"                  # role: feature_id
const VERTEX = "Vertex order"              # role: vertex_order
const EAST = "East (m)"                    # role: x_m
const NORTH = "North (m)"                  # role: y_m
const FEATURE_CLASS = "Feature class"      # role: feature_class

# Data: replace this block with your own table, for example df = CSV.read("streets.csv", DataFrame)
# An invented town of about 3 km by 3 km: a walled old town around a castle mound inside a
# ring road on the line of the former walls, radial main roads, an axis-aligned grid quarter,
# a newer rotated grid in the east, a river with three bridges and curved streets south of it.
Random.seed!(7)
center = (1650.0, 1800.0)
ring_r = 500.0
river_y(x) = 640 + 170 * sin(2pi * x / 2700 + 0.5)
river_half = 60.0
mound = [(center[1] + 120 + 95 * cos(a) * (1 + 0.12 * sin(3a)), center[2] - 60 + 80 * sin(a)) for a in range(0, 2pi; length = 40)[1:(end - 1)]]
museum_park = [(420.0, 2380.0), (720.0, 2380.0), (720.0, 2620.0), (420.0, 2620.0)]
riverside_park = [(x, river_y(x) + river_half + 15) for x in 2050:50:2900]
append!(riverside_park, [(x, river_y(x) + river_half + 150 + 60 * sin(x / 160)) for x in 2900:-50:2050])

in_poly(poly, p) = begin  # even-odd point-in-polygon test
    c = false
    for i in eachindex(poly)
        a, b = poly[i], poly[mod1(i + 1, length(poly))]
        if (a[2] > p[2]) != (b[2] > p[2]) && p[1] < a[1] + (p[2] - a[2]) * (b[1] - a[1]) / (b[2] - a[2])
            c = !c
        end
    end
    c
end
ring_rad(a) = ring_r * (1 + 0.04 * sin(3a))
ring_at(a) = (center[1] + ring_rad(a) * cos(a), center[2] + ring_rad(a) * sin(a))
# Outside the ring, with a few meters' overlap so a street that ends at the ring crosses it
outside_ring(p) = hypot(p[1] - center[1], p[2] - center[2]) > ring_rad(atan(p[2] - center[2], p[1] - center[1])) - 6
on_land(p) = 0 <= p[1] <= 3000 && 0 <= p[2] <= 3000 && abs(p[2] - river_y(p[1])) > river_half + 12 &&
    !in_poly(museum_park, p) && !in_poly(riverside_park, p) && !in_poly(mound, p)

# North of the river, side streets end on the riverside road (its offset is river_half + 30),
# crossing it by a meter or two so the join has no gap and no stub runs past it
north_of_road(p) = p[2] > river_y(p[1]) + river_half + 28.5
run_length(r) = sum((hypot(r[i + 1][1] - r[i][1], r[i + 1][2] - r[i][2]) for i in 1:(length(r) - 1)); init = 0.0)

# Walk a dense line and keep the runs where keep(p) holds; each run becomes one street
function clip(pts, keep; step = 4.0)
    runs, cur = Vector{Vector{NTuple{2, Float64}}}(), NTuple{2, Float64}[]
    for i in 1:(length(pts) - 1)
        a, b = pts[i], pts[i + 1]
        n = max(1, ceil(Int, hypot(b[1] - a[1], b[2] - a[2]) / step))
        for k in 0:(n - 1)
            p = (a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n)
            if keep(p)
                (k == 0 || isempty(cur)) ? push!(cur, p) : nothing
            elseif !isempty(cur)
                push!(cur, p)
                run_length(cur) >= 20 && push!(runs, cur)
                cur = NTuple{2, Float64}[]
            end
        end
        keep(b) && !isempty(cur) && push!(cur, b)
    end
    run_length(cur) >= 20 && push!(runs, cur)
    runs
end

streets = Tuple{Vector{NTuple{2, Float64}}, String}[]
add_street!(pts, cls, keep) = foreach(r -> push!(streets, (r, cls)), clip(pts, keep))

# Ring road on the line of the former town walls
push!(streets, ([ring_at(a) for a in range(0, 2pi; length = 73)], "secondary"))

# Radial main roads leave the ring; the three southern ones bridge the river
for deg in (30, 100, 165, 230, 270, 315)
    a = deg2rad(deg)
    pts = [ring_at(a)]
    for s in 100:100:3200
        b = a + 0.06 * sin(s / 500 + deg)
        push!(pts, ring_at(b) .+ (s * cos(b), s * sin(b)))
    end
    add_street!(pts, "primary", p -> 0 <= p[1] <= 3000 && 0 <= p[2] <= 3000)
end

# Old town: short, bent lanes between jittered nodes inside the ring
# Concentric layers of jittered nodes; lanes run along a layer and link each node to the
# nearest node of the layer inside it, and the outer layer to the ring road
layers = [[center]]
for r in 80:70:430
    n = round(Int, 2pi * r / 75)
    off = rand() * 2pi
    layer = NTuple{2, Float64}[]
    for k in 1:n
        a = off + 2pi * k / n + 0.1 * randn()
        p = (center[1] + (r + 12 * randn()) * cos(a), center[2] + (r + 12 * randn()) * sin(a))
        !in_poly(mound, p) && push!(layer, p)
    end
    push!(layers, layer)
end
push!(layers, [ring_at(a) for a in range(0, 2pi; length = 37)[1:(end - 1)]])
nearest(p, cands) = cands[argmin([hypot(c[1] - p[1], c[2] - p[2]) for c in cands])]
lanes = Tuple{NTuple{2, Float64}, NTuple{2, Float64}}[]
for l in 2:length(layers)
    layer = layers[l]
    for (k, p) in enumerate(layer)
        l < length(layers) && rand() < 0.7 && push!(lanes, (p, layer[mod1(k + 1, length(layer))]))
        (l < length(layers) || isodd(k)) && push!(lanes, (p, nearest(p, layers[l - 1])))
    end
end
for (a, b) in lanes
    m = ((a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
    len = hypot(b[1] - a[1], b[2] - a[2])
    bend = 0.12 * len * randn()
    mid = (m[1] - bend * (b[2] - a[2]) / len, m[2] + bend * (b[1] - a[1]) / len)
    in_poly(mound, mid) && continue
    push!(streets, ([a, mid, b], rand() < 0.12 ? "tertiary" : "residential"))
end

# Grid quarter around the old town, west of the boundary street at x = 2350
grid_keep(p) = on_land(p) && north_of_road(p) && p[1] <= 2356 && outside_ring(p)
for (k, x) in enumerate(40:85:2300)
    add_street!([(x, 0.0), (x, 3000.0)], k % 5 == 3 ? "tertiary" : "residential", grid_keep)
end
for (k, y) in enumerate(800:85:2980)
    add_street!([(0.0, y), (2356.0, y)], k % 5 == 3 ? "tertiary" : "residential", grid_keep)
end
add_street!([(2350.0, 0.0), (2350.0, 3000.0)], "tertiary", p -> on_land(p) && north_of_road(p))

# Newer rotated grid in the east
rot = deg2rad(28)
east_keep(p) = on_land(p) && north_of_road(p) && p[1] >= 2344 && outside_ring(p)
for u in -1900:100:1900, (dx, dy) in ((cos(rot), sin(rot)), (-sin(rot), cos(rot)))
    o = (2700 + u * dy, 1700 - u * dx)
    add_street!([o .- (2200 * dx, 2200 * dy), o .+ (2200 * dx, 2200 * dy)], abs(u) % 500 == 0 ? "tertiary" : "residential", east_keep)
end

# Riverside road and curved streets south of the river
push!(streets, ([(x, river_y(x) + river_half + 30) for x in 0:50:3000], "secondary"))
south_keep(p) = on_land(p) && p[2] < river_y(p[1])
for off in (90, 190, 300, 420, 550)
    add_street!([(x, river_y(x) - river_half - off * (1 + 0.15 * sin(x / 300))) for x in 0:40:3000], off == 300 ? "tertiary" : "residential", south_keep)
end
for x0 in 40:130:2960
    xs = x0 + 12 * randn()
    add_street!([(xs + 0.0, 0.0), (xs + 0.0, river_y(xs) - river_half - 13)], "residential", south_keep)
end

# Streets that cross share a vertex: insert every crossing point into both streets
pts_list = [copy(s[1]) for s in streets]
extra = [Tuple{Int, Float64, NTuple{2, Float64}}[] for _ in pts_list]
bbox = [(minimum(first.(p)), maximum(first.(p)), minimum(last.(p)), maximum(last.(p))) for p in pts_list]
for i in eachindex(pts_list), j in (i + 1):length(pts_list)
    bi, bj = bbox[i], bbox[j]
    (bi[2] < bj[1] || bj[2] < bi[1] || bi[4] < bj[3] || bj[4] < bi[3]) && continue
    p, q = pts_list[i], pts_list[j]
    for s in 1:(length(p) - 1), t in 1:(length(q) - 1)
        a, b, c, d = p[s], p[s + 1], q[t], q[t + 1]
        den = (b[1] - a[1]) * (d[2] - c[2]) - (b[2] - a[2]) * (d[1] - c[1])
        abs(den) < 1.0e-9 && continue
        u = ((c[1] - a[1]) * (d[2] - c[2]) - (c[2] - a[2]) * (d[1] - c[1])) / den
        v = ((c[1] - a[1]) * (b[2] - a[2]) - (c[2] - a[2]) * (b[1] - a[1])) / den
        (0 < u < 1 && 0 < v < 1) || continue
        x = (a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2]))
        push!(extra[i], (s, u, x))
        push!(extra[j], (t, v, x))
    end
end

rows = NamedTuple[]
fid = 0
for (k, (pts, cls)) in enumerate(streets)
    ins = sort(extra[k])
    full = NTuple{2, Float64}[]
    for s in eachindex(pts)
        push!(full, pts[s])
        for (seg, _, x) in ins
            seg == s && push!(full, x)
        end
    end
    full = [round.(p; digits = 1) for p in full]
    full = full[[i == 1 || full[i] != full[i - 1] for i in eachindex(full)]]
    # Long roads are split into ways of up to 25 vertices that share their end vertex
    for start in 1:24:max(1, length(full) - 1)
        piece = full[start:min(start + 24, length(full))]
        length(piece) < 2 && continue
        global fid += 1
        for (o, p) in enumerate(piece)
            push!(rows, (f = fid, o = o, x = p[1], y = p[2], c = cls))
        end
    end
end

river = vcat([(x, river_y(x) + river_half) for x in -20.0:30:3020], [(x, river_y(x) - river_half) for x in 3020.0:-30:-20])
for (poly, cls) in ((river, "water"), (museum_park, "park"), (riverside_park, "park"), (mound, "park"))
    global fid += 1
    for (o, p) in enumerate(poly)
        push!(rows, (f = fid, o = o, x = round(p[1]; digits = 1), y = round(p[2]; digits = 1), c = cls))
    end
end

df = DataFrame(
    FEATURE => [r.f for r in rows],
    VERTEX => [r.o for r in rows],
    EAST => [r.x for r in rows],
    NORTH => [r.y for r in rows],
    FEATURE_CLASS => [r.c for r in rows],
)

# Plot: reads only df and the constants above
features = groupby(sort(dropmissing(df, [FEATURE, VERTEX, EAST, NORTH, FEATURE_CLASS]), [FEATURE, VERTEX]), FEATURE; sort = false)
feature_class = [first(g[!, FEATURE_CLASS]) for g in features]
area_classes = [c for c in unique(feature_class) if haskey(AREA_COLOR, c)]
road_classes = vcat(
    [c for c in unique(feature_class) if !haskey(AREA_COLOR, c) && !(c in ROAD_CLASSES)],
    [c for c in ROAD_CLASSES if c in feature_class],
)
road_width(c) = get(ROAD_WIDTH, c, minimum(values(ROAD_WIDTH)))
area_color(c) = RGBAf(AREA_COLOR[c], AREA_ALPHA)

xmin, xmax = extrema(skipmissing(df[!, EAST]))
ymin, ymax = extrema(skipmissing(df[!, NORTH]))
map_span = max(xmax - xmin, ymax - ymin)

title = "Invented Town of Veldmark · map-street-network · julia · makie · anyplot.ai"
fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    subtitle = "An invented town generated in code with a fixed seed: an old town inside a ring road on its former walls, radial main roads, two grid quarters and a river with three bridges",
    subtitlesize = 12,
    subtitlecolor = INK_SOFT,
    aspect = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

# Water and parks first, as quiet fills below the streets
for (g, c) in zip(features, feature_class)
    haskey(AREA_COLOR, c) || continue
    poly!(ax, Point2f.(g[!, EAST], g[!, NORTH]); color = area_color(c), strokewidth = 0)
end

# Streets of one class form one line with NaN breaks; higher classes are drawn last, on top
for c in road_classes
    xs, ys = Float64[], Float64[]
    for (g, gc) in zip(features, feature_class)
        gc == c || continue
        append!(xs, g[!, EAST], [NaN])
        append!(ys, g[!, NORTH], [NaN])
    end
    lines!(ax, xs, ys; color = INK, linewidth = road_width(c), linecap = :round, joinstyle = :round)
end

# Scale bar: a round length near a sixth of the map's width, in a free strip below the map
raw_len = map_span / 6
bar_unit = 10.0^floor(log10(raw_len))
bar = maximum(m * bar_unit for m in (1, 2, 5) if m * bar_unit <= raw_len)
x0, y0 = xmin + map_span * 0.03, ymin - map_span * 0.05
poly!(ax, Rect2f(x0 - map_span * 0.015, y0 - map_span * 0.02, bar + map_span * 0.03, map_span * 0.065); color = ELEVATED_BG, strokecolor = RGBAf(INK, 0.25), strokewidth = 1)
lines!(ax, [x0, x0, x0 + bar, x0 + bar], [y0 + map_span * 0.008, y0, y0, y0 + map_span * 0.008]; color = INK, linewidth = 2.5)
text!(ax, x0 + bar / 2, y0 + map_span * 0.01; text = bar >= 1000 ? "$(round(bar / 1000; digits = 1)) km" : "$(round(Int, bar)) m", align = (:center, :bottom), fontsize = 13, color = INK)
limits!(ax, xmin - map_span * 0.01, xmax + map_span * 0.01, ymin - map_span * 0.09, ymax + map_span * 0.01)

# Key: road classes by line width (highest first), area classes by colour
road_items = [LineElement(color = INK, linewidth = road_width(c)) for c in reverse(road_classes)]
area_items = [PolyElement(color = area_color(c), strokewidth = 0) for c in area_classes]
Legend(
    fig[2, 1],
    [road_items, area_items],
    [titlecase.(reverse(road_classes)), titlecase.(area_classes)],
    ["Road class", "Area"];
    orientation = :horizontal,
    titleposition = :left,
    nbanks = 1,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK_SOFT,
    titlecolor = INK,
    labelsize = 13,
    titlesize = 14,
    patchsize = (34, 16),
    colgap = 18,
    groupgap = 40,
)
rowgap!(fig.layout, 1, 8)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
