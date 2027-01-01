# anyplot.ai
# sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: 85/100 | Created: 2027-01-01

using CairoMakie
using Colors
using DataFrames

# Theme tokens: printed music is drawn in the ink colour of the theme
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants: set the tune's name, origin, key and time signature for your own tune
const TUNE = "Old MacDonald Had a Farm"
const ORIGIN = "Traditional, United States"
const KEY_FIFTHS = 1          # sharps > 0, flats < 0: G major has one sharp
const BEATS_PER_MEASURE = 4   # 4/4, counted in quarter notes
const BEAT_UNIT = 4           # the lower number: the beat is a quarter note
const MEASURES_PER_STAFF = 4
# All lengths below are in staff steps: half the distance between two staff lines
const LETTERS = "CDEFGAB"
const SHARP_ORDER, SHARP_STEPS = "FCGDAEB", [8, 5, 9, 6, 3, 7, 4]
const FLAT_ORDER, FLAT_STEPS = "BEADGCF", [4, 7, 3, 6, 2, 5, 1]
const STEM = 7.0              # three and a half spaces
const CLEF_W, KEY_GAP, TIME_W, PAD = 6.5, 1.9, 5.0, 2.4
# The treble clef as one smooth stroke: curl round the G line (step 2), loop above the staff, tail below it
const CLEF_PATH = [
    (0.5, 2.5), (1.0, 1.7), (0.5, 0.8), (-0.6, 0.6), (-1.6, 1.6), (-1.7, 3.2), (-0.8, 4.6),
    (0.6, 5.8), (1.5, 7.4), (1.6, 9.2), (1.0, 11.0), (0.2, 12.0), (-0.4, 11.2), (-0.5, 9.4),
    (-0.2, 6.5), (0.2, 3.5), (0.6, 0.3), (0.7, -2.2), (0.2, -3.5), (-0.7, -3.6), (-1.1, -2.9),
]
const CLEF_BOWL = 3:9         # the part of the stroke drawn heavier, as in engraved clefs
# Quarter rest: a heavy slanted body between a thin top stroke and a thin hooked tail
const QUARTER_REST_BODY = [(-0.15, 6.4), (0.8, 5.2), (0.1, 4.0), (-0.8, 5.2)]
const QUARTER_REST_STROKE = [(-0.55, 7.0), (0.15, 6.1)]
const QUARTER_REST_TAIL = [(-0.2, 4.5), (0.7, 3.0), (-0.3, 3.1), (-0.5, 2.3), (0.0, 1.5)]

# Staff step of a pitch, counted from E4 on the bottom line; the accidental never moves it
function parse_pitch(p)
    m = match(r"^([A-G])([#b♯♭]?)(-?\d+)$", p)
    m === nothing && return nothing
    alter = m[2] in ("#", "♯") ? 1 : m[2] in ("b", "♭") ? -1 : 0
    octave = parse(Int, m[3])
    (letter = m[1][1], alter = alter, octave = octave, step = 7 * octave + findfirst(m[1][1], LETTERS) - 31)
end

ellipse(cx, cy, a, b, θ) = [Point2f(cx + a * cos(t) * cos(θ) - b * sin(t) * sin(θ),
    cy + a * cos(t) * sin(θ) + b * sin(t) * cos(θ)) for t in range(0, 2π; length = 48)]

# Catmull-Rom spline through the points, for the hand-drawn signs
function smooth(pts; k = 14)
    p = Point2f.([pts[1]; pts; pts[end]])
    [0.5f0 * (2p[i] + (p[i + 1] - p[i - 1]) * t + (2p[i - 1] - 5p[i] + 4p[i + 1] - p[i + 2]) * t^2 +
        (3p[i] - p[i - 1] - 3p[i + 1] + p[i + 2]) * t^3) for i in 2:(length(p) - 2) for t in range(0, 1; length = k)]
end

# Columns: set these to your table's column names
const MEASURE = "Measure"                     # role: measure
const BEAT = "Beat"                           # role: beat
const PITCH = "Pitch"                         # role: pitch
const DURATION = "Duration (quarter notes)"   # role: duration

