# anyplot.ai
# guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 89/100 | Created: 2026-12-25

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: one colour per finger, the same in every diagram and in the key
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const FINGER_NAMES = ["index", "middle", "ring", "little"]
const MIN_FRETS = 4        # frets drawn in every diagram
const FRET_H = 1.25        # height of one fret space, in string spacings
const DOT_R = 0.36         # radius of a finger dot, in string spacings
const NCOLS = 3            # diagrams per row; the key takes the next free cell

# Relative luminance of a colour, to pick the ink that reads on a finger dot
channel_lin(v) = v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055)^2.4
luminance(c) = 0.2126 * channel_lin(red(c)) + 0.7152 * channel_lin(green(c)) + 0.0722 * channel_lin(blue(c))

# Outline of a bar with round ends from x1 to x2 at height y (a circle when x1 == x2)
function stadium(x1, x2, y, r)
    right = [Point2f(x2 + r * cos(t), y + r * sin(t)) for t in range(-π / 2, π / 2; length = 24)]
    left = [Point2f(x1 + r * cos(t), y + r * sin(t)) for t in range(π / 2, 3π / 2; length = 24)]
    return vcat(right, left)
end

# Columns: set these to your table's column names
const CHORD = "Chord"      # role: chord
const STRING = "String"    # role: string
const FRET = "Fret"        # role: fret
const FINGER = "Finger"    # role: finger

# Data: replace this block with your own table, for example df = CSV.read("chords.csv", DataFrame)
# The starter chord card packed with a beginner guitar: eight chords from open shapes to barres
shapes = [
    ("C",   [-1, 3, 2, 0, 1, 0], [missing, 3, 2, missing, 1, missing]),
    ("G",   [3, 2, 0, 0, 0, 3],  [2, 1, missing, missing, missing, 3]),
    ("D",   [-1, -1, 0, 2, 3, 2], [missing, missing, missing, 1, 3, 2]),
    ("Am",  [-1, 0, 2, 2, 1, 0], [missing, missing, 2, 3, 1, missing]),
    ("Em",  [0, 2, 2, 0, 0, 0],  [missing, 2, 3, missing, missing, missing]),
    ("F",   [1, 3, 3, 2, 1, 1],  [1, 3, 4, 2, 1, 1]),
    ("B♭",  [-1, 1, 3, 3, 3, 1], [missing, 1, 2, 3, 4, 1]),
    ("C♯m", [-1, 4, 6, 6, 5, 4], [missing, 1, 3, 4, 2, 1]),
]
df = DataFrame(
    CHORD => repeat(first.(shapes); inner = 6),
    STRING => repeat(6:-1:1, length(shapes)),
    FRET => vcat([s[2] for s in shapes]...),
    FINGER => Vector{Union{Missing, Int}}(vcat([s[3] for s in shapes]...)),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [CHORD, STRING, FRET])
chords = unique(rows[!, CHORD])
pressed_all = rows[rows[!, FRET] .> 0, :]
spans = [let f = pressed_all[pressed_all[!, CHORD] .== ch, FRET]
             isempty(f) || maximum(f) <= MIN_FRETS ? 1 : maximum(f) - minimum(f) + 1
         end for ch in chords]
nfrets = max(MIN_FRETS, maximum(spans))
nrows = cld(length(chords) + 1, NCOLS)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
Label(fig[1, 1:NCOLS], "guitar-chord-chart · julia · makie · anyplot.ai";
      fontsize = 20, font = :bold, color = INK, padding = (0, 0, 2, 0))
Label(fig[2, 1:NCOLS], "Starter chord card: eight first chords, from open shapes to barres up the neck";
      fontsize = 15, color = INK_SOFT, padding = (0, 0, 6, 0))

