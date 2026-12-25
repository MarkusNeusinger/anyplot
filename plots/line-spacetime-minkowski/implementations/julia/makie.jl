# anyplot.ai
# line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-25

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK_MUTED =THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: green belongs to the moving observer, the other hues to the rest
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const BETA = 0.6                      # speed of the moving observer, v/c
const GAMMA = 1 / sqrt(1 - BETA^2)    # Lorentz factor
const EVENT = "event"
const WORLDLINE = "worldline"
boost(x, ct) = (GAMMA * (x - BETA * ct), GAMMA * (ct - BETA * x))   # (x, ct) → (x′, ct′)
unboost(xp, ctp) = (GAMMA * (xp + BETA * ctp), GAMMA * (ctp + BETA * xp))  # (x′, ct′) → (x, ct)
fmt(v) = replace(@sprintf("%.1f", v), "-" => "−", ".0" => "")

# Columns: set these to your table's column names
const OBJECT = "Object"                 # role: object
const KIND = "Kind"                     # role: kind
const STEP = "Step"                     # role: step
const POSITION = "Position x (cm)"      # role: x
const TIME = "Time ct (cm of light travel, 1 cm ≈ 33 ps)"  # role: ct

# Data: replace this block with your own table, for example df = CSV.read("spacetime.csv", DataFrame)
# A 234 MeV therapy proton leaves the treatment nozzle at 0.6 c towards the patient's
# isocenter 45 cm downstream; two scintillator flashes in the beam monitor happen at
# the same proton time but 18 cm of light travel apart in the treatment room.
df = DataFrame(
    OBJECT => [
        "Treatment nozzle", "Treatment nozzle",
        "Patient isocenter", "Patient isocenter",
        "Proton", "Proton",
        "Flash A", "Flash B", "Flash C",
    ],
    KIND => [WORLDLINE, WORLDLINE, WORLDLINE, WORLDLINE, WORLDLINE, WORLDLINE, EVENT, EVENT, EVENT],
    STEP => [1, 2, 1, 2, 1, 2, 1, 1, 1],
    POSITION => [0.0, 0.0, 45.0, 45.0, 0.0, 51.0, 10.0, 40.0, 55.0],
    TIME => [-25.0, 85.0, -25.0, 85.0, 0.0, 85.0, 30.0, 48.0, 25.0],
)

# Plot: reads only df and the constants above
xs = Float64.(coalesce.(df[!, POSITION], NaN))
cts = Float64.(coalesce.(df[!, TIME], NaN))
valid = filter(isfinite, vcat(xs, cts, 0.0))
span = maximum(valid) - minimum(valid)
lo, hi = minimum(valid) - 0.06 * span, maximum(valid) + 0.06 * span
far = 3 * (hi - lo)

raw_step = (hi - lo) / 8
mag = 10.0^floor(log10(raw_step))
tick_step = mag * minimum(filter(s -> s * mag >= raw_step, [1.0, 2.0, 5.0, 10.0]))
upright_ticks = (ceil(lo / tick_step) * tick_step):tick_step:hi

title = "Proton Therapy Beam at 0.6c · line-spacetime-minkowski · julia · makie · anyplot.ai"
fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlegap = 14,
    xlabel = POSITION,
    ylabel = TIME,
    xlabelsize = 16,
    ylabelsize = 16,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 13,
    yticklabelsize = 13,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    xticks = upright_ticks,
    yticks = upright_ticks,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    topspinevisible = false,
    rightspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
limits!(ax, lo, hi, lo, hi)

# Light cone: future and past in one neutral tint, elsewhere left open
cone_tint = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.13)
poly!(ax, Point2f[(0, 0), (far, far), (-far, far)]; color = cone_tint, strokewidth = 0)
poly!(ax, Point2f[(0, 0), (far, -far), (-far, -far)]; color = cone_tint, strokewidth = 0)
light_color = IMPRINT_PALETTE[4]
lines!(ax, [-far, far], [-far, far]; color = light_color, linewidth = 2.5, linestyle = (:dot, :dense))
lines!(ax, [-far, far], [far, -far]; color = light_color, linewidth = 2.5, linestyle = (:dot, :dense))
light_at = 0.86 * hi
text!(ax, light_at, light_at; text = "light, x = ct", color = light_color, fontsize = 15,
      rotation = π / 4, align = (:right, :bottom), offset = (-4, 6))

