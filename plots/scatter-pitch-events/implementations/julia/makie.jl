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

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Event types take Imprint colours by their football role (semantic exception):
# pass = brand green, shot = matte red, tackle = blue, interception = ochre
# (a_ok / a_no: marker opacity by outcome; step: every n-th arrow drawn; arr_ok / arr_no: arrow opacity factor)
const SHOT_COLOR = IMPRINT_PALETTE[5]
const EVENT_STYLE = Dict(
    "pass"         => (color = IMPRINT_PALETTE[1], marker = :circle,    size = 9,  a_ok = 0.85f0, a_no = 0.30f0, step = 3, arr_ok = 0.82, arr_no = 0.35, width = 1.2, tip = 6),
    "shot"         => (color = SHOT_COLOR,         marker = :star5,     size = 18, a_ok = 0.90f0, a_no = 0.35f0, step = 1, arr_ok = 0.80, arr_no = 0.80, width = 1.5, tip = 7),
    "tackle"       => (color = IMPRINT_PALETTE[3], marker = :utriangle, size = 12, a_ok = 0.85f0, a_no = 0.30f0, step = 1, arr_ok = 0.82, arr_no = 0.35, width = 1.2, tip = 6),
    "interception" => (color = IMPRINT_PALETTE[4], marker = :diamond,   size = 12, a_ok = 0.85f0, a_no = 0.30f0, step = 1, arr_ok = 0.82, arr_no = 0.35, width = 1.2, tip = 6),
)
const SUCCESS_LABEL = "successful"  # outcome value drawn solid; every other outcome is faded

# Pitch surface: green tones that work on both themes
const PITCH_FILL = THEME == "light" ? RGBAf(0.13, 0.55, 0.13, 0.10) : RGBAf(0.13, 0.55, 0.13, 0.18)
const PITCH_LINE = THEME == "light" ? RGBAf(0.1, 0.1, 0.1, 0.55) : RGBAf(0.9, 0.9, 0.85, 0.70)

# Pitch dimensions (FIFA standard, metres)
const PW = 105.0
const PH = 68.0

# Columns: set these to your table's column names
const X_POS   = "x (m)"            # role: x
const Y_POS   = "y (m)"            # role: y
const EVENT   = "Event type"       # role: event_type
const OUTCOME = "Outcome"          # role: outcome
const END_X   = "end x (m)"        # role: end_x
const END_Y   = "end y (m)"        # role: end_y

# Data: replace this block with your own table, for example df = CSV.read("events.csv", DataFrame)
Random.seed!(42)

# Passes — spread across the pitch, mostly midfield and attacking third
n_pass = 110
pass_x = clamp.(randn(n_pass) .* 25 .+ 58, 2, 103)
pass_y = clamp.(randn(n_pass) .* 18 .+ 34, 2, 66)
pass_dx = randn(n_pass) .* 6
pass_dy = randn(n_pass) .* 4
pass_success = rand(n_pass) .> 0.25  # 75% success rate

# Shots — clustered in the attacking third
n_shot = 22
shot_x = clamp.(randn(n_shot) .* 8 .+ 88, 75, 103)
shot_y = clamp.(randn(n_shot) .* 12 .+ 34, 10, 58)
shot_dx = clamp.(randn(n_shot) .* 4 .+ 6, 1, 14)
shot_dy = randn(n_shot) .* 3
shot_success = rand(n_shot) .> 0.72  # ~28% on target

# Tackles — defensive and middle thirds
n_tackle = 48
tackle_x = clamp.(randn(n_tackle) .* 22 .+ 42, 2, 95)
tackle_y = clamp.(randn(n_tackle) .* 18 .+ 34, 2, 66)
tackle_success = rand(n_tackle) .> 0.40

# Interceptions — defensive half
n_inter = 40
inter_x = clamp.(randn(n_inter) .* 18 .+ 35, 2, 80)
inter_y = clamp.(randn(n_inter) .* 18 .+ 34, 2, 66)
inter_success = rand(n_inter) .> 0.35

