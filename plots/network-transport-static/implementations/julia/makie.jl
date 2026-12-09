# anyplot.ai
# network-transport-static: Static Transport Network Diagram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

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
const SOURCE = "source"                  # role: source
const TARGET = "target"                  # role: target
const ROUTE_ID = "route_id"              # role: route_id
const DEPARTURE = "departure_time"       # role: departure_time
const ARRIVAL = "arrival_time"           # role: arrival_time
const SOURCE_X = "source_x"              # role: source_x
const SOURCE_Y = "source_y"              # role: source_y
const TARGET_X = "target_x"              # role: target_x
const TARGET_Y = "target_y"              # role: target_y
const ROUTE_TYPE = "route_type"          # role: route_type

# Data: replace this block with your own table, for example df = CSV.read("routes.csv", DataFrame)
# Regional rail network, 12 stations and 22 services. Station coordinates are a
# hand-placed schematic (fixed, never a layout algorithm); every line segment
# runs in both directions, so each pair is drawn as two offset parallel edges.
stations = Dict(
    "Central" => (0.0, 0.0), "Westfield" => (-5.0, 0.0), "Westbrook" => (-11.0, 0.0),
    "Harbor" => (5.0, 0.0), "Eastport" => (11.0, 0.0), "Northgate" => (0.0, 4.0),
    "Highlands" => (0.0, 7.5), "Riverside" => (0.0, -4.0), "Lakeside" => (0.0, -7.5),
    "Hillcrest" => (7.5, 3.2), "Southgate" => (6.5, -6.0), "Meadowvale" => (-7.5, -3.2),
)
services = [
    ("Westbrook", "Westfield", "EX 1", "08:00", "08:14", "express"),
    ("Westfield", "Westbrook", "EX 2", "08:20", "08:34", "express"),
    ("Westfield", "Central", "EX 3", "08:14", "08:26", "express"),
    ("Central", "Westfield", "EX 4", "08:34", "08:46", "express"),
    ("Central", "Harbor", "EX 5", "08:26", "08:38", "express"),
    ("Harbor", "Central", "EX 6", "08:46", "08:58", "express"),
    ("Harbor", "Eastport", "EX 7", "08:38", "08:52", "express"),
    ("Eastport", "Harbor", "EX 8", "08:58", "09:12", "express"),
    ("Northgate", "Central", "RE 1", "08:05", "08:20", "regional"),
    ("Central", "Northgate", "RE 2", "08:25", "08:40", "regional"),
    ("Central", "Riverside", "RE 3", "08:10", "08:25", "regional"),
    ("Riverside", "Central", "RE 4", "08:30", "08:45", "regional"),
    ("Highlands", "Northgate", "RE 5", "07:45", "08:05", "regional"),
    ("Northgate", "Highlands", "RE 6", "08:40", "09:00", "regional"),
    ("Riverside", "Lakeside", "RE 7", "08:45", "09:05", "regional"),
    ("Lakeside", "Riverside", "RE 8", "07:40", "08:00", "regional"),
    ("Harbor", "Hillcrest", "LO 1", "08:40", "08:55", "local"),
    ("Hillcrest", "Harbor", "LO 2", "09:00", "09:15", "local"),
    ("Riverside", "Southgate", "LO 3", "08:48", "09:02", "local"),
    ("Southgate", "Riverside", "LO 4", "07:50", "08:04", "local"),
    ("Westfield", "Meadowvale", "LO 5", "08:16", "08:30", "local"),
    ("Meadowvale", "Westfield", "LO 6", "08:50", "09:04", "local"),
]
df = DataFrame(
    SOURCE => [s[1] for s in services],
    TARGET => [s[2] for s in services],
    ROUTE_ID => [s[3] for s in services],
    DEPARTURE => [s[4] for s in services],
    ARRIVAL => [s[5] for s in services],
    SOURCE_X => [stations[s[1]][1] for s in services],
    SOURCE_Y => [stations[s[1]][2] for s in services],
    TARGET_X => [stations[s[2]][1] for s in services],
    TARGET_Y => [stations[s[2]][2] for s in services],
    ROUTE_TYPE => [s[6] for s in services],
)

