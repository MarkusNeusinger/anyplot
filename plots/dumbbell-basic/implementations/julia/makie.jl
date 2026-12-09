# anyplot.ai
# dumbbell-basic: Basic Dumbbell Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-30

using CairoMakie
using Colors
using DataFrames

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const DEPARTMENT = "Department"                  # role: category
const PRE_SCORE  = "Pre-Program"                 # role: start_value
const POST_SCORE = "Post-Program"                # role: end_value
const SCORE_LABEL = "Satisfaction Score (1–10)"  # role: extra

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
df = DataFrame(
    DEPARTMENT => ["Engineering", "Marketing", "Finance", "Operations", "Sales",
                   "HR", "Legal", "Product", "Customer Success", "R&D"],
    PRE_SCORE  => [5.8, 6.2, 5.1, 6.5, 7.2, 6.8, 5.5, 6.0, 7.0, 5.3],
    POST_SCORE => [7.9, 7.8, 7.2, 8.1, 8.5, 8.2, 7.4, 7.8, 8.8, 7.1],
)

# Plot: reads only df and the constants above
# Sort ascending by improvement — largest gain lands at top
rows          = dropmissing(df, [DEPARTMENT, PRE_SCORE, POST_SCORE])
order         = sortperm(rows[!, POST_SCORE] .- rows[!, PRE_SCORE])
departments   = rows[!, DEPARTMENT][order]
before_scores = rows[!, PRE_SCORE][order]
after_scores  = rows[!, POST_SCORE][order]
improvements  = after_scores .- before_scores

n     = length(departments)
y_pos = Float64.(1:n)

x_lo = minimum(before_scores) - 0.9
x_hi = maximum(after_scores) + 1.2

# Segment endpoints: pairs [before, after] per category for linesegments!
seg_x = reduce(vcat, [[before_scores[i], after_scores[i]] for i in 1:n])
seg_y = reduce(vcat, [[y_pos[i],         y_pos[i]]        for i in 1:n])

title_str = "Employee Satisfaction · dumbbell-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = SCORE_LABEL,
    xlabelcolor        = INK,
    xlabelsize         = 14,
    ylabel             = DEPARTMENT,
    ylabelcolor        = INK,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    ytickwidth         = 0,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    yticks             = (y_pos, departments),
    xticks             = ceil(Int, x_lo):floor(Int, x_hi),
    xgridvisible       = true,
    ygridvisible       = false,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Connecting lines (subtle — should not overpower the dots)
linesegments!(ax, seg_x, seg_y; color = INK_MUTED, linewidth = 2.0)

# Dots: pre-program (first series, brand green) and post-program (lavender)
sc1 = scatter!(ax, before_scores, y_pos;
    color       = IMPRINT_PALETTE[1],
    markersize  = 18,
    strokewidth = 0,
    label       = PRE_SCORE,
)
sc2 = scatter!(ax, after_scores, y_pos;
    color       = IMPRINT_PALETTE[2],
    markersize  = 18,
    strokewidth = 0,
    label       = POST_SCORE,
)

# Gain delta labels centred above each segment
for i in 1:n
    mid_x = (before_scores[i] + after_scores[i]) / 2
    text!(ax, mid_x, y_pos[i] + 0.22;
        text     = "+$(round(improvements[i]; digits = 1))",
        color    = INK_SOFT,
        fontsize = 13,
        align    = (:center, :bottom),
    )
end

axislegend(ax;
    position        = :rt,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK_SOFT,
    labelsize       = 12,
    framewidth      = 1,
)

xlims!(ax, x_lo, x_hi)
ylims!(ax, 0.5, n + 0.8)

save("plot-$(THEME).png", fig; px_per_unit = 2)
