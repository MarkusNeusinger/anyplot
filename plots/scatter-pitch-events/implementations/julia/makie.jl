# anyplot.ai
# scatter-pitch-events: Soccer Pitch Event Map
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-21

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette, in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const EVENT_MARKERS = [:circle, :star5, :utriangle, :diamond]
const EVENT_SIZES   = [10, 20, 13, 13]

# Pitch surface and markings: green tones that work on both themes
const PITCH_FILL = THEME == "light" ? RGBAf(0.13, 0.55, 0.13, 0.10) : RGBAf(0.13, 0.55, 0.13, 0.18)
const PITCH_LINE = THEME == "light" ? RGBAf(0.1, 0.1, 0.1, 0.55) : RGBAf(0.9, 0.9, 0.85, 0.70)

# Pitch dimensions (FIFA standard, meters)
const PW = 105.0
const PH = 68.0

# Columns: set these to your table's column names
const X = "x (m)"                 # role: x
const Y = "y (m)"                 # role: y
const EVENT = "event_type"        # role: event_type
const OUTCOME = "outcome"         # role: outcome
const END_X = "end_x (m)"         # role: end_x
const END_Y = "end_y (m)"         # role: end_y

# Constants
const SUCCESS = "successful"      # level of OUTCOME drawn solid

# Data: replace this block with your own table, for example df = CSV.read("events.csv", DataFrame)
Random.seed!(42)

# Passes: 8-30 m, mostly forward, spread across the pitch
n_pass = 110
pass_x = clamp.(randn(n_pass) .* 25 .+ 58, 2, 103)
pass_y = clamp.(randn(n_pass) .* 18 .+ 34, 2, 66)
pass_len = 8 .+ 22 .* rand(n_pass)
pass_ang = randn(n_pass) .* 0.9
pass_end_x = clamp.(pass_x .+ pass_len .* cos.(pass_ang), 1, 104)
pass_end_y = clamp.(pass_y .+ pass_len .* sin.(pass_ang), 1, 67)
pass_ok = rand(n_pass) .> 0.25

# Shots: attacking third, ending at the goal mouth (x = 105, y = 30.3-37.7)
n_shot = 22
shot_x = clamp.(randn(n_shot) .* 7 .+ 88, 76, 98)
shot_y = clamp.(randn(n_shot) .* 12 .+ 34, 10, 58)
shot_end_y = clamp.(34 .+ randn(n_shot) .* 2.5, 30.3, 37.7)
shot_ok = rand(n_shot) .> 0.72

# Tackles: defensive and middle thirds, no end position
n_tackle = 48
tackle_x = clamp.(randn(n_tackle) .* 22 .+ 42, 2, 95)
tackle_y = clamp.(randn(n_tackle) .* 18 .+ 34, 2, 66)
tackle_ok = rand(n_tackle) .> 0.40

# Interceptions: defensive half, no end position
n_inter = 40
inter_x = clamp.(randn(n_inter) .* 18 .+ 35, 2, 80)
inter_y = clamp.(randn(n_inter) .* 18 .+ 34, 2, 66)
inter_ok = rand(n_inter) .> 0.35

outcome(ok) = [o ? SUCCESS : "unsuccessful" for o in ok]
df = DataFrame(
    X => vcat(pass_x, shot_x, tackle_x, inter_x),
    Y => vcat(pass_y, shot_y, tackle_y, inter_y),
    EVENT => vcat(fill("Pass", n_pass), fill("Shot", n_shot), fill("Tackle", n_tackle), fill("Interception", n_inter)),
    OUTCOME => vcat(outcome(pass_ok), outcome(shot_ok), outcome(tackle_ok), outcome(inter_ok)),
    END_X => vcat(pass_end_x, fill(PW, n_shot), fill(missing, n_tackle + n_inter)),
    END_Y => vcat(pass_end_y, shot_end_y, fill(missing, n_tackle + n_inter)),
)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_str = "scatter-pitch-events · julia · makie · anyplot.ai"
n_chars = length(title_str)
title_sz = n_chars > 67 ? round(Int, 20 * 67 / n_chars) : 20

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_sz,
    titlecolor         = INK,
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

# Pitch surface
poly!(ax,
    [Point2f(0, 0), Point2f(PW, 0), Point2f(PW, PH), Point2f(0, PH)];
    color = PITCH_FILL, strokecolor = PITCH_LINE, strokewidth = 2.0,
)

lw = 1.8  # line width for markings

# Halfway line and centre circle (radius 9.15 m)
lines!(ax, [PW/2, PW/2], [0, PH]; color = PITCH_LINE, linewidth = lw)
θ = LinRange(0, 2π, 120)
lines!(ax, PW/2 .+ 9.15 .* cos.(θ), PH/2 .+ 9.15 .* sin.(θ); color = PITCH_LINE, linewidth = lw)
scatter!(ax, [PW/2], [PH/2]; color = PITCH_LINE, markersize = 6)