df = DataFrame(
    X_POS => vcat(pass_x, shot_x, tackle_x, inter_x),
    Y_POS => vcat(pass_y, shot_y, tackle_y, inter_y),
    EVENT => vcat(fill("pass", n_pass), fill("shot", n_shot), fill("tackle", n_tackle), fill("interception", n_inter)),
    OUTCOME => [s ? "successful" : "unsuccessful" for s in vcat(pass_success, shot_success, tackle_success, inter_success)],
    # Only passes and shots have an end position; tackles and interceptions stay NaN
    END_X => vcat(pass_x .+ pass_dx .* 0.6, shot_x .+ shot_dx .* 0.7, fill(NaN, n_tackle + n_inter)),
    END_Y => vcat(pass_y .+ pass_dy .* 0.6, shot_y .+ shot_dy .* 0.7, fill(NaN, n_tackle + n_inter)),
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

# Pitch fill
poly!(ax,
    [Point2f(0, 0), Point2f(PW, 0), Point2f(PW, PH), Point2f(0, PH)];
    color = PITCH_FILL, strokecolor = PITCH_LINE, strokewidth = 2.0,
)

# Subtle red tint on the attacking third
attack_zone_alpha = THEME == "light" ? 0.045f0 : 0.08f0
poly!(ax,
    [Point2f(70, 0), Point2f(PW, 0), Point2f(PW, PH), Point2f(70, PH)];
    color = RGBAf(SHOT_COLOR.r, SHOT_COLOR.g, SHOT_COLOR.b, attack_zone_alpha), strokewidth = 0,
)

lw = 1.8  # line width for markings

# Halfway line
lines!(ax, [PW / 2, PW / 2], [0, PH]; color = PITCH_LINE, linewidth = lw)

# Centre circle (radius 9.15 m)
θ = LinRange(0, 2π, 120)
lines!(ax, PW / 2 .+ 9.15 .* cos.(θ), PH / 2 .+ 9.15 .* sin.(θ); color = PITCH_LINE, linewidth = lw)
scatter!(ax, [PW / 2], [PH / 2]; color = PITCH_LINE, markersize = 6)

# Penalty areas (16.5 m deep, 40.32 m wide) and goal areas (5.5 m deep, 18.32 m wide)
penalty_y_lo = (PH - 40.32) / 2
penalty_y_hi = (PH + 40.32) / 2
goal_y_lo = (PH - 18.32) / 2
goal_y_hi = (PH + 18.32) / 2
for (x0, x1, y0, y1) in [
        (0.0,       16.5, penalty_y_lo, penalty_y_hi),
        (PW - 16.5, PW,   penalty_y_lo, penalty_y_hi),
        (0.0,       5.5,  goal_y_lo,    goal_y_hi),
        (PW - 5.5,  PW,   goal_y_lo,    goal_y_hi),
    ]
    poly!(ax, [Point2f(x0, y0), Point2f(x1, y0), Point2f(x1, y1), Point2f(x0, y1)];
          color = RGBAf(0, 0, 0, 0), strokecolor = PITCH_LINE, strokewidth = lw)
end

# Penalty arcs (radius 9.15 m, centred on the penalty spots 11 m from each goal line)
arc_angles_left = LinRange(-0.93, 0.93, 60)
lines!(ax, 11.0 .+ 9.15 .* cos.(arc_angles_left), PH / 2 .+ 9.15 .* sin.(arc_angles_left);
       color = PITCH_LINE, linewidth = lw)
arc_angles_right = LinRange(π - 0.93, π + 0.93, 60)
lines!(ax, (PW - 11.0) .+ 9.15 .* cos.(arc_angles_right), PH / 2 .+ 9.15 .* sin.(arc_angles_right);
       color = PITCH_LINE, linewidth = lw)

# Corner arcs (radius 1 m), each curving into the pitch
for (cx, cy, a1, a2) in [
        (0.0, 0.0, 0.0,   π / 2),
        (PW,  0.0, π / 2, π),
        (PW,  PH,  π,     3π / 2),
        (0.0, PH,  3π / 2, 2π),
    ]
    θc = LinRange(a1, a2, 30)
    lines!(ax, cx .+ cos.(θc), cy .+ sin.(θc); color = PITCH_LINE, linewidth = lw)
end

# Goal posts (7.32 m wide, 2 m deep box behind each goal line)
for (x_line, x_back) in [(0.0, -2.0), (PW, PW + 2.0)]
    lines!(ax, [x_back, x_back], [(PH - 7.32) / 2, (PH + 7.32) / 2]; color = PITCH_LINE, linewidth = lw + 0.5)
    lines!(ax, [x_line, x_back], [(PH - 7.32) / 2, (PH - 7.32) / 2]; color = PITCH_LINE, linewidth = lw + 0.5)
    lines!(ax, [x_line, x_back], [(PH + 7.32) / 2, (PH + 7.32) / 2]; color = PITCH_LINE, linewidth = lw + 0.5)
end

# Pitch-third dividers and zone labels
divider_color = RGBAf(PITCH_LINE.r, PITCH_LINE.g, PITCH_LINE.b, 0.28)
lines!(ax, [35.0, 35.0], [0.0, PH]; color = divider_color, linewidth = 1.1, linestyle = :dash)
lines!(ax, [70.0, 70.0], [0.0, PH]; color = divider_color, linewidth = 1.1, linestyle = :dash)

zone_label_color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.75)
for (xc, lbl) in [(17.5, "Defensive"), (52.5, "Midfield"), (87.5, "Attacking")]
    text!(ax, xc, PH - 1.5; text = lbl, color = zone_label_color, fontsize = 11, align = (:center, :top))