# Data: replace this block with your own table, for example df = CSV.read("melody.csv", DataFrame)
phrase = [  # "Old MacDonald had a farm, E-I-E-I-O": beat, pitch, length of measures 1 to 3
    [(1, "G4", 1), (2, "G4", 1), (3, "G4", 1), (4, "D4", 1)],
    [(1, "E4", 1), (2, "E4", 1), (3, "D4", 2)],
    [(1, "B4", 1), (2, "B4", 1), (3, "A4", 1), (4, "A4", 1)],
]
measures = [
    phrase..., [(1, "G4", 2), (3, "", 1), (4, "D4", 1)],
    phrase..., [(1, "G4", 2), (3, "", 1), (4, "D4", 0.5), (4.5, "D4", 0.5)],
    [(1, "G4", 1), (2, "G4", 1), (3, "G4", 1), (4, "D4", 0.5), (4.5, "D4", 0.5)],
    [(1, "G4", 1), (2, "G4", 1), (3, "G4", 1), (4, "", 1)],
    [(1, "G4", 0.5), (1.5, "G4", 0.5), (2, "G4", 1), (3, "G4", 0.5), (3.5, "G4", 0.5), (4, "G4", 1)],
    [(1, "G4", 0.5), (1.5, "G4", 0.5), (2, "G4", 0.5), (2.5, "G4", 0.5), (3, "G4", 1), (4, "G4", 1)],
    phrase..., [(1, "G4", 4)],
]
rows = [(m, Float64(b), p, Float64(d)) for (m, notes) in enumerate(measures) for (b, p, d) in notes]
df = DataFrame(MEASURE => getindex.(rows, 1), BEAT => getindex.(rows, 2),
    PITCH => getindex.(rows, 3), DURATION => getindex.(rows, 4))

# Plot: reads only df and the constants above
score = sort(dropmissing(df, [MEASURE, BEAT, DURATION]), [MEASURE, BEAT])
n = nrow(score)
pitch = [ismissing(p) ? nothing : parse_pitch(strip(string(p))) for p in score[!, PITCH]]
dur = max.(Float64.(score[!, DURATION]), 0.125)
base = 2.0 .^ floor.(log2.(dur))           # the plain length under a dot
dotted = isapprox.(dur, 1.5 .* base)
step = [p === nothing ? 4 : p.step for p in pitch]

# Key signature: which letters it alters, and where its signs stand
n_key = min(abs(KEY_FIFTHS), 7)
key_letters = KEY_FIFTHS >= 0 ? SHARP_ORDER[1:n_key] : FLAT_ORDER[1:n_key]
key_steps = KEY_FIFTHS >= 0 ? SHARP_STEPS[1:n_key] : FLAT_STEPS[1:n_key]
key_alter = Dict(c => sign(KEY_FIFTHS) for c in key_letters)

# Printed accidentals: only where a note differs from the key or from an earlier sign in its measure
accidental = Vector{Union{Nothing, Int}}(nothing, n)
bar_measures = unique(score[!, MEASURE])
for m in bar_measures
    state = Dict{Tuple{Char, Int}, Int}()
    for i in findall(==(m), score[!, MEASURE])
        p = pitch[i]
        p === nothing && continue
        current = get(state, (p.letter, p.octave), get(key_alter, p.letter, 0))
        if p.alter != current
            accidental[i] = p.alter
            state[(p.letter, p.octave)] = p.alter
        end
    end
end

# Eighth pairs that start on a whole beat are beamed; the note farther from the middle line sets the stem
is_eighth = [pitch[i] !== nothing && base[i] < 1 && !dotted[i] for i in 1:n]
beam_pair = Dict{Int, Int}()
for i in 1:(n - 1)
    if is_eighth[i] && is_eighth[i + 1] && score[i, MEASURE] == score[i + 1, MEASURE] &&
            isinteger(score[i, BEAT]) && score[i + 1, BEAT] == score[i, BEAT] + 0.5 && !haskey(beam_pair, i - 1)
        beam_pair[i] = i + 1
    end
