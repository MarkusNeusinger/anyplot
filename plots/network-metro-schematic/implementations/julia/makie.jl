# anyplot.ai
# network-metro-schematic: Schematic Metro Map with Lines and Interchanges
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Statistics

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: one colour per line, in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const STROKE_PX = 8.0      # line stroke width in figure px
const LABEL_SIZE = 13      # station name size in figure px
const DIRECTIONS = [Point2d(cos(a), sin(a)) for a in (0:7) .* (pi / 4)]

vlen(v) = sqrt(v[1]^2 + v[2]^2)
unitvec(p, q) = (q - p) / vlen(q - p)
perp(d) = Point2d(-d[2], d[1])

# Shift a polyline sideways by one offset per segment: miter joins at bends, a short step where collinear
function offset_path(pts, offs)
    dirs = [unitvec(pts[i], pts[i + 1]) for i in 1:(length(pts) - 1)]
    out = [Point2d[] for _ in pts]
    push!(out[1], pts[1] + offs[1] * perp(dirs[1]))
    for i in 2:(length(pts) - 1)
        p1 = pts[i] + offs[i - 1] * perp(dirs[i - 1])
        p2 = pts[i] + offs[i] * perp(dirs[i])
        d1, d2 = dirs[i - 1], dirs[i]
        turn = d1[1] * d2[2] - d1[2] * d2[1]
        if abs(turn) < 1e-6
            push!(out[i], p1)
            p1 != p2 && push!(out[i], p2)
        else
            t = ((p2 - p1)[1] * d2[2] - (p2 - p1)[2] * d2[1]) / turn
            push!(out[i], p1 + t * d1)
        end
    end
    push!(out[end], pts[end] + offs[end] * perp(dirs[end]))
    return out
end

# Columns: set these to your table's column names
const LINE = "Care pathway"        # role: line
const STOP_ORDER = "Stop order"    # role: stop_order
const STATION = "Department"       # role: station
const GRID_X = "Grid x"            # role: x
const GRID_Y = "Grid y"            # role: y

# Data: replace this block with your own table, for example df = CSV.read("network.csv", DataFrame)
routes = [
    "Cardiac Line" => [
        ("West Entrance", 0, 8), ("Pre-op Assessment", 2, 8), ("Cardiology", 4, 8), ("ECG Suite", 6, 6),
        ("Radiology", 8, 6), ("Laboratory", 10, 6), ("Main Atrium", 12, 6), ("Cath Lab", 14, 6),
        ("Coronary Care", 16, 6), ("Cardiac Surgery", 18, 8),
    ],
    "Oncology Line" => [
        ("South Entrance", 0, 2), ("Phlebotomy", 2, 2), ("Oncology Clinic", 4, 2), ("Radiotherapy", 6, 2),
        ("Chemotherapy Suite", 8, 2), ("Clinical Trials Unit", 10, 2), ("Day Surgery", 12, 2),
        ("Haematology", 14, 2), ("Palliative Care", 16, 0),
    ],
    "Surgical Line" => [
        ("North Entrance", 12, 12), ("Admissions", 12, 10), ("Anaesthetics", 12, 8), ("Main Atrium", 12, 6),
        ("Theatres", 12, 4), ("Day Surgery", 12, 2), ("", 12, 1), ("Surgical Wards", 13, 0),
    ],
    "Outpatient Line" => [
        ("Outpatient Reception", 2, 12), ("Physiotherapy", 2, 10), ("Pre-op Assessment", 2, 8),
        ("Eye Clinic", 2, 6), ("Dermatology", 2, 4), ("Phlebotomy", 2, 2), ("Hospital Pharmacy", 4, 0),
    ],
    "Emergency Line" => [
        ("Ambulance Bay", 6, 12), ("Triage", 6, 10), ("Resuscitation", 6, 8), ("Radiology", 8, 6),
        ("Laboratory", 10, 6), ("Main Atrium", 12, 6), ("Acute Medical Unit", 14, 4),
        ("Intensive Care", 16, 4), ("Step-down Ward", 18, 4),
    ],
]
rows = [(line, order, stop...) for (line, stops) in routes for (order, stop) in enumerate(stops)]
df = DataFrame(
    LINE => getindex.(rows, 1),
    STOP_ORDER => getindex.(rows, 2),
    STATION => getindex.(rows, 3),
    GRID_X => getindex.(rows, 4),
    GRID_Y => getindex.(rows, 5),
)

