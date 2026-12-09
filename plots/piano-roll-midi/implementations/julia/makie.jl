# anyplot.ai
# piano-roll-midi: MIDI Piano Roll Visualization
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint continuous ramp for colored marks (soft = low end, loud = high end)
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Piano keyboard row shading (white-key rows lighter, black-key rows darker)
const WHITE_KEY_BG = THEME == "light" ? RGBAf(0.980, 0.973, 0.945, 1.0) : RGBAf(0.130, 0.130, 0.112, 1.0)
const BLACK_KEY_BG = THEME == "light" ? RGBAf(0.900, 0.891, 0.858, 1.0) : RGBAf(0.082, 0.082, 0.070, 1.0)

const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
const BLACK_KEYS = (1, 3, 6, 8, 10)  # pitch classes of the black keys
const BEATS_PER_MEASURE = 4

# Columns: set these to your table's column names
const PITCH    = "Pitch (MIDI note)"    # role: pitch
const START    = "Start (beats)"        # role: start
const DURATION = "Duration (beats)"     # role: duration
const VELOCITY = "Velocity"             # role: velocity

# Data: C major phrase over 4 measures (4/4); replace with your own table, for example df = CSV.read("notes.csv", DataFrame)
Random.seed!(42)
notes_raw = [
    # Measure 1 — ascending melody
    (60, 0.0,  0.5,  68),  # C4
    (62, 0.5,  0.5,  74),  # D4
    (64, 1.0,  0.5,  80),  # E4
    (67, 1.5,  0.5,  86),  # G4
    (69, 2.0,  1.0,  92),  # A4
    (67, 3.0,  0.5,  80),  # G4
    (65, 3.5,  0.5,  74),  # F4
    # Measure 1 — chord accompaniment
    (48, 0.0,  2.0,  52),  # C3
    (52, 0.0,  2.0,  48),  # E3
    (55, 0.0,  2.0,  48),  # G3
    (53, 2.0,  2.0,  52),  # F3
    (57, 2.0,  2.0,  48),  # A3
    (60, 2.0,  2.0,  48),  # C4 chord
    # Measure 2 — rising to climax
    (64, 4.0,  0.5,  84),  # E4
    (65, 4.5,  0.5,  80),  # F4
    (67, 5.0,  1.0,  96),  # G4
    (69, 6.0,  0.5,  88),  # A4
    (71, 6.5,  0.5,  92),  # B4
    (72, 7.0,  1.0, 102),  # C5 peak
    # Measure 2 — chord accompaniment
    (55, 4.0,  2.0,  54),  # G3
    (59, 4.0,  2.0,  48),  # B3
    (62, 4.0,  2.0,  48),  # D4
    (50, 6.0,  2.0,  54),  # D3
    (53, 6.0,  2.0,  48),  # F3
    (57, 6.0,  2.0,  48),  # A3
    # Measure 3 — descending return
    (71, 8.0,  0.5,  90),  # B4
    (69, 8.5,  0.5,  84),  # A4
    (67, 9.0,  0.5,  78),  # G4
    (65, 9.5,  0.5,  74),  # F4
    (64, 10.0, 1.0,  82),  # E4
    (62, 11.0, 0.5,  72),  # D4
    (60, 11.5, 0.5,  68),  # C4
    # Measure 3 — chord accompaniment
    (48, 8.0,  2.0,  52),  # C3
    (52, 8.0,  2.0,  48),  # E3
    (55, 8.0,  2.0,  48),  # G3
    (50, 10.0, 2.0,  52),  # D3
    (53, 10.0, 2.0,  48),  # F3
    (57, 10.0, 2.0,  48),  # A3
    # Measure 4 — resolution
    (67, 12.0, 0.5,  78),  # G4
    (65, 12.5, 0.5,  74),  # F4
    (64, 13.0, 1.0,  84),  # E4
    (62, 14.0, 0.5,  70),  # D4
    (60, 14.5, 1.5,  92),  # C4 final
    # Measure 4 — final tonic chord
    (48, 12.0, 4.0,  58),  # C3
    (52, 12.0, 4.0,  54),  # E3
    (55, 12.0, 4.0,  54),  # G3
    (60, 12.0, 2.5,  50),  # C4 (released as the final melody C4 enters)
]
df = DataFrame(
    PITCH    => [n[1] for n in notes_raw],
    START    => [n[2] for n in notes_raw],
    DURATION => [n[3] for n in notes_raw],
    VELOCITY => [n[4] for n in notes_raw],
)