end
stem_up = step .< 4
for (i, j) in beam_pair
    di, dj = step[i] - 4, step[j] - 4
    up = abs(di) == abs(dj) ? di + dj < 0 : (abs(di) > abs(dj) ? di < 0 : dj < 0)
    stem_up[i] = stem_up[j] = up
end

# Staff geometry: every staff equally wide and evenly stacked, tall enough for the lowest and highest signs
staves = collect(Iterators.partition(bar_measures, MEASURES_PER_STAFF))
low = min(-5.0, minimum(step) - STEM - 1)
high = max(13.0, maximum(step) + STEM + 1)
gap = high - low + 1.5
width = 1.8 * (gap * length(staves) + 4)
key_w = n_key * KEY_GAP + 1.2

x = zeros(n)
y = zeros(n)
thin_bars = Tuple{Float64, Float64}[]
staff_y = Float64[]
staff_start = Float64[]
for (k, staff) in enumerate(staves)
    y0 = -(k - 1) * gap
    push!(staff_y, y0)
    header = CLEF_W + key_w + (k == 1 ? TIME_W : 0.0)
    idx = findall(in(staff), score[!, MEASURE])
    weight = [3 + 3 * sqrt(dur[i]) + (accidental[i] === nothing ? 0 : 2.4) + (dotted[i] ? 1.2 : 0) for i in idx]
    scale = (width - header - PAD * length(staff)) / sum(weight)
    cursor = header
    push!(staff_start, header)
    for m in staff
        cursor += PAD
        for (i, w) in zip(idx, weight)
            score[i, MEASURE] == m || continue
            x[i] = cursor + (accidental[i] === nothing ? 0 : 2.4) + 1.4
            y[i] = y0 + step[i]
            cursor += w * scale
        end
        push!(thin_bars, (cursor, y0))
    end
end
final_x, final_y = pop!(thin_bars)

# Stem ends: a beam is one straight line that the stems of its pair grow or shrink to meet
stem_end = [y[i] + (stem_up[i] ? STEM : -STEM) for i in 1:n]
for (i, j) in beam_pair
    slope = clamp(y[j] - y[i], -1.5, 1.5)
    start = stem_up[i] ? max(y[i] + STEM, y[j] + STEM - slope) : min(y[i] - STEM, y[j] - STEM - slope)
    stem_end[i], stem_end[j] = start, start + slope
end
stem_x = [x[i] + (stem_up[i] ? 1.18 : -1.18) for i in 1:n]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
title = "$(TUNE) · sheet-music-melody · julia · makie · anyplot.ai"
ax = Axis(fig[1, 1]; title = title, titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK, titlegap = 14, backgroundcolor = PAGE_BG, aspect = DataAspect())
hidedecorations!(ax)
hidespines!(ax)

ink_shapes = Vector{Point2f}[]
holes = Vector{Point2f}[]
segments = Point2f[]
strokes = Point2f[]
bold_strokes = Point2f[]
dots = Point2f[]
for (k, y0) in enumerate(staff_y)
    append!(strokes, [Point2f(px + 3.0, py + y0) for (px, py) in smooth(CLEF_PATH)], [Point2f(NaN, NaN)])
    append!(bold_strokes, [Point2f(px + 3.0, py + y0) for (px, py) in smooth(CLEF_PATH[CLEF_BOWL])], [Point2f(NaN, NaN)])
    push!(dots, Point2f(3.0 - 0.75, y0 - 2.7))
    for (j, s) in enumerate(key_steps)
        kx = CLEF_W + 0.6 + (j - 1) * KEY_GAP
        if KEY_FIFTHS > 0
            append!(segments, Point2f.([(kx - 0.35, y0 + s - 2.4), (kx - 0.35, y0 + s + 2.0),
                (kx + 0.35, y0 + s - 2.0), (kx + 0.35, y0 + s + 2.4)]))
            for dy in (-0.8, 0.8)
                push!(ink_shapes, Point2f.([(kx - 0.9, y0 + s + dy - 0.5), (kx + 0.9, y0 + s + dy + 0.05),
                    (kx + 0.9, y0 + s + dy + 0.55), (kx - 0.9, y0 + s + dy)]))
            end
        else
            append!(segments, Point2f.([(kx - 0.5, y0 + s - 1.0), (kx - 0.5, y0 + s + 4.2)]))
            append!(strokes, smooth([(kx - 0.5, y0 + s - 1.0), (kx + 0.6, y0 + s + 0.3),
                (kx + 0.1, y0 + s + 1.0), (kx - 0.5, y0 + s + 0.4)]), [Point2f(NaN, NaN)])
        end
    end
    measure_label = string(staves[k][1])
    text!(ax, staff_start[k] + PAD, y0 + 9.6; text = measure_label, fontsize = 12, color = INK_SOFT,
        align = (:left, :bottom))