# Plot: reads only df and the constants above
network = dropmissing(df, [LINE, STOP_ORDER, GRID_X, GRID_Y])
line_names = string.(unique(network[!, LINE]))
line_colours = IMPRINT_PALETTE[mod1.(eachindex(line_names), length(IMPRINT_PALETTE))]
paths = Dict{String, Vector{Point2d}}()
names_on = Dict{String, Vector{String}}()
for name in line_names
    run = sort(network[string.(network[!, LINE]) .== name, :], STOP_ORDER)
    pts = Point2d.(run[!, GRID_X], run[!, GRID_Y])
    keep = [i == 1 || pts[i] != pts[i - 1] for i in eachindex(pts)]
    paths[name] = pts[keep]
    names_on[name] = string.(coalesce.(run[!, STATION], ""))[keep]
end

# Grid unit and the extent of the network
all_pts = reduce(vcat, values(paths))
seg_lengths = [vlen(p[i + 1] - p[i]) for p in values(paths) for i in 1:(length(p) - 1)]
grid_unit = isempty(seg_lengths) ? 1.0 : median(seg_lengths)
xs, ys = first.(all_pts), last.(all_pts)
x_lo, x_hi = minimum(xs) - 0.8 * grid_unit, maximum(xs) + 1.2 * grid_unit
y_lo, y_hi = minimum(ys) - 0.35 * grid_unit, maximum(ys) + 0.35 * grid_unit

title = "Hospital Care Pathways · network-metro-schematic · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlegap = 14,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
    limits = (x_lo, x_hi, y_lo, y_hi),
)
hidedecorations!(ax)
hidespines!(ax)

interchange_marker = MarkerElement(
    marker = :circle, markersize = 17, color = PAGE_BG, strokecolor = INK, strokewidth = 2.5,
)
Legend(
    fig[1, 2],
    [[LineElement(color = c, linewidth = STROKE_PX) for c in line_colours], [interchange_marker]],
    [line_names, ["Change between pathways"]],
    [LINE, "Departments"];
    framevisible = false,
    titlecolor = INK,
    labelcolor = INK_SOFT,
    titlesize = 15,
    labelsize = 13,
    patchsize = (34, 18),
    gridshalign = :left,
    titlehalign = :left,
)
colgap!(fig.layout, 1, 20)
px_per_unit = ax.scene.viewport[].widths[1] / (x_hi - x_lo)

# Shared track: lines on the same segment run side by side, ordered as in the table
seg_key(p, q) = Tuple(p) < Tuple(q) ? (Tuple(p), Tuple(q)) : (Tuple(q), Tuple(p))
bundles = Dict{Any, Vector{String}}()
bundle_dir = Dict{Any, Point2d}()
for name in line_names, i in 1:(length(paths[name]) - 1)
    key = seg_key(paths[name][i], paths[name][i + 1])
    push!(get!(bundles, key, String[]), name)
    get!(bundle_dir, key, unitvec(paths[name][i], paths[name][i + 1]))
end
track_gap = 1.15 * STROKE_PX / px_per_unit

station_points = Dict{String, Vector{Point2d}}()
station_lines = Dict{String, Vector{String}}()
station_normal = Dict{String, Point2d}()
drawn_points = Point2d[]
for (k, name) in enumerate(line_names)
    pts = paths[name]
    if length(pts) < 2
        shifted = [[p] for p in pts]
        normals = [Point2d(0, 1) for _ in pts]
    else
        offs = map(1:(length(pts) - 1)) do i
            key = seg_key(pts[i], pts[i + 1])
            members = bundles[key]
            side = sum(unitvec(pts[i], pts[i + 1]) .* bundle_dir[key]) < 0 ? -1 : 1
            side * (findfirst(==(name), members) - (length(members) + 1) / 2) * track_gap
        end
        shifted = offset_path(pts, offs)
        dirs = [unitvec(pts[i], pts[i + 1]) for i in 1:(length(pts) - 1)]
        normals = map(eachindex(pts)) do i
            n = perp(dirs[clamp(i - 1, 1, end)]) + perp(dirs[clamp(i, 1, end)])
            vlen(n) < 1e-6 ? perp(dirs[clamp(i, 1, end)]) : n / vlen(n)
        end
        stroke = reduce(vcat, shifted)
        lines!(ax, stroke; color = line_colours[k], linewidth = STROKE_PX, joinstyle = :miter, linecap = :round)
        for i in 1:(length(stroke) - 1)
            steps = max(1, ceil(Int, vlen(stroke[i + 1] - stroke[i]) / (0.12 * grid_unit)))
            append!(drawn_points, [stroke[i] + (stroke[i + 1] - stroke[i]) * (s / steps) for s in 0:steps])
        end
    end
    for (i, station) in enumerate(names_on[name])
        isempty(station) && continue
        append!(get!(station_points, station, Point2d[]), shifted[i])
        push!(get!(station_lines, station, String[]), name)
        station_normal[station] = normals[i]
    end