text!(ax, 0.5 * lo, 0.86 * hi; text = "FUTURE", color = INK_SOFT, fontsize = 17, font = :bold,
      align = (:center, :center))
text!(ax, 0.2 * lo, 0.6 * lo; text = "PAST", color = INK_SOFT, fontsize = 17, font = :bold,
      align = (:center, :center))
text!(ax, 0.88 * hi, 0.22 * hi; text = "ELSEWHERE", color = INK_SOFT, fontsize = 17, font = :bold,
      align = (:right, :center))
text!(ax, 0.98 * lo, 0.30 * lo; text = "ELSEWHERE", color = INK_SOFT, fontsize = 17, font = :bold,
      align = (:left, :center))

# Upright axes of the rest frame through the origin
lines!(ax, [lo, hi], [0, 0]; color = INK, linewidth = 1.6)
lines!(ax, [0, 0], [lo, hi]; color = INK, linewidth = 1.6)
text!(ax, hi, 0; text = "x", color = INK, fontsize = 20, font = :italic, align = (:right, :bottom), offset = (-4, 6))
text!(ax, 0, hi; text = "ct", color = INK, fontsize = 20, font = :italic, align = (:right, :top), offset = (-8, -4))

# Tilted axes of the moving observer: ct′ is x = β·ct, x′ is ct = β·x
green = IMPRINT_PALETTE[1]
lines!(ax, [BETA * -far, BETA * far], [-far, far]; color = green, linewidth = 1.6)
lines!(ax, [-far, far], [BETA * -far, BETA * far]; color = green, linewidth = 1.6)
text!(ax, BETA * hi, hi; text = "ct′", color = green, fontsize = 20, font = :bold_italic,
      align = (:left, :top), offset = (10, -4))
text!(ax, hi, BETA * hi; text = "x′", color = green, fontsize = 20, font = :bold_italic,
      align = (:right, :top), offset = (-4, -10))

# Tilted ticks: one primed unit is √((1+β²)/(1−β²)) times longer on the page
tick_len = 0.008 * (hi - lo)
primed_ticks = filter(!=(0), (floor(lo / tick_step) * tick_step):tick_step:hi)
for k in primed_ticks
    cx, cct = unboost(0.0, k)                       # point ct′ = k on the ct′ axis
    if lo < cx < hi && lo < cct < hi
        lines!(ax, [cx - tick_len, cx + tick_len], [cct + BETA * tick_len, cct - BETA * tick_len];
               color = green, linewidth = 2)
        text!(ax, cx, cct; text = fmt(k), color = green, fontsize = 12, align = (:right, :center), offset = (-8, 0))
    end
    xx, xct = unboost(k, 0.0)                       # point x′ = k on the x′ axis
    if lo < xx < hi && lo < xct < hi
        lines!(ax, [xx + BETA * tick_len, xx - BETA * tick_len], [xct - tick_len, xct + tick_len];
               color = green, linewidth = 2)
        text!(ax, xx, xct; text = fmt(k), color = green, fontsize = 12, align = (:left, :top), offset = (6, -6))
    end
end

# Worldlines: the one along the ct′ axis is the moving observer, drawn thicker in green
worldlines = df[coalesce.(df[!, KIND] .== WORLDLINE, false), :]
objects = unique(worldlines[!, OBJECT])
other_index = 0
for obj in objects
    global other_index
    rows = sort(worldlines[coalesce.(worldlines[!, OBJECT] .== obj, false), :], STEP)
    wx = Float64.(coalesce.(rows[!, POSITION], NaN))
    wct = Float64.(coalesce.(rows[!, TIME], NaN))
    known = isfinite.(wx) .& isfinite.(wct)
    any(known) || continue
    is_observer = all(abs.(wx[known] .- BETA .* wct[known]) .< 1e-6 * (hi - lo))
    is_observer || (other_index += 1)
    color = is_observer ? green : IMPRINT_PALETTE[mod1(other_index + 1, length(IMPRINT_PALETTE))]
    lines!(ax, wx, wct; color = color, linewidth = is_observer ? 6 : 5)
    if is_observer
        label_ct = 0.72 * hi                        # label along the worldline, on its left side
        text!(ax, BETA * label_ct, label_ct; text = "$(obj), v = $(fmt(BETA))c", color = green, fontsize = 16,
              font = :bold, rotation = atan(1 / BETA), align = (:center, :bottom), offset = (-8, 4))
    else
        first = findfirst(known)
        text!(ax, wx[first], max(wct[first], lo); text = string(obj), color = color, fontsize = 15, font = :bold,
              align = (:left, :bottom), offset = (8, 10))
    end