end

# Time signature on the first staff only, as two numbers stacked in the staff's halves
tx = CLEF_W + key_w + TIME_W / 2 - 0.4
text!(ax, [tx, tx], [6.0, 2.0]; text = [string(BEATS_PER_MEASURE), string(BEAT_UNIT)], markerspace = :data, fontsize = 5.6,
    font = :bold, color = INK, align = (:center, :center))
text!(ax, width, high - 1.5; text = ORIGIN, fontsize = 13, color = INK_SOFT, font = :italic, align = (:right, :bottom))

for i in 1:n
    s, y0 = step[i], y[i] - step[i]
    if pitch[i] === nothing
        # Rests: quarter and eighth rest in the middle of the staff, half rest on the middle line, whole rest from the fourth
        if base[i] >= 4
            push!(ink_shapes, Point2f.([(x[i] - 1.1, y0 + 5), (x[i] + 1.1, y0 + 5), (x[i] + 1.1, y0 + 6), (x[i] - 1.1, y0 + 6)]))
        elseif base[i] >= 2
            push!(ink_shapes, Point2f.([(x[i] - 1.1, y0 + 4), (x[i] + 1.1, y0 + 4), (x[i] + 1.1, y0 + 5), (x[i] - 1.1, y0 + 5)]))
        elseif base[i] >= 1
            push!(ink_shapes, [Point2f(x[i] + px, y0 + py) for (px, py) in QUARTER_REST_BODY])
            append!(strokes, [Point2f(x[i] + px, y0 + py) for (px, py) in QUARTER_REST_STROKE], [Point2f(NaN, NaN)],
                [Point2f(x[i] + px, y0 + py) for (px, py) in smooth(QUARTER_REST_TAIL; k = 8)], [Point2f(NaN, NaN)])
        else
            push!(dots, Point2f(x[i] - 0.5, y0 + 5.2))
            append!(strokes, smooth([(x[i] - 0.6, y0 + 4.8), (x[i] + 0.1, y0 + 4.7), (x[i] + 0.8, y0 + 5.6)]),
                [Point2f(x[i] + 0.8, y0 + 5.6), Point2f(x[i] - 0.2, y0 + 2.2), Point2f(NaN, NaN)])
        end
        dotted[i] && push!(dots, Point2f(x[i] + 1.9, y0 + 5))
        continue
    end
    # Head: tilted ellipse one space high; half and whole notes hollow
    if base[i] >= 4
        push!(ink_shapes, ellipse(x[i], y[i], 1.55, 0.95, 0.0))
        push!(holes, ellipse(x[i], y[i], 0.72, 0.55, -0.9))
    else
        push!(ink_shapes, ellipse(x[i], y[i], 1.35, 0.88, 0.35))
        base[i] >= 2 && push!(holes, ellipse(x[i], y[i], 1.08, 0.4, 0.6))
    end
    head_half = base[i] >= 4 ? 1.55 : 1.35
    # Ledger lines: one for each line position between the staff and the note
    for l in [collect(-2:-2:s); collect(10:2:s)]
        append!(segments, [Point2f(x[i] - head_half - 0.7, y0 + l), Point2f(x[i] + head_half + 0.7, y0 + l)])
    end
    # Dot in a space to the right of the head
    dotted[i] && push!(dots, Point2f(x[i] + head_half + 0.9, y0 + (iseven(s) ? s + 1 : s)))
    # Accidental at the head's height, to its left
    a = accidental[i]
    if a !== nothing
        acc_x = x[i] - head_half - 1.4
        if a == 1 || a == 0
            tops = a == 1 ? (2.0, 2.4) : (2.6, 1.0)
            bottoms = a == 1 ? (-2.4, -2.0) : (-1.0, -2.6)
            append!(segments, Point2f.([(acc_x - 0.35, y[i] + bottoms[1]), (acc_x - 0.35, y[i] + tops[1]),
                (acc_x + 0.35, y[i] + bottoms[2]), (acc_x + 0.35, y[i] + tops[2])]))
            bar_half = a == 1 ? 0.9 : 0.35
            for dy in (-0.8, 0.8)
                push!(ink_shapes, Point2f.([(acc_x - bar_half, y[i] + dy - 0.45), (acc_x + bar_half, y[i] + dy + 0.05),
                    (acc_x + bar_half, y[i] + dy + 0.55), (acc_x - bar_half, y[i] + dy + 0.05)]))
            end
        else
            append!(segments, Point2f.([(acc_x - 0.5, y[i] - 1.0), (acc_x - 0.5, y[i] + 4.2)]))
            append!(strokes, smooth([(acc_x - 0.5, y[i] - 1.0), (acc_x + 0.6, y[i] + 0.3), (acc_x + 0.1, y[i] + 1.0),
                (acc_x - 0.5, y[i] + 0.4)]), [Point2f(NaN, NaN)])
        end
    end
    base[i] >= 4 && continue
    # Stem, and a flag on its right side for a single eighth
    append!(segments, [Point2f(stem_x[i], y[i] + (stem_up[i] ? 0.3 : -0.3)), Point2f(stem_x[i], stem_end[i])])
    if is_eighth[i] && !haskey(beam_pair, i) && !(i > 1 && get(beam_pair, i - 1, 0) == i)
        d = stem_up[i] ? -1 : 1
        push!(ink_shapes, [Point2f(stem_x[i] + px, stem_end[i] + d * py) for (px, py) in
            [smooth([(0, 0), (0.4, 1.3), (1.5, 2.6), (2.0, 4.0), (1.6, 5.6)]);
             reverse(smooth([(0, 1.6), (0.6, 2.4), (1.5, 3.4), (1.7, 4.6), (1.6, 5.6)]))]])
    end