end

text!(ax, 97.5, 56.0;
    text     = "Shot Zone",
    color    = RGBAf(SHOT_COLOR.r, SHOT_COLOR.g, SHOT_COLOR.b, 0.80),
    fontsize = 11,
    align    = (:center, :center),
)

# Events: one scatter per type, alpha encodes the outcome; missing cells drop out as NaN
xs = coalesce.(df[!, X_POS], NaN)
ys = coalesce.(df[!, Y_POS], NaN)
xe = coalesce.(df[!, END_X], NaN)
ye = coalesce.(df[!, END_Y], NaN)
is_success = coalesce.(df[!, OUTCOME] .== SUCCESS_LABEL, false)

event_types = collect(skipmissing(unique(df[!, EVENT])))
legend_elements = []
legend_labels = String[]
for (k, ev) in enumerate(event_types)
    st = get(EVENT_STYLE, ev, (color = IMPRINT_PALETTE[mod1(k, length(IMPRINT_PALETTE))], marker = :circle, size = 10,
                               a_ok = 0.85f0, a_no = 0.30f0, step = 1, arr_ok = 0.82, arr_no = 0.35, width = 1.2, tip = 6))
    sel = findall(coalesce.(df[!, EVENT] .== ev, false))
    alpha = [is_success[i] ? st.a_ok : st.a_no for i in sel]
    scatter!(ax, xs[sel], ys[sel];
        color       = [RGBAf(st.color.r, st.color.g, st.color.b, a) for a in alpha],
        marker      = st.marker,
        markersize  = st.size,
        strokewidth = 0.6,
        strokecolor = PITCH_LINE,
    )

    # Direction arrows from the event to its end position, thinned to every st.step-th
    with_end = findall(i -> !isnan(xe[i]) && !isnan(ye[i]), sel)
    arrow_k = with_end[1:st.step:end]
    if !isempty(arrow_k)
        arrow_i = sel[arrow_k]
        arrows2d!(ax, xs[arrow_i], ys[arrow_i], xe[arrow_i] .- xs[arrow_i], ye[arrow_i] .- ys[arrow_i];
            color      = [RGBAf(st.color.r, st.color.g, st.color.b,
                                alpha[k2] * (is_success[i] ? st.arr_ok : st.arr_no)) for (k2, i) in zip(arrow_k, arrow_i)],
            shaftwidth = st.width,
            tipwidth   = st.tip,
            tiplength  = st.tip,
        )
    end

    push!(legend_elements, MarkerElement(color = st.color, marker = st.marker,
        markersize = st.size + 5, strokewidth = 0.5, strokecolor = INK_SOFT))
    push!(legend_labels, "$(uppercasefirst(ev)) (n=$(length(sel)))")
end

xlims!(ax, -4, PW + 4)
ylims!(ax, -3, PH + 3)

Legend(
    fig[1, 2], legend_elements, legend_labels;
    framecolor      = INK_SOFT,
    framevisible    = true,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    titlecolor      = INK,
    title           = "Event Type\n(filled = successful)",
    titlesize       = 13,
    labelsize       = 12,
    rowgap          = 6,
    padding         = (10, 10, 8, 8),
)

text!(ax, PW / 2, -2.0;
    text     = "Filled = successful · Faded = unsuccessful",
    color    = INK_MUTED,
    fontsize = 12,
    align    = (:center, :top),
)

colsize!(fig.layout, 1, Relative(0.82))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
