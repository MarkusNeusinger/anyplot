# anyplot.ai
# flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const START, PROCESS, DECISION, END_STEP = "start", "process", "decision", "end"  # flowchart step types
const STEP_TYPES = [START, PROCESS, DECISION, END_STEP]  # position in this list = Imprint colour
const TEXT_SIZE = 19                 # shape text, in data units
const CHAR_W = 0.52 * TEXT_SIZE      # average glyph width of the default sans font
const LINE_H = 1.3 * TEXT_SIZE
const WRAP_AT = 16                  # a longer text breaks onto two lines at its middle space
const GAP_V = 62                     # free space between two rows, room for an arrow and its answer
const GAP_H = 96                     # free space between two columns

# Break a long text onto two lines at the space nearest its middle
function wrap_text(s)
    spaces = findall(==(' '), s)
    (length(s) <= WRAP_AT || isempty(spaces)) && return s
    cut = spaces[argmin(abs.(spaces .- ncodeunits(s) / 2))]
    return s[1:prevind(s, cut)] * "\n" * s[nextind(s, cut):end]
end

# Outline of a shape of size (w, h) centred on c: stadium, diamond or rectangle
function shape_outline(shape, c, w, h)
    shape == :diamond && return Point2f[(c[1], c[2] + h / 2), (c[1] + w / 2, c[2]), (c[1], c[2] - h / 2), (c[1] - w / 2, c[2])]
    shape == :rect && return Point2f[(c[1] - w / 2, c[2] - h / 2), (c[1] + w / 2, c[2] - h / 2), (c[1] + w / 2, c[2] + h / 2), (c[1] - w / 2, c[2] + h / 2)]
    r, arc = h / 2, range(-π / 2, π / 2; length = 32)
    return vcat([Point2f(c[1] + w / 2 - r + r * cos(t), c[2] + r * sin(t)) for t in arc],
                [Point2f(c[1] - w / 2 + r - r * cos(t), c[2] - r * sin(t)) for t in arc])
end

# Columns: set these to your table's column names
const STEP_ID = "Step ID"            # role: step_id
const LABEL = "Step text"            # role: label
const STEP_TYPE = "Step type"        # role: step_type
const NEXT_STEP = "Next step"        # role: next_step
const EXIT_LABEL = "Exit answer"     # role: exit_label
const ROW = "Row"                    # role: row
const COLUMN = "Column"              # role: column

# Data: replace this block with your own table, for example df = CSV.read("flow.csv", DataFrame)
# Intake of a blood sample in a hospital laboratory, one row per arrow and one per end
df = DataFrame(
    STEP_ID    => ["S1", "S2", "S3", "S3", "S4", "S5", "S5", "S6", "S7", "S7", "S8", "S9", "S10", "S11", "S12"],
    LABEL      => ["Blood sample arrives", "Scan the tube barcode", "Barcode readable?", "Barcode readable?",
                   "Check the sample quality", "Sample usable?", "Sample usable?", "Run the analyzer",
                   "Control values in range?", "Control values in range?", "Result released", "Enter the patient ID by hand",
                   "Request a new sample", "Sample rejected", "Recalibrate the analyzer"],
    STEP_TYPE  => ["start", "process", "decision", "decision", "process", "decision", "decision", "process",
                   "decision", "decision", "end", "process", "process", "end", "process"],
    NEXT_STEP  => ["S2", "S3", "S4", "S9", "S5", "S6", "S10", "S7", "S8", "S12", missing, "S4", "S11", missing, "S6"],
    EXIT_LABEL => [missing, missing, "yes", "no", missing, "yes", "no", missing, "yes", "no", missing, missing,
                   missing, missing, missing],
    ROW        => [1, 2, 3, 3, 4, 5, 5, 6, 7, 7, 8, 3, 5, 6, 7],
    COLUMN     => [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 1, 1, 3],
)

# Plot: reads only df and the constants above
ids = unique(string.(skipmissing(df[!, STEP_ID])))
first_row = Dict(id => findfirst(isequal(id), df[!, STEP_ID]) for id in ids)
step_text = Dict(id => wrap_text(string(coalesce(df[first_row[id], LABEL], ""))) for id in ids)
step_kind = Dict(id => lowercase(strip(string(coalesce(df[first_row[id], STEP_TYPE], PROCESS)))) for id in ids)
kinds = unique(vcat(STEP_TYPES, [step_kind[id] for id in ids]))
kind_color = Dict(k => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, k) in enumerate(kinds))
kind_shape = Dict(k => k == DECISION ? :diamond : k in (START, END_STEP) ? :stadium : :rect for k in kinds)

# One size per step type, large enough for the longest text of that type
text_extent(t) = (maximum(length.(split(t, '\n'))) * CHAR_W, length(split(t, '\n')) * LINE_H)
shape_size = Dict{String, Tuple{Float64, Float64}}()
for k in unique(values(step_kind))
    tw = maximum(text_extent(step_text[id])[1] for id in ids if step_kind[id] == k)
    th = maximum(text_extent(step_text[id])[2] for id in ids if step_kind[id] == k)
    shape_size[k] = kind_shape[k] == :diamond ? (2tw + 28, 2th + 14) :
                    kind_shape[k] == :stadium ? (tw + th + 44, th + 22) : (tw + 40, th + 24)
end
size_of(id) = shape_size[step_kind[id]]

# Grid places from the row and column ranks; a step without them goes into an extra column
placed = [id for id in ids if !ismissing(df[first_row[id], ROW]) && !ismissing(df[first_row[id], COLUMN])]
row_levels = sort(unique([df[first_row[id], ROW] for id in placed]))
col_levels = sort(unique([df[first_row[id], COLUMN] for id in placed]))
grid = Dict(id => id in placed ?
    (findfirst(==(df[first_row[id], ROW]), row_levels), findfirst(==(df[first_row[id], COLUMN]), col_levels)) :
    (findfirst(==(id), ids), length(col_levels) + 1) for id in ids)
