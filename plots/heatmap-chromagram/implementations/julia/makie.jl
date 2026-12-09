# anyplot.ai
# heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp (fields: coloured cells fill the plot), stops per theme
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const TIME_S      = "Time (seconds)"  # role: time
const PITCH_CLASS = "Pitch Class"     # role: pitch_class
const ENERGY      = "Energy"          # role: energy

# Data: chromagram of a I-V-vi-IV progression in C major; replace with your own long table
Random.seed!(42)
pitch_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_pitch = length(pitch_names)
n_frames = 120  # 12 seconds at 10 fps
frame_times = collect(range(0.0, 12.0, length = n_frames))
# Chord tones as pitch indices: C major, G major, A minor, F major
chords = [("C", [1, 5, 8]), ("G", [3, 8, 12]), ("Am", [1, 5, 10]), ("F", [1, 6, 10])]
frames_per_chord = n_frames ÷ length(chords)

times = Float64[]
pitches = String[]
energies = Float64[]
for f in 1:n_frames
    _, tones = chords[min(length(chords), div(f - 1, frames_per_chord) + 1)]
    for p in 1:n_pitch
        if p in tones
            energy = 0.60 + 0.40 * rand()
        else
            circ_dist = minimum(min(abs(p - t), n_pitch - abs(p - t)) for t in tones)
            energy = 0.20 * exp(-0.9 * circ_dist) + 0.06 * rand()
        end
        push!(times, frame_times[f])
        push!(pitches, pitch_names[p])
        push!(energies, energy)
    end
end
df = DataFrame(TIME_S => times, PITCH_CLASS => pitches, ENERGY => energies)

# Plot: reads only df and the constants above
pitch_order = unique(df[!, PITCH_CLASS])
frame_axis = sort(unique(df[!, TIME_S]))
n_rows = length(pitch_order)
energy_grid = fill(NaN, length(frame_axis), n_rows)
for r in eachrow(dropmissing(df, [TIME_S, PITCH_CLASS]))
    energy_grid[searchsortedfirst(frame_axis, r[TIME_S]), findfirst(==(r[PITCH_CLASS]), pitch_order)] = coalesce(r[ENERGY], NaN)
end

# Chords are read from the energies: the three strongest pitch classes of a frame name its chord
function chord_name(frame)
    tones = sort(sortperm(replace(frame, NaN => -Inf); rev = true)[1:min(3, n_rows)])
    for root in 1:n_rows, (third, suffix) in ((4, ""), (3, "m"))
        triad = sort(mod1.([root, root + third, root + 7], n_rows))
        triad == tones && return pitch_order[root] * suffix
    end
    return ""
end
frame_chord = [chord_name(energy_grid[i, :]) for i in eachindex(frame_axis)]
change = [i for i in 2:length(frame_axis) if frame_chord[i] != frame_chord[i - 1]]
boundaries = [(frame_axis[i] + frame_axis[i - 1]) / 2 for i in change]
seg_start = vcat(1, change)
seg_end = vcat(change .- 1, length(frame_axis))

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "heatmap-chromagram · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    xlabel             = TIME_S,
    ylabel             = PITCH_CLASS,
    xlabelsize         = 18,
    ylabelsize         = 18,
    xticklabelsize     = 16,
    yticklabelsize     = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
)

hm = heatmap!(ax, frame_axis, collect(1:n_rows), energy_grid; colormap = ANYPLOT_SEQ_FIELDS)

ax.yticks = (collect(1:length(pitch_order)), pitch_order)

# Chord boundary markers and region labels
isempty(boundaries) || vlines!(ax, boundaries; color = INK_SOFT, linewidth = 1.5, linestyle = :dash)

for (i0, i1) in zip(seg_start, seg_end)
    isempty(frame_chord[i0]) || text!(ax, (frame_axis[i0] + frame_axis[i1]) / 2, n_rows + 0.7; text = frame_chord[i0], color = INK, fontsize = 18, align = (:center, :bottom))
end

ylims!(ax, 0.35, length(pitch_order) + 1.6)

Colorbar(
    fig[1, 2], hm;
    label          = ENERGY,
    labelsize      = 18,
    ticklabelsize  = 15,
    labelcolor     = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    width          = 25,
)

colgap!(fig.layout, 15)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