# Plot: reads only df and the constants above
notes      = dropmissing(df, [PITCH, START, DURATION, VELOCITY])
pitches    = round.(Int, notes[!, PITCH])
starts     = Float32.(notes[!, START])
durations  = Float32.(notes[!, DURATION])
velocities = Float64.(notes[!, VELOCITY])

pitch_min   = minimum(pitches) - 1
pitch_max   = maximum(pitches) + 1
total_beats = Float32(ceil(maximum(starts .+ durations) / BEATS_PER_MEASURE) * BEATS_PER_MEASURE)
n_measures  = Int(total_beats) ÷ BEATS_PER_MEASURE
vel_hi      = max(127.0, maximum(velocities))  # MIDI velocity ceiling

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "piano-roll-midi · julia · makie · anyplot.ai",
    titlesize         = 22,
    titlecolor        = INK,
    xlabel            = "Time (beats)",
    ylabel            = "Pitch (note name)",
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
)

# Background rows: alternate white/black key shading
row_pitches = collect(max(pitch_min, 0):min(pitch_max, 127))  # keyboard rows exist for MIDI 0-127 only
poly!(ax, [Rect2f(0.0f0, p - 0.5f0, total_beats, 1.0f0) for p in row_pitches];
    color = [mod(p, 12) in BLACK_KEYS ? BLACK_KEY_BG : WHITE_KEY_BG for p in row_pitches],
)

# Vertical beat grid lines, stronger at measure boundaries
measure_step  = max(1, cld(n_measures, 32))  # keeps a very long piece to at most 32 measure lines
measure_beats = collect(0:(measure_step * BEATS_PER_MEASURE):Int(total_beats))
beat_lines    = measure_step == 1 ? [b for b in 0:Int(total_beats) if mod(b, BEATS_PER_MEASURE) != 0] : Int[]
vlines!(ax, Float32.(beat_lines); color = RGBAf(INK.r, INK.g, INK.b, 0.18f0), linewidth = 0.7f0)
vlines!(ax, Float32.(measure_beats); color = RGBAf(INK.r, INK.g, INK.b, 0.40f0), linewidth = 1.8f0)

# Note rectangles, colored by velocity (soft = low end of the ramp)
note_rects  = [Rect2f(starts[i], pitches[i] - 0.42f0, durations[i] - 0.04f0, 0.84f0)
               for i in eachindex(pitches)]
note_colors = [get(ANYPLOT_SEQ_MARKS, velocities[i] / vel_hi) for i in eachindex(pitches)]

poly!(ax, note_rects;
    color       = note_colors,
    strokecolor = RGBAf(INK.r, INK.g, INK.b, 0.6f0),
    strokewidth = 1.1f0,
)

# Y-axis ticks: note names for white-key pitches only (avoids crowding)
white_pitches = [p for p in row_pitches if !(mod(p, 12) in BLACK_KEYS)]
ax.yticks = (white_pitches, [string(NOTE_NAMES[mod(p, 12) + 1], div(p, 12) - 1) for p in white_pitches])

# X-axis ticks: every measure boundary
ax.xticks = (measure_beats, string.(measure_beats))

# Measure number labels at the top of each measure
for m in 1:measure_step:n_measures
    text!(ax, (m - 1) * Float32(BEATS_PER_MEASURE) + 0.12f0, Float32(pitch_max) + 0.3f0;
        text     = "Meas. $m",
        fontsize = 13,
        color    = INK_SOFT,
        align    = (:left, :center),
    )
end

xlims!(ax, -0.3f0, total_beats + 0.3f0)
ylims!(ax, pitch_min - 0.5f0, pitch_max + 0.8f0)

# Velocity colorbar: soft at the bottom, loud at the top
Colorbar(fig[1, 2];
    colormap         = ANYPLOT_SEQ_MARKS,
    limits           = (0.0, vel_hi),
    label            = "Velocity (soft → loud)",
    labelsize        = 15,
    labelcolor       = INK,
    ticksize         = 5,
    tickcolor        = INK_SOFT,
    ticklabelsize    = 12,
    ticklabelcolor   = INK_SOFT,
    ticks            = round.(Int, range(0, vel_hi; length = 5)),
    width            = 20,
    topspinecolor    = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    leftspinecolor   = INK_SOFT,
    rightspinecolor  = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.93))

save(joinpath(@__DIR__, "plot-$(THEME).png"), fig; px_per_unit = 2)
