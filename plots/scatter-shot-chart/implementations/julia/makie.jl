# anyplot.ai
# scatter-shot-chart: Basketball Shot Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: made = success (green, position 1), missed = loss (red, position 5)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const COLOR_MADE   = IMPRINT_PALETTE[1]
const COLOR_MISSED = IMPRINT_PALETTE[5]

# Constants: NBA half-court dimensions in feet, basket at the origin
const HALF_WIDTH    = 25.0    # sidelines at x = ±25
const BASELINE_Y    = -5.25   # baseline, behind the basket
const HALF_COURT_Y  = 41.75   # half-court line
const KEY_HALF      = 8.0     # paint is 16 ft wide
const FT_LINE_Y     = 13.75   # free-throw line
const FT_RADIUS     = 6.0
const RESTRICTED_R  = 4.0
const THREE_R       = 23.75   # three-point arc radius
const CORNER_X      = 22.0    # corner three-point lines
const RIM_R         = 0.75
const BACKBOARD_Y   = -1.25
const BACKBOARD_HALF = 3.0
const CORNER_Y      = sqrt(THREE_R^2 - CORNER_X^2)   # where the corner lines meet the arc

# Columns: set these to your table's column names
const SHOT_X    = "x (ft from basket)"   # role: x
const SHOT_Y    = "y (ft from basket)"   # role: y
const SHOT_MADE = "made"                 # role: made
const SHOT_TYPE = "shot_type"            # role: shot_type

# Data: replace this block with your own table, for example df = CSV.read("shots.csv", DataFrame)
Random.seed!(42)

# Paint shots, high percentage (~56% FG)
n_paint = 80
x_paint = (rand(n_paint) .- 0.5) .* 13
y_paint = rand(n_paint) .* 12 .+ 0.5
made_paint = rand(n_paint) .< 0.56

# Mid-range shots, lower percentage (~40% FG)
x_mid_le = -8.0 .- rand(22) .* 6
y_mid_le = 9.0 .+ rand(22) .* 10
x_mid_ri = 8.0 .+ rand(22) .* 6
y_mid_ri = 9.0 .+ rand(22) .* 10
x_mid_to = (rand(26) .- 0.5) .* 14
y_mid_to = 15.0 .+ rand(26) .* 7
x_mid    = vcat(x_mid_le, x_mid_ri, x_mid_to)
y_mid    = vcat(y_mid_le, y_mid_ri, y_mid_to)
made_mid = rand(70) .< 0.40

# Three-point shots, longest range (~34% FG)
n_three = 150
θ_three = π .* rand(n_three)
r_three = max.(23.75 .+ randn(n_three) .* 1.5, 22.3)
x_three = clamp.(r_three .* cos.(θ_three), -24.5, 24.5)
y_three = max.(r_three .* sin.(θ_three), -4.5)
made_three = rand(n_three) .< 0.34

x_all = vcat(x_paint, x_mid, x_three)
y_all = vcat(y_paint, y_mid, y_three)

# Shot type follows from the position: beyond the arc, or in the corner strip
is_three = (hypot.(x_all, y_all) .>= THREE_R) .| ((abs.(x_all) .>= CORNER_X) .& (y_all .<= CORNER_Y))

df = DataFrame(
    SHOT_X    => x_all,
    SHOT_Y    => y_all,
    SHOT_MADE => vcat(made_paint, made_mid, made_three),
    SHOT_TYPE => ifelse.(is_three, "3-pointer", "2-pointer"),
)

# Plot: reads only df and the constants above
made   = df[df[!, SHOT_MADE] .=== true, :]
missed = df[df[!, SHOT_MADE] .=== false, :]

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title               = "scatter-shot-chart · julia · makie · anyplot.ai",
    titlesize           = 20,
    titlecolor          = INK,
    aspect              = DataAspect(),
    backgroundcolor     = PAGE_BG,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinevisible  = false,
    xticksvisible       = false,
    yticksvisible       = false,
    xticklabelsvisible  = false,
    yticklabelsvisible  = false,
    xgridvisible        = false,
    ygridvisible        = false,
)

# Court lines (basket at origin, dims in feet)
lc = INK_SOFT
lw = 2.0

