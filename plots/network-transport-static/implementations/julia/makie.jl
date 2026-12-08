# anyplot.ai
# network-transport-static: Static Transport Network Diagram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per route type in order of appearance
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE = "Departs from"            # role: source
const TARGET = "Arrives at"              # role: target
const ROUTE_ID = "Route"                 # role: route_id
const DEPARTURE = "Departure"            # role: departure_time
const ARRIVAL = "Arrival"                # role: arrival_time
const SOURCE_X = "Source x"              # role: source_x
const SOURCE_Y = "Source y"              # role: source_y
const TARGET_X = "Target x"              # role: target_x
const TARGET_Y = "Target y"              # role: target_y
const ROUTE_TYPE = "Route type"          # role: route_type

# Data: replace this block with your own table, for example df = CSV.read("timetable.csv", DataFrame)
# Regional rail network: 12 stations, 22 timetabled services on a hand-placed
# schematic (fixed x, y coordinates, no force-directed layout): one express
# trunk (Westbrook–Eastport), one regional line crossing it at Central
# (Highlands–Lakeside) and three local spurs. Every line runs in both directions.
df = let
    coords = Dict(
        "Central" => (0.0, 0.0), "Westfield" => (-5.0, 0.0), "Westbrook" => (-11.0, 0.0),
        "Harbor" => (5.0, 0.0), "Eastport" => (11.0, 0.0), "Northgate" => (0.0, 4.0),
        "Highlands" => (0.0, 7.5), "Riverside" => (0.0, -4.0), "Lakeside" => (0.0, -7.5),
        "Hillcrest" => (7.5, 3.2), "Southgate" => (3.5, -6.5), "Meadowvale" => (-7.5, -3.2),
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
    DataFrame(
        SOURCE => [s[1] for s in services],
        TARGET => [s[2] for s in services],
        ROUTE_ID => [s[3] for s in services],
        DEPARTURE => [s[4] for s in services],
        ARRIVAL => [s[5] for s in services],
        SOURCE_X => [coords[s[1]][1] for s in services],
        SOURCE_Y => [coords[s[1]][2] for s in services],
        TARGET_X => [coords[s[2]][1] for s in services],
        TARGET_Y => [coords[s[2]][2] for s in services],
        ROUTE_TYPE => [s[6] for s in services],
    )
end

# Plot: reads only df and the constants above
# Stations are the distinct values of source and target, drawn at the
# coordinates the table gives; the hub is the station with the most neighbours.
services = dropmissing(df)   # a route with a missing cell cannot be drawn
station_names = unique(String.(vcat(services[!, SOURCE], services[!, TARGET])))
pos = Dict{String, Tuple{Float64, Float64}}()
for row in eachrow(services)
    pos[String(row[SOURCE])] = (Float64(row[SOURCE_X]), Float64(row[SOURCE_Y]))
    pos[String(row[TARGET])] = (Float64(row[TARGET_X]), Float64(row[TARGET_Y]))
end
neighbours = Dict(n => Set(String.(vcat(services[services[!, SOURCE] .== n, TARGET], services[services[!, TARGET] .== n, SOURCE]))) for n in station_names)
degree = Dict(n => length(neighbours[n]) for n in station_names)
max_degree = maximum(values(degree))
inset = Dict(n => degree[n] == max_degree ? 1.0 : 0.65 for n in station_names)         # data units
marker_px = Dict(n => degree[n] == max_degree ? 54 : 36 for n in station_names)        # screen points
route_types = unique(services[!, ROUTE_TYPE])
type_color = Dict(t => IMPRINT_PALETTE[i] for (i, t) in enumerate(route_types))
pair_seen = Set(zip(String.(services[!, SOURCE]), String.(services[!, TARGET])))

# Station labels sit in the free direction: of eight compass directions, the one
# that keeps the widest angle to every line leaving the station.
function label_anchor(name)
    x, y = pos[name]
    line_angles = [atan(pos[n][2] - y, pos[n][1] - x) for n in neighbours[name]]
    angular_gap(a, b) = abs(mod(a - b + pi, 2pi) - pi)
    best = argmax([minimum(angular_gap(a, t * pi / 4) for a in line_angles) for t in 0:7])
    c, s = cos((best - 1) * pi / 4), sin((best - 1) * pi / 4)
    reach = inset[name] + 0.35
    halign = c > 0.3 ? :left : c < -0.3 ? :right : :center
    valign = s > 0.3 ? :bottom : s < -0.3 ? :top : :center
    return (x + reach * c, y + reach * s, halign, valign)
end

# Title: mandated token plus a short descriptive prefix; the font shrinks when
# the full string runs past the ~67-char baseline.
title_str  = "Regional Rail Network · network-transport-static · julia · makie · anyplot.ai"
title_size = round(Int, max(14, 20 * min(1.0, 67 / length(title_str))))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(fig[1, 1], title_str; fontsize = title_size, color = INK, halign = :center)
rowsize!(fig.layout, 1, Fixed(56))

ax = Axis(
    fig[2, 1];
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
all_x = [p[1] for p in values(pos)]
all_y = [p[2] for p in values(pos)]
# The cell is wider than the network, so side margins cost no scale: they keep
# the outermost station labels inside the axes.
XMIN, XMAX = minimum(all_x) - 4.0, maximum(all_x) + 4.0
YMIN, YMAX = minimum(all_y) - 2.0, maximum(all_y) + 2.0
xlims!(ax, XMIN, XMAX)
ylims!(ax, YMIN, YMAX)

# Relative sizing is required: with `aspect = DataAspect()` Makie's default
# Auto sizing collapses the cell to a fraction of the figure.
colsize!(fig.layout, 1, Relative(1.0))
rowsize!(fig.layout, 2, Relative(0.88))

# --- Label collision avoidance ----------------------------------------------
# Every edge label is rotated to align with its edge, so its footprint is a
# rotated rectangle (an oriented bounding box, a NamedTuple here); station
# labels are axis-aligned rectangles anchored by (halign, valign). Sizes come
# from real Makie glyph measurements on this exact axis.
Makie.update_state_before_display!(fig)
p0 = Makie.project(ax.scene, Point2f(0.0, 0.0))
p1 = Makie.project(ax.scene, Point2f(1.0, 0.0))
p2 = Makie.project(ax.scene, Point2f(0.0, 1.0))
px_per_unit_data = (abs(p1[1] - p0[1]) + abs(p0[2] - p2[2])) / 2

function measure_wh(txt, fontsize)
    tmp = text!(ax, 0.0, 0.0; text = txt, fontsize = fontsize, align = (:center, :center), rotation = 0.0)
    Makie.update_state_before_display!(fig)
    bb = Makie.boundingbox(tmp, :pixel)
    delete!(ax, tmp)
    return bb.widths[1] / px_per_unit_data, bb.widths[2] / px_per_unit_data
end

function anchor_center_offset(halign, valign, w, h)
    cx = halign == :left ? w / 2 : halign == :right ? -w / 2 : 0.0
    cy = valign == :bottom ? h / 2 : valign == :top ? -h / 2 : 0.0
    return cx, cy
end

make_obb(cx, cy, hw, hh, ang) = (cx = cx, cy = cy, hw = hw, hh = hh, ang = ang)

obb_axes(o) = ((cos(o.ang), sin(o.ang)), (-sin(o.ang), cos(o.ang)))

function obb_corners(o)
    (ax1, ay1), (ax2, ay2) = obb_axes(o)
    return [
        (o.cx + ax1 * o.hw + ax2 * o.hh, o.cy + ay1 * o.hw + ay2 * o.hh),
        (o.cx - ax1 * o.hw + ax2 * o.hh, o.cy - ay1 * o.hw + ay2 * o.hh),
        (o.cx - ax1 * o.hw - ax2 * o.hh, o.cy - ay1 * o.hw - ay2 * o.hh),
        (o.cx + ax1 * o.hw - ax2 * o.hh, o.cy + ay1 * o.hw - ay2 * o.hh),
    ]
end

project_on(corners, axis) = (minimum(c -> c[1] * axis[1] + c[2] * axis[2], corners),
                             maximum(c -> c[1] * axis[1] + c[2] * axis[2], corners))

function obb_overlap(a, b; margin = 0.0)
    ca, cb = obb_corners(a), obb_corners(b)
    for axis in (obb_axes(a)..., obb_axes(b)...)
        amin, amax = project_on(ca, axis)
        bmin, bmax = project_on(cb, axis)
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

function point_in_obb(p, o)
    (ax1, ay1), (ax2, ay2) = obb_axes(o)
    dx, dy = p[1] - o.cx, p[2] - o.cy
    return abs(dx * ax1 + dy * ay1) <= o.hw && abs(dx * ax2 + dy * ay2) <= o.hh
end

function seg_obb_overlap(p1, p2, o; margin = 0.0)
    oi = make_obb(o.cx, o.cy, o.hw + margin, o.hh + margin, o.ang)
    (point_in_obb(p1, oi) || point_in_obb(p2, oi)) && return true
    corners = obb_corners(oi)
    for i in 1:4
        j = i == 4 ? 1 : i + 1
        seg_intersect(p1, p2, corners[i], corners[j]) && return true
    end
    return false
end

function circle_obb_overlap(cx, cy, r, o; margin = 0.0)
    (ax1, ay1), (ax2, ay2) = obb_axes(o)
    dx, dy = cx - o.cx, cy - o.cy
    u = clamp(dx * ax1 + dy * ay1, -o.hw, o.hw)
    v = clamp(dx * ax2 + dy * ay2, -o.hh, o.hh)
    closest_x, closest_y = o.cx + u * ax1 + v * ax2, o.cy + u * ay1 + v * ay2
    return (closest_x - cx)^2 + (closest_y - cy)^2 <= (r + margin)^2
end

function obb_in_bounds(o, xmin, xmax, ymin, ymax)
    return all(c -> xmin <= c[1] <= xmax && ymin <= c[2] <= ymax, obb_corners(o))
end

# Candidate (lt, offset-multiplier, side) triples for one edge label, tried
# distance-tier by distance-tier: every (endpoint, side) combination at the
# current offset is tried before the offset grows, so a label prefers a
# nearby clear slot over a distant one on its preferred side.
candidate_list(lt_base, dirsign) = [
    (lt, m, side)
    for m in (1.0, 1.3, 1.6, 1.9, 2.2, 2.5, 2.8, 3.1, 3.4, 3.7, 4.0, 4.5, 5.0)
    for lt in (lt_base, 1 - lt_base, 0.5, 0.15, 0.85, 0.05, 0.95)
    for side in (dirsign, -dirsign)
]

# Station-label boxes are placed first — they are fixed, so every edge label
# steers around them. Node markers are a second fixed obstacle class.
anchors = Dict(n => label_anchor(n) for n in station_names)
placed_boxes = []
for n in station_names
    ax_, ay_, halign, valign = anchors[n]
    w, h = measure_wh(n, 15)
    cxoff, cyoff = anchor_center_offset(halign, valign, w, h)
    push!(placed_boxes, make_obb(ax_ + cxoff, ay_ + cyoff, w / 2, h / 2, 0.0))
end
node_circles = [(pos[n][1], pos[n][2], (marker_px[n] / 2) / px_per_unit_data) for n in station_names]

# Edges — an offset parallel line distinguishes each bidirectional pair; every
# edge ends with a direction arrowhead. Lines are drawn immediately; labels are
# placed in a second pass once every line segment is known.
route_geom = []
for row in eachrow(services)
    source, target = String(row[SOURCE]), String(row[TARGET])
    sx, sy = pos[source]
    tx, ty = pos[target]
    dx, dy = tx - sx, ty - sy
    dist   = sqrt(dx^2 + dy^2)
    ux, uy = dx / dist, dy / dist

    # The offset side is anchored to the station pair (alphabetical order), so
    # both directions of a pair land on opposite sides of the same centre line.
    forward  = source < target
    dirsign  = forward ? 1.0 : -1.0
    canon_ux, canon_uy = forward ? (ux, uy) : (-ux, -uy)
    canon_px, canon_py = -canon_uy, canon_ux
    line_off = (target, source) in pair_seen ? 0.80 * dirsign : 0.0
    ox, oy   = canon_px * line_off, canon_py * line_off

    x0, y0 = sx + ox + ux * inset[source], sy + oy + uy * inset[source]
    x1, y1 = tx + ox - ux * inset[target], ty + oy - uy * inset[target]

    col = type_color[row[ROUTE_TYPE]]
    arrows2d!(ax, [x0], [y0], [x1 - x0], [y1 - y0];
              shaftwidth = 2.4, tipwidth = 14, tiplength = 16, color = col)

    # Labels read left to right: flip the rotation into (-pi/2, pi/2]
    ang = atan(dy, dx)
    ang > pi / 2 && (ang -= pi)
    ang < -pi / 2 && (ang += pi)

    txt  = "$(row[ROUTE_ID]) | $(row[DEPARTURE]) → $(row[ARRIVAL])"
    w, h = measure_wh(txt, 13)
    push!(route_geom, (source = source, target = target, x0 = x0, y0 = y0, x1 = x1, y1 = y1,
                       canon_px = canon_px, canon_py = canon_py,
                       dirsign = dirsign, line_off = line_off, ang = ang,
                       txt = txt, w = w, h = h))
end

line_segments = [((g.x0, g.y0), (g.x1, g.y1)) for g in route_geom]

# A label sits near whichever endpoint has fewer other lines converging on it:
# a busy interchange has every spoke close together, a quiet terminus has open
# space for the text. From that start, walk `candidate_list` until a position
# clears every station label, edge label, edge line and node marker.
for g in route_geom
    lt_base = degree[g.target] <= degree[g.source] ? 0.70 : 0.30

    # Track the least-colliding candidate; out-of-bounds candidates are
    # penalised rather than excluded, so a position is always chosen.
    best       = nothing
    best_score = typemax(Int)
    for (lt, mult, side) in candidate_list(lt_base, g.dirsign)
        label_off = (abs(g.line_off) + 0.75) * mult
        mx = g.x0 * (1 - lt) + g.x1 * lt + g.canon_px * label_off * side
        my = g.y0 * (1 - lt) + g.y1 * lt + g.canon_py * label_off * side
        cand = make_obb(mx, my, g.w / 2, g.h / 2, g.ang)
        score = count(b -> obb_overlap(cand, b; margin = 0.08), placed_boxes) +
                count(seg -> seg_obb_overlap(seg[1], seg[2], cand; margin = 0.08), line_segments) +
                count(c -> circle_obb_overlap(c[1], c[2], c[3], cand; margin = 0.08), node_circles) +
                (obb_in_bounds(cand, XMIN, XMAX, YMIN, YMAX) ? 0 : 1000)
        if score < best_score
            best, best_score = cand, score
        end
        best_score == 0 && break
    end
    push!(placed_boxes, best)

    text!(ax, best.cx, best.cy;
          text = g.txt, fontsize = 13, color = INK_SOFT,
          align = (:center, :center), rotation = g.ang)
end

# Nodes — hollow rings so crossing edges stay visible through the marker; the
# hub is enlarged (size, not text, carries the emphasis).
for n in station_names
    x, y = pos[n]
    lx, ly, halign, valign = anchors[n]
    scatter!(ax, [x], [y]; markersize = marker_px[n], color = PAGE_BG, strokecolor = INK, strokewidth = 2.5)
    text!(ax, lx, ly; text = n, fontsize = 15, color = INK, align = (halign, valign))
end

# Legend — route-type key in a row of its own below the diagram, centred so the
# composition stays balanced left to right. The title is the third positional
# argument of Legend.
leg_elements = [LineElement(color = type_color[t], linewidth = 3.5) for t in route_types]
Legend(
    fig[3, 1],
    leg_elements,
    uppercasefirst.(route_types),
    ROUTE_TYPE;
    titlesize       = 14,
    labelsize       = 14,
    titlecolor      = INK,
    labelcolor      = INK_SOFT,
    framevisible    = false,
    backgroundcolor = :transparent,
    orientation     = :horizontal,
    titleposition   = :left,
    tellwidth       = false,
    halign          = :center,
    patchsize       = (30, 10),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