# Plot: reads only df and the constants above
# Stations, route types and their order come from df; a route with a missing cell cannot be drawn
rows = dropmissing(df, [SOURCE, TARGET, SOURCE_X, SOURCE_Y, TARGET_X, TARGET_Y, ROUTE_ID, DEPARTURE, ARRIVAL, ROUTE_TYPE])
names_all = unique(vcat(rows[!, SOURCE], rows[!, TARGET]))
station_xy = Dict{String, Tuple{Float64, Float64}}()
for row in eachrow(rows)
    station_xy[row[SOURCE]] = (row[SOURCE_X], row[SOURCE_Y])
    station_xy[row[TARGET]] = (row[TARGET_X], row[TARGET_Y])
end
route_types = unique(rows[!, ROUTE_TYPE])
type_color = Dict(t => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, t) in enumerate(route_types))
neighbours = Dict(n => unique(vcat(rows[rows[!, SOURCE] .== n, TARGET], rows[rows[!, TARGET] .== n, SOURCE])) for n in names_all)
max_degree = maximum(length(v) for v in values(neighbours))

xs_all = [station_xy[n][1] for n in names_all]
ys_all = [station_xy[n][2] for n in names_all]
XMIN, XMAX = minimum(xs_all) - 2.8, maximum(xs_all) + 2.8
YMIN, YMAX = minimum(ys_all) - 1.8, maximum(ys_all) + 1.8

title_str  = "Regional Rail Network · network-transport-static · julia · makie · anyplot.ai"
title_size = round(Int, max(14, 20 * min(1.0, 67 / length(title_str))))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
Label(fig[0, 1], title_str; fontsize = title_size, color = INK, halign = :center)
rowsize!(fig.layout, 0, Fixed(70))