start_id = something(findfirst(id -> step_kind[id] == START, ids), 1)
main_col = grid[ids[start_id]][2]
row_pitch = maximum(s[2] for s in values(shape_size)) + GAP_V
col_pitch = maximum(s[1] for s in values(shape_size)) + GAP_H
center = Dict(id => Point2f((grid[id][2] - main_col) * col_pitch, -(grid[id][1] - 1) * row_pitch) for id in ids)

# Arrows: one per row with a next step, routed in horizontal and vertical pieces
side_dir = Dict(:bottom => Point2f(0, -1), :top => Point2f(0, 1), :left => Point2f(-1, 0), :right => Point2f(1, 0))
border(id, side) = center[id] .+ side_dir[side] .* Point2f(size_of(id) ./ 2)
used_corners = Dict(id => Symbol[] for id in ids)
line_pts, tip_from, tip_dir = Point2f[], Point2f[], Point2f[]
answer_pos, answer_text, answer_align = Point2f[], String[], Tuple{Symbol, Symbol}[]
for r in eachrow(df)
    (ismissing(r[STEP_ID]) || ismissing(r[NEXT_STEP])) && continue
    u, v = string(r[STEP_ID]), strip(string(r[NEXT_STEP]))
    haskey(center, v) || continue
    pu, pv = center[u], center[v]
    wv, hv = size_of(v)
    below, same_col, same_row = pv[2] < pu[2] - 1, abs(pv[1] - pu[1]) < 1, abs(pv[2] - pu[2]) < 1
    toward = pv[1] > pu[1] ? :right : :left
    outward = pu[1] >= 0 ? :right : :left
    side = below && same_col ? :bottom :
           same_row && !same_col ? toward :
           step_kind[u] == DECISION ? (same_col ? outward : toward) :
           below ? :bottom : outward
    free = [s for s in (:bottom, :right, :left, :top) if !(s in used_corners[u])]
    step_kind[u] == DECISION && side in used_corners[u] && !isempty(free) && (side = first(free))
    push!(used_corners[u], side)
    p = border(u, side)
    d = side_dir[side]
    pts = if side in (:bottom, :top)
        abs(pv[1] - p[1]) < 1 ? [p, Point2f(p[1], pv[2] - d[2] * hv / 2)] :
            [p, Point2f(p[1], pv[2]), Point2f(pv[1] - sign(pv[1] - p[1]) * wv / 2, pv[2])]
    elseif abs(pv[2] - p[2]) < 1
        [p, Point2f(pv[1] - d[1] * wv / 2, p[2])]
    elseif d[1] * (pv[1] - p[1]) > 0
        [p, Point2f(pv[1], p[2]), Point2f(pv[1], pv[2] + sign(p[2] - pv[2]) * hv / 2)]
    else  # a loop back: out to its own track beside the columns, then into the earlier step
        track = pu[1] + d[1] * col_pitch / 2
        [p, Point2f(track, p[2]), Point2f(track, pv[2]), Point2f(pv[1] + sign(track - pv[1]) * wv / 2, pv[2])]
    end
    length(pts) > 2 && append!(line_pts, vcat(pts[1:end-1], [Point2f(NaN, NaN)]))
    push!(tip_from, pts[end-1]); push!(tip_dir, pts[end] - pts[end-1])
    answer = strip(string(coalesce(r[EXIT_LABEL], "")))
    if step_kind[u] == DECISION && !isempty(answer)
        push!(answer_text, answer)
        push!(answer_pos, p .+ (side == :bottom ? Point2f(9, -5) : Point2f(side == :left ? -9 : 9, 5)))
        push!(answer_align, side == :bottom ? (:left, :top) : (side == :left ? :right : :left, :bottom))
    end
end

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title           = "Blood Sample Intake · flowchart-basic · julia · makie · anyplot.ai",
    titlesize       = 20,
    titlecolor      = INK,
    titlegap        = 14,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

# Shapes: tinted fill and full-colour outline, one Imprint colour per step type
outlines = [shape_outline(kind_shape[step_kind[id]], center[id], size_of(id)...) for id in ids]
poly!(ax, [Makie.Polygon(o) for o in outlines];
      color = [weighted_color_mean(0.2, kind_color[step_kind[id]], PAGE_BG) for id in ids],
      strokecolor = [kind_color[step_kind[id]] for id in ids], strokewidth = 2.5)
text!(ax, [center[id] for id in ids]; text = [step_text[id] for id in ids], fontsize = TEXT_SIZE,
      markerspace = :data, align = (:center, :center), justification = :center, color = INK)

# Arrows on top, each tip ending on the border of the next shape
lines!(ax, line_pts; color = INK_SOFT, linewidth = 2.5, linecap = :square, joinstyle = :miter)
isempty(tip_from) || arrows2d!(ax, tip_from, tip_dir; color = INK_SOFT, shaftwidth = 2.5, tiplength = 15, tipwidth = 13)
text!(ax, answer_pos; text = answer_text, align = answer_align, fontsize = 0.9 * TEXT_SIZE,
      markerspace = :data, font = :bold, color = INK)

# Frame the diagram with a margin around shapes, tracks and answers
extent = vcat(reduce(vcat, outlines), filter(q -> !isnan(q[1]), line_pts), answer_pos)
xs, ys = first.(extent), last.(extent)
limits!(ax, minimum(xs) - 70, maximum(xs) + 70, minimum(ys) - 30, maximum(ys) + 30)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