# Penalty areas (16.5 m deep x 40.32 m wide) and goal areas (5.5 m x 18.32 m)
penalty_y_lo = (PH - 40.32) / 2
penalty_y_hi = (PH + 40.32) / 2
goal_y_lo = (PH - 18.32) / 2
goal_y_hi = (PH + 18.32) / 2
for (x0, x1, ylo, yhi) in [
        (0.0,        16.5, penalty_y_lo, penalty_y_hi),
        (PW - 16.5,  PW,   penalty_y_lo, penalty_y_hi),
        (0.0,        5.5,  goal_y_lo,    goal_y_hi),
        (PW - 5.5,   PW,   goal_y_lo,    goal_y_hi),
    ]
    poly!(ax, [Point2f(x0, ylo), Point2f(x1, ylo), Point2f(x1, yhi), Point2f(x0, yhi)];
        color = RGBAf(0, 0, 0, 0), strokecolor = PITCH_LINE, strokewidth = lw)
end

# Penalty arcs (radius 9.15 m around the penalty spot at 11 m)
arc_left = LinRange(-0.93, 0.93, 60)
lines!(ax, 11.0 .+ 9.15 .* cos.(arc_left), PH/2 .+ 9.15 .* sin.(arc_left); color = PITCH_LINE, linewidth = lw)
arc_right = LinRange(π - 0.93, π + 0.93, 60)
lines!(ax, (PW - 11.0) .+ 9.15 .* cos.(arc_right), PH/2 .+ 9.15 .* sin.(arc_right); color = PITCH_LINE, linewidth = lw)

# Corner arcs (radius 1 m), curving into the pitch
for (cx, cy, a1, a2) in [
        (0.0, 0.0, 0.0, π/2),
        (PW,  0.0, π/2, π),
        (PW,  PH,  π,   3π/2),
        (0.0, PH,  3π/2, 2π),
    ]
    θc = LinRange(a1, a2, 30)
    lines!(ax, cx .+ cos.(θc), cy .+ sin.(θc); color = PITCH_LINE, linewidth = lw)
end

# Goal posts (7.32 m wide, 2 m deep) at both ends
for (xa, xb) in [(0.0, -2.0), (PW, PW + 2.0)]
    lines!(ax, [xb, xb], [(PH - 7.32)/2, (PH + 7.32)/2]; color = PITCH_LINE, linewidth = lw + 0.5)
    lines!(ax, [xa, xb], [(PH - 7.32)/2, (PH - 7.32)/2]; color = PITCH_LINE, linewidth = lw + 0.5)
    lines!(ax, [xa, xb], [(PH + 7.32)/2, (PH + 7.32)/2]; color = PITCH_LINE, linewidth = lw + 0.5)
end

# Events: arrows underneath, markers on top; outcome shown by opacity
events = unique(df[!, EVENT])
leg_elements = []
leg_labels = String[]
for (k, ev) in enumerate(events)
    sub = df[isequal.(df[!, EVENT], ev), :]
    col = IMPRINT_PALETTE[mod1(k, length(IMPRINT_PALETTE))]
    mk = EVENT_MARKERS[mod1(k, length(EVENT_MARKERS))]
    msize = EVENT_SIZES[mod1(k, length(EVENT_SIZES))]
    alphas = [o == SUCCESS ? 0.9f0 : 0.35f0 for o in sub[!, OUTCOME]]

    arrow_rows = dropmissing(sub, [END_X, END_Y])
    if nrow(arrow_rows) > 0
        a_alpha = [o == SUCCESS ? 0.8f0 : 0.4f0 for o in arrow_rows[!, OUTCOME]]
        arrows2d!(ax,
            arrow_rows[!, X], arrow_rows[!, Y],
            arrow_rows[!, END_X] .- arrow_rows[!, X], arrow_rows[!, END_Y] .- arrow_rows[!, Y];
            color = [RGBAf(col.r, col.g, col.b, a) for a in a_alpha],
            shaftwidth = 1.4, tipwidth = 7, tiplength = 8,
        )
    end

    scatter!(ax, sub[!, X], sub[!, Y];
        color = [RGBAf(col.r, col.g, col.b, a) for a in alphas],
        marker = mk, markersize = msize,
        strokewidth = 0.6, strokecolor = PITCH_LINE,
    )

    push!(leg_elements, MarkerElement(color = col, marker = mk, markersize = msize + 4,
        strokewidth = 0.5, strokecolor = INK_SOFT))
    push!(leg_labels, "$ev (n=$(nrow(sub)))")
end

# Outcome note below the pitch
text!(ax, PW/2, -2.0;
    text     = "Filled = successful · Faded = unsuccessful · Arrows run from event to end position",
    color    = INK_MUTED,
    fontsize = 12,
    align    = (:center, :top),
)

xlims!(ax, -4, PW + 4)
ylims!(ax, -6, PH + 3)

Legend(
    fig[1, 2], leg_elements, leg_labels;
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 13,
    rowgap          = 6,
    padding         = (10, 10, 8, 8),
)

colsize!(fig.layout, 1, Relative(0.82))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
