# anyplot.ai
# curve-hype-maturity: Technology Hype Curve with Maturity Phases
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 85/100 | Created: 2026-12-25

using CairoMakie
using Makie
using DataFrames
using Colors

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: the year classes are ordered, so they take steps of the sequential marks ramp
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Constants
const YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
const CLASS_MARKERS = [:circle, :rect, :utriangle, :diamond, :pentagon, :hexagon]
const PHASE_NAMES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
const PHASE_LIMITS = [0.12, 0.28, 0.47, 0.78]  # limits between the phases along the time axis
# Hype curve: a narrow bell for the peak on top of a slow logistic rise to the plateau
hype_curve(t) = 0.05 + 0.85 * exp(-((t - 0.20) / 0.075)^2) + 0.45 / (1 + exp(-(t - 0.62) / 0.07))

# Columns: set these to your table's column names
const TECHNOLOGY = "Technology"              # role: technology
const POSITION = "Position along the curve"  # role: position
const YEARS = "Years to plateau"             # role: years_to_plateau

# Data: replace this block with your own table, for example df = CSV.read("hype.csv", DataFrame)
df = DataFrame(
    TECHNOLOGY => [
        "Brain-computer study aids", "Holographic lecturers",
        "AI essay feedback", "Generative AI tutors", "Virtual reality field trips", "Metaverse campuses",
        "Automated exam proctoring", "Massive open online courses", "Learning analytics dashboards",
        "Adaptive practice platforms", "Flipped classroom video", "Open digital textbooks", "Peer assessment tools",
        "Lecture capture", "Classroom response systems",
    ],
    POSITION => [0.04, 0.085, 0.155, 0.19, 0.225, 0.255, 0.315, 0.37, 0.43, 0.53, 0.60, 0.67, 0.735, 0.84, 0.93],
    YEARS => [
        "Over 10 years", "Over 10 years",
        "2 to 5 years", "5 to 10 years", "5 to 10 years", "Over 10 years",
        "2 to 5 years", "2 to 5 years", "5 to 10 years",
        "2 to 5 years", "Under 2 years", "5 to 10 years", "Under 2 years",
        "Under 2 years", "Under 2 years",
    ],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [TECHNOLOGY, POSITION, YEARS])
pos_scale = max(1.0, maximum(rows[!, POSITION]))  # positions are shares of the time axis
t_pts = Float64.(rows[!, POSITION]) ./ pos_scale
y_pts = hype_curve.(t_pts)
tech_names = string.(rows[!, TECHNOLOGY])
levels = vcat(YEAR_CLASSES, setdiff(unique(string.(rows[!, YEARS])), YEAR_CLASSES))
class_idx = [findfirst(==(string(c)), levels) for c in rows[!, YEARS]]
steps = [(k - 1) / max(length(levels) - 1, 1) for k in eachindex(levels)]
class_colors = [ANYPLOT_SEQ_MARKS[s] for s in steps]
class_markers = [CLASS_MARKERS[mod1(k, length(CLASS_MARKERS))] for k in eachindex(levels)]

t_curve = range(0, 1; length = 2000)
y_curve = hype_curve.(t_curve)
XLO, XHI = -0.02, 1.02
YLO, YHI = minimum(y_curve) - 0.12, maximum(y_curve) * 1.22
phase_edges = vcat(0.0, PHASE_LIMITS, 1.0)
phase_centers = [(phase_edges[k] + phase_edges[k + 1]) / 2 for k in eachindex(PHASE_NAMES)]

title = "Hype Curve of Teaching Technologies · curve-hype-maturity · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlefont = :regular,
    xlabel = "Time",
    ylabel = "Expectations",
    xlabelsize = 17,
    ylabelsize = 17,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticks = (phase_centers, PHASE_NAMES),
    xticklabelsize = 16,
    xticklabelcolor = INK,
    xticksvisible = false,
    yticksvisible = false,
    yticklabelsvisible = false,
    xgridvisible = false,
    ygridvisible = false,
    xminorgridvisible = false,
    yminorgridvisible = false,
    backgroundcolor = PAGE_BG,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    topspinevisible = false,
    rightspinevisible = false,
    limits = (XLO, XHI, YLO, YHI),
)

vlines!(ax, PHASE_LIMITS; color = INK_MUTED, linewidth = 1)
lines!(ax, collect(t_curve), y_curve; color = INK_SOFT, linewidth = 3)

Legend(
    fig[1, 2],
    [MarkerElement(color = class_colors[k], marker = class_markers[k], markersize = 18,
                   strokecolor = PAGE_BG, strokewidth = 1.5) for k in eachindex(levels)],
    levels,
    YEARS;
    titlesize = 16,
    labelsize = 15,
    titlecolor = INK,
    labelcolor = INK,
    backgroundcolor = ELEVATED_BG,
    framecolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    padding = (14, 14, 12, 12),
    rowgap = 8,
    valign = :center,
)
colgap!(fig.layout, 1, 24)

note = "Positions are illustrative assessments"
text!(ax, 0.985, 0.025; text = note, space = :relative, align = (:right, :bottom),
      fontsize = 13, color = INK_SOFT, font = :italic)

