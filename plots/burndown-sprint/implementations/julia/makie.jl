# anyplot.ai
# burndown-sprint: Agile Sprint Burndown Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 brand green (Imprint palette — always first series)
    colorant"#C475FD",  # 2 lavender
    colorant"#4467A3",  # 3 blue
    colorant"#BD8233",  # 4 ochre
    colorant"#AE3030",  # 5 matte red (semantic anchor: bad / scope risk)
    colorant"#2ABCCD",  # 6 cyan
    colorant"#954477",  # 7 rose
    colorant"#99B314",  # 8 lime
]

# Constants
const WEEKDAYS    = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # day 0 of the sprint is a Monday
const WEEKEND_START = 5                                                # index of Sat in WEEKDAYS (0-based)

# Columns: set these to your table's column names
const DAY          = "Sprint Day"                  # role: day
const REMAINING    = "Story Points Remaining"      # role: remaining
const SCOPE_CHANGE = "Scope change (story points)" # role: scope_change

# Data: replace this block with your own table, for example df = CSV.read("sprint.csv", DataFrame)
# 10 working days (Mon-Fri x 2 weeks), 40 story points, +8 scope added on day 4 (Fri, week 1).
# Calendar days: 0=Mon ... 4=Fri 5=Sat 6=Sun 7=Mon ... 11=Fri
df = DataFrame(
    DAY          => [0,  1,  2,  3,  4,  7,  8,  9, 10, 11],
    REMAINING    => [40, 34, 28, 24, 28, 26, 19, 13,  7,  0],
    SCOPE_CHANGE => [0,  0,  0,  0,  8,  0,  0,  0,  0,  0],
)

# Plot: reads only df and the constants above
days      = coalesce.(df[!, DAY], NaN)
remaining = coalesce.(df[!, REMAINING], NaN)
first_day = minimum(skipmissing(df[!, DAY]))
last_day  = maximum(skipmissing(df[!, DAY]))
calendar  = floor(Int, first_day):ceil(Int, last_day)  # whole calendar days for ticks and weekends
top       = maximum(skipmissing(df[!, REMAINING]))

# Ideal burndown: straight line from the total scope at the start to zero on the last day
ideal_x = [first_day, last_day]
ideal_y = [first(remaining), 0.0]

# Gap between the actual step line and the ideal line, evaluated on a fine grid that also holds
# both sides of every step, so the tint follows the steps exactly
rows    = dropmissing(df, [DAY, REMAINING])
step_x  = Float64.(rows[!, DAY])
step_y  = Float64.(rows[!, REMAINING])
grid_x  = sort(unique(clamp.(vcat(collect(range(first_day, last_day; length = 2201)), step_x, step_x .- 1e-6),
                             first_day, last_day)))
actual_at(x) = step_y[searchsortedlast(step_x, x)]
grid_act = actual_at.(grid_x)
grid_ide = first(remaining) .* (1 .- (grid_x .- first_day) ./ max(last_day - first_day, 1))
behind_lo = grid_ide
behind_hi = max.(grid_act, grid_ide)   # actual above ideal: behind schedule
ahead_lo  = min.(grid_act, grid_ide)   # actual below ideal: ahead of schedule
ahead_hi  = grid_ide

# Weekend bands: each Saturday-Sunday pair inside the sprint
weekend_starts = [d for d in calendar if mod(d, 7) == WEEKEND_START]

# Scope changes: the rows where the total scope shifts
scope_rows = findall(x -> !ismissing(x) && x != 0, df[!, SCOPE_CHANGE])

# Title — includes descriptive prefix so "burndown-sprint" reads unambiguously
title_str = "Sprint Burndown · burndown-sprint · julia · makie · anyplot.ai"
n_chars   = length(title_str)
ratio     = n_chars > 67 ? 67.0 / n_chars : 1.0
title_fs  = max(14, round(Int, 20 * ratio))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_fs,
    titlecolor        = INK,
    xlabel            = DAY,
    ylabel            = REMAINING,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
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
    ygridcolor        = RGBAf(Float32(INK.r), Float32(INK.g), Float32(INK.b), 0.15f0),
    yminorgridvisible = false,
    xminorgridvisible = false,
    xticks            = (collect(calendar), [WEEKDAYS[mod1(d + 1, 7)] for d in calendar]),
)

# Weekend bands (Sat + Sun), clipped to the sprint
for s in weekend_starts
    vspan!(ax, s - 0.5, min(s + 1.5, last_day + 0.5); color = (INK_MUTED, 0.12))
end

# Schedule status tint between the two lines (matte red = behind, brand green = ahead)
band!(ax, grid_x, behind_lo, behind_hi; color = (IMPRINT_PALETTE[5], 0.4), label = "Behind schedule")
band!(ax, grid_x, ahead_lo, ahead_hi; color = (IMPRINT_PALETTE[1], 0.4), label = "Ahead of schedule")

# Ideal burndown reference (dashed, muted — below ideal means ahead of schedule)
lines!(ax, ideal_x, ideal_y;
    color     = INK_SOFT,
    linewidth = 2.0,
    linestyle = :dash,
    label     = "Ideal")

# Actual burndown step chart (Imprint brand green — first categorical series)
stairs!(ax, days, remaining;
    step      = :post,
    color     = IMPRINT_PALETTE[1],
    linewidth = 3.0,
    label     = "Actual")

# Scope change marker — dotted vertical at each day the total scope shifts (matte red semantic anchor)
for r in scope_rows
    vlines!(ax, [days[r]];
        color     = (IMPRINT_PALETTE[5], 0.75),
        linewidth = 1.8,
        linestyle = :dot)
    text!(ax, days[r] + 0.15, remaining[r] + 0.0625 * top;
        text     = "$(df[r, SCOPE_CHANGE] > 0 ? "+" : "")$(df[r, SCOPE_CHANGE]) pts scope",
        color    = INK,
        fontsize = 14,
        align    = (:left, :center))
end

# Weekend label
for s in weekend_starts
    text!(ax, s + 0.5, 1.0875 * top;
        text     = "Weekend",
        color    = INK_MUTED,
        fontsize = 11,
        align    = (:center, :center))
end

xlims!(ax, first_day - 0.5, last_day + 0.8)
ylims!(ax, -0.05 * top, 1.175 * top)

# Legend — top-right, below/ahead of schedule reading clear from colors
axislegend(ax;
    position        = :rt,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 12,
    patchsize       = (32, 16),
    padding         = (8, 8, 6, 6))

save("plot-$(THEME).png", fig; px_per_unit = 2)