end

# Stations: interchanges get one page-filled capsule over all their lines, the others a tick in line colour
station_order = filter(!isempty, unique(string.(coalesce.(network[!, STATION], ""))))
station_order = filter(s -> haskey(station_points, s), station_order)
is_interchange = Dict(s => length(unique(station_lines[s])) > 1 for s in station_order)
symbol_px = 2.5 * STROKE_PX
placed_boxes = NTuple{4, Float64}[]
overlaps(a, b) = a[1] < b[2] && b[1] < a[2] && a[3] < b[4] && b[3] < a[4]
for station in sort(station_order; by = s -> !is_interchange[s])
    pts = station_points[station]
    centre = Point2d(mean(first.(pts)), mean(last.(pts)))
    normal = station_normal[station]
    w = 0.56 * LABEL_SIZE * length(station) / px_per_unit
    h = 1.3 * LABEL_SIZE / px_per_unit
    best = nothing
    for v in DIRECTIONS
        reach = maximum(sum((p - centre) .* v) for p in pts) +
            ((is_interchange[station] ? symbol_px / 2 : 1.5 * STROKE_PX) + 5) / px_per_unit
        anchor = centre + reach * v
        ha = v[1] > 0.38 ? :left : v[1] < -0.38 ? :right : :center
        va = v[2] > 0.38 ? :bottom : v[2] < -0.38 ? :top : :center
        x0 = ha == :left ? anchor[1] : ha == :right ? anchor[1] - w : anchor[1] - w / 2
        y0 = va == :bottom ? anchor[2] : va == :top ? anchor[2] - h : anchor[2] - h / 2
        box = (x0, x0 + w, y0, y0 + h)
        pad = 0.6 * STROKE_PX / px_per_unit
        hits = count(p -> box[1] - pad < p[1] < box[2] + pad && box[3] - pad < p[2] < box[4] + pad, drawn_points)
        clash = count(b -> overlaps(box, b), placed_boxes)
        outside = box[1] < x_lo || box[2] > x_hi || box[3] < y_lo || box[4] > y_hi
        bias = is_interchange[station] ? 0.2 * abs(v[2]) : 1 - abs(sum(v .* normal))
        cost = 4 * hits + 60 * clash + 60 * outside + bias
        if best === nothing || cost < best[1]
            best = (cost, v, anchor, (ha, va), box)
        end
    end
    _, v, anchor, align, box = best
    push!(placed_boxes, box)
    if is_interchange[station]
        far = [(a, b) for a in pts for b in pts]
        a, b = far[argmax([vlen(q - p) for (p, q) in far])]
        if vlen(b - a) * px_per_unit < 1
            scatter!(ax, [centre]; marker = :circle, markersize = symbol_px, color = PAGE_BG, strokecolor = INK, strokewidth = 2.5)
        else
            lines!(ax, [a, b]; color = INK, linewidth = symbol_px, linecap = :round)
            lines!(ax, [a, b]; color = PAGE_BG, linewidth = symbol_px - 5, linecap = :round)
        end
    else
        side = sum(v .* normal) >= 0 ? normal : -normal
        colour = line_colours[findfirst(==(station_lines[station][1]), line_names)]
        lines!(ax, [centre, centre + side * (1.5 * STROKE_PX / px_per_unit)]; color = colour, linewidth = 0.8 * STROKE_PX)
    end
    text!(
        ax, anchor;
        text = station, align = align, fontsize = LABEL_SIZE,
        color = is_interchange[station] ? INK : INK_SOFT,
        font = is_interchange[station] ? :bold : :regular,
    )
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