ax = Axis(
    fig[1, 1];
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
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
xlims!(ax, XMIN, XMAX)
ylims!(ax, YMIN, YMAX)
# Makie's default Auto sizing collapses a DataAspect cell, so it is explicit.
colsize!(fig.layout, 1, Relative(1.0))
rowsize!(fig.layout, 1, Relative(1.0))

# Real glyph extents, measured on this exact axis, drive the label placement.
Makie.update_state_before_display!(fig)
p0 = Makie.project(ax.scene, Point2f(0.0, 0.0))
p1 = Makie.project(ax.scene, Point2f(1.0, 0.0))
p2 = Makie.project(ax.scene, Point2f(0.0, 1.0))
PX_PER_UNIT = (abs(p1[1] - p0[1]) + abs(p0[2] - p2[2])) / 2

function measure_wh(txt, fontsize)
    tmp = text!(ax, 0.0, 0.0; text = txt, fontsize = fontsize, align = (:center, :center), rotation = 0.0)
    Makie.update_state_before_display!(fig)
    bb = Makie.boundingbox(tmp, :pixel)
    delete!(ax, tmp)
    return bb.widths[1] / PX_PER_UNIT, bb.widths[2] / PX_PER_UNIT
end

# Oriented bounding boxes: rotated edge labels and axis-aligned station labels
struct OBB
    cx::Float64
    cy::Float64
    hw::Float64
    hh::Float64
    ang::Float64
end

obb_axes(o::OBB) = ((cos(o.ang), sin(o.ang)), (-sin(o.ang), cos(o.ang)))

function obb_corners(o::OBB)
    (ax1, ay1), (ax2, ay2) = obb_axes(o)
    return [
        (o.cx + ax1 * o.hw + ax2 * o.hh, o.cy + ay1 * o.hw + ay2 * o.hh),
        (o.cx - ax1 * o.hw + ax2 * o.hh, o.cy - ay1 * o.hw + ay2 * o.hh),
        (o.cx - ax1 * o.hw - ax2 * o.hh, o.cy - ay1 * o.hw - ay2 * o.hh),
        (o.cx + ax1 * o.hw - ax2 * o.hh, o.cy + ay1 * o.hw - ay2 * o.hh),
    ]
end

proj_range(corners, axis) = (minimum(c -> c[1] * axis[1] + c[2] * axis[2], corners),
                             maximum(c -> c[1] * axis[1] + c[2] * axis[2], corners))

function obb_overlap(a::OBB, b::OBB; margin = 0.0)
    ca, cb = obb_corners(a), obb_corners(b)
    for axis in (obb_axes(a)..., obb_axes(b)...)
        amin, amax = proj_range(ca, axis)
        bmin, bmax = proj_range(cb, axis)
        (amax + margin < bmin || bmax + margin < amin) && return false
    end
    return true
end

cross2(ax, ay, bx, by) = ax * by - ay * bx

function seg_intersect(p1, p2, p3, p4)
    d1 = cross2(p4[1] - p3[1], p4[2] - p3[2], p1[1] - p3[1], p1[2] - p3[2])
    d2 = cross2(p4[1] - p3[1], p4[2] - p3[2], p2[1] - p3[1], p2[2] - p3[2])
    d3 = cross2(p2[1] - p1[1], p2[2] - p1[2], p3[1] - p1[1], p3[2] - p1[2])
    d4 = cross2(p2[1] - p1[1], p2[2] - p1[2], p4[1] - p1[1], p4[2] - p1[2])
    return ((d1 > 0) != (d2 > 0)) && ((d3 > 0) != (d4 > 0))
end

function point_in_obb(p, o::OBB)
    (ax1, ay1), (ax2, ay2) = obb_axes(o)
    dx, dy = p[1] - o.cx, p[2] - o.cy
    return abs(dx * ax1 + dy * ay1) <= o.hw && abs(dx * ax2 + dy * ay2) <= o.hh
end

function seg_obb_overlap(p1, p2, o::OBB; margin = 0.0)
    oi = OBB(o.cx, o.cy, o.hw + margin, o.hh + margin, o.ang)
    (point_in_obb(p1, oi) || point_in_obb(p2, oi)) && return true
    corners = obb_corners(oi)
    for i in 1:4
        j = i == 4 ? 1 : i + 1
        seg_intersect(p1, p2, corners[i], corners[j]) && return true
    end
    return false
end

function circle_obb_overlap(cx, cy, r, o::OBB; margin = 0.0)
    (ax1, ay1), (ax2, ay2) = obb_axes(o)
    dx, dy = cx - o.cx, cy - o.cy
    u = clamp(dx * ax1 + dy * ay1, -o.hw, o.hw)
    v = clamp(dx * ax2 + dy * ay2, -o.hh, o.hh)
    closest_x, closest_y = o.cx + u * ax1 + v * ax2, o.cy + u * ay1 + v * ay2
    return (closest_x - cx)^2 + (closest_y - cy)^2 <= (r + margin)^2
end

function obb_in_bounds(o::OBB, xmin, xmax, ymin, ymax)
    return all(c -> xmin <= c[1] <= xmax && ymin <= c[2] <= ymax, obb_corners(o))
end

# Station rings (hollow, so crossing edges stay visible); the hub is larger.
ring_ms = Dict(n => length(neighbours[n]) == max_degree ? 54 : 36 for n in names_all)
ring_r = Dict(n => (ring_ms[n] / 2 + 1.25) / PX_PER_UNIT for n in names_all)

# Station labels sit in the free direction: the one farthest from every route
# leaving the station, tried in 16 directions around the ring.
label_boxes = OBB[]
label_spec = Dict{String, NamedTuple}()
for n in names_all
    x, y = station_xy[n]
    spokes = [atan(station_xy[m][2] - y, station_xy[m][1] - x) for m in neighbours[n]]
    gap(t, a) = abs(mod(t - a + pi, 2pi) - pi)
    cands = [2pi * k / 16 for k in 0:15]
    best_t = argmax(t -> minimum(gap(t, a) for a in spokes) + 0.02 * sin(t), cands)
    halign = cos(best_t) > 0.35 ? :left : cos(best_t) < -0.35 ? :right : :center
    valign = sin(best_t) > 0.35 ? :bottom : sin(best_t) < -0.35 ? :top : :center
    d = ring_r[n] + 0.12
    lx, ly = x + d * cos(best_t), y + d * sin(best_t)
    w, h = measure_wh(n, 15)
    cx = halign == :left ? w / 2 : halign == :right ? -w / 2 : 0.0
    cy = valign == :bottom ? h / 2 : valign == :top ? -h / 2 : 0.0
    push!(label_boxes, OBB(lx + cx, ly + cy, w / 2, h / 2, 0.0))
    label_spec[n] = (x = lx, y = ly, halign = halign, valign = valign)
end
placed_boxes = copy(label_boxes)
node_circles = [(station_xy[n][1], station_xy[n][2], ring_r[n]) for n in names_all]

# Edges: each direction of a pair is an offset parallel line that runs from the
# source ring to the destination ring and ends in an arrowhead on the ring.
LINE_OFF = 0.30
n_routes = nrow(rows)
x0s, y0s, x1s, y1s = zeros(n_routes), zeros(n_routes), zeros(n_routes), zeros(n_routes)
for (i, row) in enumerate(eachrow(rows))
    sx, sy = station_xy[row[SOURCE]]
    tx, ty = station_xy[row[TARGET]]
    dist = hypot(tx - sx, ty - sy)
    ux, uy = (tx - sx) / dist, (ty - sy) / dist
    has_pair = any(rows[!, SOURCE] .== row[TARGET] .&& rows[!, TARGET] .== row[SOURCE])
    off = has_pair ? LINE_OFF : 0.0
    # right-hand side of the travel direction, so the two directions separate
    ox, oy = uy * off, -ux * off
    rs, rt = ring_r[row[SOURCE]], ring_r[row[TARGET]]
    ds = sqrt(max(rs^2 - off^2, 0.0))
    dt = sqrt(max(rt^2 - off^2, 0.0))
    x0s[i], y0s[i] = sx + ox + ux * ds, sy + oy + uy * ds
    x1s[i], y1s[i] = tx + ox - ux * dt, ty + oy - uy * dt
end
edge_colors = [type_color[t] for t in rows[!, ROUTE_TYPE]]
arrows2d!(ax, x0s, y0s, x1s, y1s; argmode = :endpoint, color = edge_colors,
          shaftwidth = 2.4, tipwidth = 11, tiplength = 12)

# Edge labels follow their own line, on its outer side (away from the opposite
# direction), at the first position that clears stations, rings and lines.
line_segments = [((x0s[i], y0s[i]), (x1s[i], y1s[i])) for i in 1:n_routes]
for (i, row) in enumerate(eachrow(rows))
    sx, sy = station_xy[row[SOURCE]]
    tx, ty = station_xy[row[TARGET]]
    ux, uy = (tx - sx) / hypot(tx - sx, ty - sy), (ty - sy) / hypot(tx - sx, ty - sy)
    ang = atan(uy, ux)
    ang > pi / 2 && (ang -= pi)
    ang < -pi / 2 && (ang += pi)
    nx, ny = uy, -ux  # outer side: the same side the line was offset to
    txt = "$(row[ROUTE_ID])\n$(row[DEPARTURE]) → $(row[ARRIVAL])"
    w, h = measure_wh(txt, 13)
    k_src = length(neighbours[row[SOURCE]])
    k_tgt = length(neighbours[row[TARGET]])
    lt_base = k_tgt <= k_src ? 0.68 : 0.32
    best, best_score = nothing, typemax(Int)
    for m in (0.0, 0.25, 0.5, 0.9, 1.4), lt in (lt_base, 1 - lt_base, 0.5, 0.42, 0.58, 0.35, 0.65, 0.28, 0.72, 0.22, 0.78)
        d = LINE_OFF + h / 2 + 0.10 + m
        mx = x0s[i] * (1 - lt) + x1s[i] * lt + nx * (d - LINE_OFF)
        my = y0s[i] * (1 - lt) + y1s[i] * lt + ny * (d - LINE_OFF)
        cand = OBB(mx, my, w / 2, h / 2, ang)
        score = count(b -> obb_overlap(cand, b; margin = 0.06), placed_boxes) +
                count(s -> seg_obb_overlap(s[1], s[2], cand; margin = 0.04), line_segments) +
                count(c -> circle_obb_overlap(c[1], c[2], c[3], cand; margin = 0.06), node_circles) +
                (obb_in_bounds(cand, XMIN, XMAX, YMIN, YMAX) ? 0 : 1000)
        if score < best_score
            best, best_score = cand, score
        end
        best_score == 0 && break
    end
    push!(placed_boxes, best)
    text!(ax, best.cx, best.cy; text = txt, fontsize = 13, color = INK_SOFT,
          align = (:center, :center), rotation = ang)
end

for n in names_all
    x, y = station_xy[n]
    scatter!(ax, [x], [y]; markersize = ring_ms[n], color = PAGE_BG, strokecolor = INK, strokewidth = 2.5)
    ls = label_spec[n]
    text!(ax, ls.x, ls.y; text = n, fontsize = 15, color = INK, align = (ls.halign, ls.valign))
end

# Legend: route-type color key in the empty top-right corner of the network
leg_elements = [LineElement(color = type_color[t], linewidth = 3.5) for t in route_types]
leg_labels = [uppercasefirst(t) for t in route_types]
axislegend(ax, leg_elements, leg_labels, "Route type";
           position = :rt, titlesize = 14, labelsize = 13, titlecolor = INK, labelcolor = INK_SOFT,
           framevisible = false, patchsize = (26, 10), margin = (10, 10, 10, 10))

save("plot-$(THEME).png", fig; px_per_unit = 2)