end
for (i, j) in beam_pair
    d = stem_up[i] ? -1.0 : 1.0
    push!(ink_shapes, Point2f.([(stem_x[i] - 0.1, stem_end[i]), (stem_x[j] + 0.1, stem_end[j]),
        (stem_x[j] + 0.1, stem_end[j] + d), (stem_x[i] - 0.1, stem_end[i] + d)]))
end
# Bar lines from the bottom to the top line; a thin and a thick line end the piece
for (bx, by) in thin_bars
    append!(segments, [Point2f(bx, by), Point2f(bx, by + 8)])
end
append!(segments, [Point2f(final_x - 1.6, final_y), Point2f(final_x - 1.6, final_y + 8)])
push!(ink_shapes, Point2f.([(final_x - 0.8, final_y), (final_x, final_y), (final_x, final_y + 8), (final_x - 0.8, final_y + 8)]))

poly!(ax, ink_shapes; color = INK, strokewidth = 0)
poly!(ax, holes; color = PAGE_BG, strokewidth = 0)
lines!(ax, strokes; color = INK, linewidth = 3.4, joinstyle = :round, linecap = :round)
lines!(ax, bold_strokes; color = INK, linewidth = 6.5, joinstyle = :round, linecap = :round)
linesegments!(ax, segments; color = INK, linewidth = 1.8)
scatter!(ax, dots; color = INK, markersize = 0.8, markerspace = :data)
# Staff lines last: hidden under the ink, visible through the hollow heads
staff_lines = [Point2f(px, y0 + l) for y0 in staff_y for l in 0:2:8 for px in (0.0, width)]
linesegments!(ax, staff_lines; color = INK, linewidth = 1.3)

limits!(ax, -1, width + 1, staff_y[end] + low, high + 1)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