end

# Events, their projections onto the tilted axes, and lines of equal ct′
events = df[coalesce.(df[!, KIND] .== EVENT, false), :]
ex = Float64.(coalesce.(events[!, POSITION], NaN))
ect = Float64.(coalesce.(events[!, TIME], NaN))
shown = isfinite.(ex) .& isfinite.(ect)
primed = [boost(ex[i], ect[i]) for i in eachindex(ex)]
tol = 1e-6 * (hi - lo)

for ctp in unique(round.([p[2] for p in primed[shown]]; digits = 6))
    same = [i for i in findall(shown) if abs(primed[i][2] - ctp) < tol]
    length(same) >= 2 || continue
    x0, ct0 = unboost(0.0, ctp)
    lines!(ax, [x0 - far, x0 + far], [ct0 - BETA * far, ct0 + BETA * far]; color = green, linewidth = 2.2)
    sx = 0.97 * hi                                  # label at the right end, below the line
    text!(ax, sx, ct0 + BETA * (sx - x0); text = "simultaneous for the proton, ct′ = $(fmt(ctp))", color = green,
          fontsize = 13, rotation = atan(BETA), align = (:right, :top), offset = (0, -6))
end

for i in findall(shown)
    xp, ctp = primed[i]
    on_axis = abs(ex[i]) < tol || abs(ect[i]) < tol || abs(xp) < tol || abs(ctp) < tol
    if !on_axis
        fx, fct = unboost(0.0, ctp)                 # parallel to x′, ends on the ct′ axis
        lines!(ax, [ex[i], fx], [ect[i], fct]; color = green, linewidth = 2, linestyle = :dash)
        gx, gct = unboost(xp, 0.0)                  # parallel to ct′, ends on the x′ axis
        lines!(ax, [ex[i], gx], [ect[i], gct]; color = green, linewidth = 2, linestyle = :dash)
        scatter!(ax, [fx, gx], [fct, gct]; color = green, markersize = 9)
    end
end
# Coordinate boxes sit in a column at the left edge, clear of the worldlines, with a thin leader to each event
box_x = lo + 0.06 * (hi - lo)
box_gap = 0.075 * (hi - lo)
box_ct = Dict{Int, Float64}()
# An event in the right-hand elsewhere region gets its box right beside it instead of in the left column
beside = [i for i in findall(shown) if ex[i] > abs(ect[i])]
for i in sort(setdiff(findall(shown), beside); by = i -> ect[i])
    below = [v for v in values(box_ct)]
    box_ct[i] = isempty(below) ? ect[i] : max(ect[i], maximum(below) + box_gap)
    lines!(ax, [box_x, ex[i]], [box_ct[i], ect[i]]; color = INK_SOFT, linewidth = 1, linestyle = :dot)
end
scatter!(ax, ex[shown], ect[shown]; color = INK, markersize = 17, strokecolor = PAGE_BG, strokewidth = 2)
for i in findall(shown)
    xp, ctp = primed[i]
    bx, bct = i in beside ? (ex[i] + 0.055 * (hi - lo), ect[i] + 0.012 * (hi - lo)) : (box_x, box_ct[i])
    textlabel!(ax, bx, bct;
          text = "$(events[i, OBJECT])\n(x, ct) = ($(fmt(ex[i])), $(fmt(ect[i])))\n(x′, ct′) = ($(fmt(xp)), $(fmt(ctp)))",
          text_color = INK, fontsize = 13, text_align = (:left, :center), offset = (0, 0),
          justification = :left, background_color = ELEVATED_BG, strokecolor = INK_SOFT, strokewidth = 1,
          padding = 6, cornerradius = 4)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