x_of(s) = 7 - s  # string 6 (low E) on the left, string 1 (high E) on the right
for (i, ch) in enumerate(chords)
    chord_rows = rows[rows[!, CHORD] .== ch, :]
    pressed = chord_rows[chord_rows[!, FRET] .> 0, :]
    top_fret = isempty(pressed) ? 0 : maximum(pressed[!, FRET])
    start = top_fret <= nfrets ? 1 : minimum(pressed[!, FRET])

    ax = Axis(fig[2 + cld(i, NCOLS), mod1(i, NCOLS)];
              title = ch, titlesize = 24, titlecolor = INK, titlegap = 4,
              backgroundcolor = PAGE_BG, aspect = DataAspect(),
              limits = (-0.45, 7.45, -nfrets * FRET_H - 0.25, 1.05))
    hidedecorations!(ax)
    hidespines!(ax)

    # Strings, fret lines, and the nut when the chord starts at fret 1
    linesegments!(ax, [Point2f(x, p) for x in 1:6 for p in (0, -nfrets * FRET_H)]; color = INK, linewidth = 2)
    linesegments!(ax, [Point2f(x, -k * FRET_H) for k in (start == 1 ? 1 : 0):nfrets for x in (1, 6)];
                  color = INK, linewidth = 2)
    start == 1 && lines!(ax, [1, 6], [0, 0]; color = INK, linewidth = 8)
    start > 1 && text!(ax, 0.55, -0.5 * FRET_H; text = "$(start) fr", align = (:right, :center),
                       fontsize = 16, color = INK_SOFT)

    # Open and unplayed strings above the top line
    open_x = x_of.(chord_rows[chord_rows[!, FRET] .== 0, STRING])
    muted_x = x_of.(chord_rows[chord_rows[!, FRET] .< 0, STRING])
    scatter!(ax, open_x, fill(0.5, length(open_x)); marker = :circle, markersize = 17,
             color = (PAGE_BG, 0.0), strokecolor = INK, strokewidth = 2.5)
    scatter!(ax, muted_x, fill(0.5, length(muted_x)); marker = :xcross, markersize = 19, color = INK)

    # Finger dots and barres: a finger on several strings at one fret is a barre
    marks = DataFrame(x1 = Float64[], x2 = Float64[], y = Float64[], finger = Union{Missing, Int}[])
    for g in groupby(pressed, [FINGER, FRET]; skipmissing = false)
        y = -(g[1, FRET] - start + 0.5) * FRET_H
        if ismissing(g[1, FINGER]) || nrow(g) == 1
            append!(marks, DataFrame(x1 = x_of.(g[!, STRING]), x2 = x_of.(g[!, STRING]), y = y, finger = g[!, FINGER]))
        else
            push!(marks, (minimum(x_of.(g[!, STRING])), maximum(x_of.(g[!, STRING])), y, g[1, FINGER]))
        end
    end
    nrow(marks) == 0 && continue
    fills = [ismissing(f) ? INK : IMPRINT_PALETTE[mod1(f, length(IMPRINT_PALETTE))] for f in marks.finger]
    poly!(ax, Vector{Point2f}[stadium(m.x1, m.x2, m.y, DOT_R) for m in eachrow(marks)]; color = fills,
          strokecolor = PAGE_BG, strokewidth = 1.5)
    numbered = .!ismissing.(marks.finger)
    text!(ax, (marks.x1[numbered] .+ marks.x2[numbered]) ./ 2, marks.y[numbered];
          text = string.(marks.finger[numbered]), align = (:center, :center), fontsize = 16, font = :bold,
          color = [luminance(c) > 0.2 ? colorant"#1A1A17" : colorant"#F0EFE8" for c in fills[numbered]])
end

# Key in the next free cell
fingers = sort(Int.(collect(skipmissing(unique(rows[!, FINGER])))))
key_elements = vcat(
    [MarkerElement(marker = :circle, color = IMPRINT_PALETTE[mod1(f, length(IMPRINT_PALETTE))], markersize = 24) for f in fingers],
    [MarkerElement(marker = :circle, color = (PAGE_BG, 0.0), strokecolor = INK, strokewidth = 2.5, markersize = 17),
     MarkerElement(marker = :xcross, color = INK, markersize = 19)],
)
key_labels = vcat(["$(f)  $(get(FINGER_NAMES, f, "finger $(f)")) finger" for f in fingers],
                  ["open string, rings", "string not played"])
n_key = length(chords) + 1
Legend(fig[2 + cld(n_key, NCOLS), mod1(n_key, NCOLS)], key_elements, key_labels, "Key";
       titlesize = 18, titlecolor = INK, labelsize = 16, labelcolor = INK_SOFT,
       framevisible = false, backgroundcolor = PAGE_BG, rowgap = 8, patchsize = (26, 26),
       tellwidth = false, tellheight = false)

rowgap!(fig.layout, 1, 2)
colgap!(fig.layout, 30)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