# Half-court boundary
lines!(ax, [-HALF_WIDTH, HALF_WIDTH], [BASELINE_Y, BASELINE_Y]; color = lc, linewidth = lw)
lines!(ax, [-HALF_WIDTH, HALF_WIDTH], [HALF_COURT_Y, HALF_COURT_Y]; color = lc, linewidth = lw)
lines!(ax, [-HALF_WIDTH, -HALF_WIDTH], [BASELINE_Y, HALF_COURT_Y]; color = lc, linewidth = lw)
lines!(ax, [HALF_WIDTH, HALF_WIDTH], [BASELINE_Y, HALF_COURT_Y]; color = lc, linewidth = lw)

# Paint (key): 16 ft wide, baseline to free-throw line
lines!(ax, [-KEY_HALF, -KEY_HALF], [BASELINE_Y, FT_LINE_Y]; color = lc, linewidth = lw)
lines!(ax, [KEY_HALF, KEY_HALF], [BASELINE_Y, FT_LINE_Y]; color = lc, linewidth = lw)
lines!(ax, [-KEY_HALF, KEY_HALF], [FT_LINE_Y, FT_LINE_Y]; color = lc, linewidth = lw)

# Free-throw circle: top half solid, bottom half dashed
θ_ft_top = range(0.0, π, length = 120)
θ_ft_bot = range(π, 2π, length = 120)
lines!(ax, FT_RADIUS .* cos.(θ_ft_top), FT_LINE_Y .+ FT_RADIUS .* sin.(θ_ft_top); color = lc, linewidth = lw)
lines!(ax, FT_RADIUS .* cos.(θ_ft_bot), FT_LINE_Y .+ FT_RADIUS .* sin.(θ_ft_bot); color = lc, linewidth = lw, linestyle = :dash)

# Restricted-area arc (upper semicircle)
θ_rest = range(0.0, π, length = 120)
lines!(ax, RESTRICTED_R .* cos.(θ_rest), RESTRICTED_R .* sin.(θ_rest); color = lc, linewidth = lw)

# Three-point line: arc plus corner straight lines
θ_3start = atan(CORNER_Y, CORNER_X)
θ_3arc   = range(θ_3start, π - θ_3start, length = 200)
lines!(ax, THREE_R .* cos.(θ_3arc), THREE_R .* sin.(θ_3arc); color = lc, linewidth = lw)
lines!(ax, [CORNER_X, CORNER_X], [BASELINE_Y, CORNER_Y]; color = lc, linewidth = lw)
lines!(ax, [-CORNER_X, -CORNER_X], [BASELINE_Y, CORNER_Y]; color = lc, linewidth = lw)

# Basket rim and backboard
θ_rim = range(0.0, 2π, length = 80)
lines!(ax, RIM_R .* cos.(θ_rim), RIM_R .* sin.(θ_rim); color = lc, linewidth = lw + 0.5)
lines!(ax, [-BACKBOARD_HALF, BACKBOARD_HALF], [BACKBOARD_Y, BACKBOARD_Y]; color = lc, linewidth = lw + 1.0)

# Shot markers: shape adds a second channel besides color (xcross = missed, circle = made)
scatter!(ax, missed[!, SHOT_X], missed[!, SHOT_Y];
    color = (COLOR_MISSED, 0.70), markersize = 16,
    marker = :xcross,
    strokewidth = 0.5, strokecolor = PAGE_BG)

scatter!(ax, made[!, SHOT_X], made[!, SHOT_Y];
    color = (COLOR_MADE, 0.80), markersize = 15,
    marker = :circle,
    strokewidth = 0.7, strokecolor = PAGE_BG)

# Legend
elem_missed = MarkerElement(; color = COLOR_MISSED, marker = :xcross, markersize = 14)
elem_made   = MarkerElement(; color = COLOR_MADE,   marker = :circle, markersize = 14)

Legend(
    fig[2, 1],
    [elem_missed, elem_made],
    ["Missed ($(nrow(missed)))", "Made ($(nrow(made)))"];
    orientation     = :horizontal,
    tellwidth       = false,
    tellheight      = true,
    labelsize       = 14,
    labelcolor      = INK,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
)

xlims!(ax, -HALF_WIDTH - 2, HALF_WIDTH + 2)
ylims!(ax, BASELINE_Y - 2.75, HALF_COURT_Y + 2.25)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