# Label placement in screen units: each name goes to the nearest spot clear of the curve, markers and other labels
vp = ax.scene.viewport[]
pw, ph = vp.widths
to_px(x, y) = ((x - XLO) / (XHI - XLO) * pw, (y - YLO) / (YHI - YLO) * ph)
to_data(u, v) = (XLO + u / pw * (XHI - XLO), YLO + v / ph * (YHI - YLO))
LABEL_SIZE = 15
MARKER_SIZE = 20
radius = MARKER_SIZE / 2 + 3
PAD = 4
text_box(s) = (0.5 * LABEL_SIZE * maximum(length.(split(s, '\n'))) + 2PAD, 1.25 * LABEL_SIZE * length(split(s, '\n')) + 2PAD)
box_point_dist(b, p) = hypot(max(b[1] - p[1], 0, p[1] - b[3]), max(b[2] - p[2], 0, p[2] - b[4]))
boxes_overlap(a, b) = a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4]
cross(o, a, b) = (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1])
segs_cross(p1, p2, q1, q2) = cross(p1, p2, q1) * cross(p1, p2, q2) < 0 && cross(q1, q2, p1) * cross(q1, q2, p2) < 0
function seg_point_dist(a, b, p)
    d = (b[1] - a[1], b[2] - a[2])
    s = clamp(((p[1] - a[1]) * d[1] + (p[2] - a[2]) * d[2]) / max(d[1]^2 + d[2]^2, 1e-9), 0, 1)
    hypot(a[1] + s * d[1] - p[1], a[2] + s * d[2] - p[2])
end
seg_hits_box(a, b, box) = box_point_dist(box, a) < 1 || box_point_dist(box, b) < 1 ||
    segs_cross(a, b, (box[1], box[2]), (box[3], box[4])) || segs_cross(a, b, (box[1], box[4]), (box[3], box[2]))
two_lines(s) = begin
    gaps = findall(==(' '), s)
    isempty(gaps) ? s : (g = gaps[argmin(abs.(gaps .- length(s) / 2))]; s[1:g - 1] * "\n" * s[g + 1:end])
end

curve_px = [to_px(t, y) for (t, y) in zip(t_curve, y_curve)]
marker_px = [to_px(t, y) for (t, y) in zip(t_pts, y_pts)]
nw, nh = text_box(note) .* (13 / LABEL_SIZE)
note_box = (0.985 * pw - nw - 6, 0.025 * ph - 4, 0.985 * pw + 6, 0.025 * ph + nh + 4)
directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
distances = [14, 30, 55, 85, 120, 160, 210, 270]
placed_boxes = Any[note_box]
placed_leaders = Any[]
label_text = similar(tech_names)
label_anchor = Vector{Tuple{Float64, Float64}}(undef, length(tech_names))
label_align = fill(:left, length(tech_names))
leader_lines = Pair{Point2f, Point2f}[]

for i in sortperm(t_pts)
    m = marker_px[i]
    best_cost, best = Inf, nothing
    for s in unique([tech_names[i], two_lines(tech_names[i])]), (dx, dy) in directions, d in distances
        w, h = text_box(s)
        u = (dx, dy) ./ hypot(dx, dy)
        ax_ = m[1] + u[1] * d
        ay_ = m[2] + u[2] * d
        x0 = dx > 0 ? ax_ : dx < 0 ? ax_ - w : ax_ - w / 2
        y0 = dy > 0 ? ay_ : dy < 0 ? ay_ - h : ay_ - h / 2
        b = (x0, y0, x0 + w, y0 + h)
        hits = 0
        hits += (b[1] < 4 || b[2] < 4 || b[3] > pw - 4 || b[4] > ph - 4) ? 5 : 0
        hits += count(p -> box_point_dist(b, p) < 5, curve_px) > 0 ? 3 : 0
        hits += count(p -> box_point_dist(b, p) < radius + 2, marker_px)
        hits += count(pb -> boxes_overlap(b, pb), placed_boxes)
        hits += count(l -> seg_hits_box(l[1], l[2], b), placed_leaders)
        target = (clamp(m[1], b[1], b[3]), clamp(m[2], b[2], b[4]))
        leader = hypot((target .- m)...) > radius + 10 ? (m .+ (target .- m) ./ hypot((target .- m)...) .* radius, target) : nothing
        if leader !== nothing
            hits += count(j -> j != i && seg_point_dist(leader..., marker_px[j]) < radius, eachindex(marker_px))
            hits += count(l -> segs_cross(leader..., l...), placed_leaders)
            hits += count(pb -> seg_hits_box(leader..., pb), placed_boxes)
        end
        cost = d + (s == tech_names[i] ? 0 : 25) + 1000 * hits
        if cost < best_cost
            best_cost, best = cost, (s, b, leader, dx)
        end
    end
    s, b, l, dx = best
    push!(placed_boxes, b)
    label_text[i] = s
    label_align[i] = dx < 0 ? :right : dx > 0 ? :left : :center
    label_anchor[i] = to_data(dx < 0 ? b[3] - PAD : dx > 0 ? b[1] + PAD : (b[1] + b[3]) / 2, b[2] + PAD)
    if l !== nothing
        push!(placed_leaders, l)
        push!(leader_lines, Point2f(to_data(l[1]...)) => Point2f(to_data(l[2]...)))
    end
end

linesegments!(ax, leader_lines; color = INK_MUTED, linewidth = 1)
for k in eachindex(levels)
    idx = findall(==(k), class_idx)
    isempty(idx) && continue
    scatter!(ax, t_pts[idx], y_pts[idx]; color = class_colors[k], marker = class_markers[k],
             markersize = MARKER_SIZE, strokecolor = PAGE_BG, strokewidth = 1.5)
end
for i in eachindex(label_text)
    text!(ax, label_anchor[i]...; text = label_text[i], align = (label_align[i], :bottom),
          fontsize = LABEL_SIZE, color = INK, justification = label_align[i])
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
