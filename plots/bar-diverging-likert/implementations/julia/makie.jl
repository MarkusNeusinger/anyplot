# anyplot.ai
# bar-diverging-likert: Likert Scale Diverging Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

Random.seed!(42)

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint ordered categories — Likert steps of one diverging ramp (marks stops):
# matte red pole (disagree) -> grey midpoint (neutral) -> brand green pole (agree)
const LIKERT_MID  = THEME == "light" ? colorant"#6B6A63" : colorant"#686762"
const LIKERT_RAMP = cgrad([colorant"#AE3030", LIKERT_MID, colorant"#009E73"])
const COL_SD = LIKERT_RAMP[0.0]   # Strongly Disagree: red pole
const COL_D  = LIKERT_RAMP[0.25]  # Disagree
const COL_N  = LIKERT_RAMP[0.5]   # Neutral: grey midpoint
const COL_A  = LIKERT_RAMP[0.75]  # Agree
const COL_SA = LIKERT_RAMP[1.0]   # Strongly Agree: green pole

# Columns: set these to your table's column names
const QUESTION = "Question"                    # role: question
const STRONGLY_DISAGREE = "Strongly Disagree"  # role: strongly_disagree
const DISAGREE = "Disagree"                    # role: disagree
const NEUTRAL = "Neutral"                      # role: neutral
const AGREE = "Agree"                          # role: agree
const STRONGLY_AGREE = "Strongly Agree"        # role: strongly_agree

# Data: employee engagement survey (10 items, 5-point Likert scale, rows sum to 100)
Random.seed!(42)
df = DataFrame(
    QUESTION => [
        "Work-Life Balance", "Team Collaboration", "Management Support",
        "Career Development", "Compensation & Benefits", "Learning Opportunities",
        "Job Security", "Company Culture", "Tools & Resources", "Internal Communication",
    ],
    STRONGLY_DISAGREE => [5, 3, 8, 10, 12, 4, 6, 5, 9, 7],
    DISAGREE          => [12, 8, 15, 18, 20, 10, 11, 9, 16, 13],
    NEUTRAL           => [18, 12, 20, 22, 25, 16, 19, 14, 21, 17],
    AGREE             => [42, 45, 38, 32, 28, 48, 40, 44, 35, 40],
    STRONGLY_AGREE    => [23, 32, 19, 18, 15, 22, 24, 28, 19, 23],
)

# Plot: reads only df and the constants above
levels = [STRONGLY_DISAGREE, DISAGREE, NEUTRAL, AGREE, STRONGLY_AGREE]
level_cols = [COL_SD, COL_D, COL_N, COL_A, COL_SA]
share(col) = Float64.(coalesce.(df[!, col], 0.0))

# Sort ascending by net agreement (SA + A - SD - D): most negative at the bottom
net_score = share(STRONGLY_AGREE) .+ share(AGREE) .- share(STRONGLY_DISAGREE) .- share(DISAGREE)
order     = sortperm(net_score)

questions = df[!, QUESTION][order]
sd = share(STRONGLY_DISAGREE)[order]; d = share(DISAGREE)[order]; n = share(NEUTRAL)[order]
a  = share(AGREE)[order];             sa = share(STRONGLY_AGREE)[order]

n_q    = length(questions)
y_pos  = collect(1.0:Float64(n_q))
n_half = n ./ 2.0

# Segment x-offsets for percentage label placement
sd_off = -(sd .+ d .+ n_half)
d_off  = -(d .+ n_half)
a_off  =  n_half
sa_off =  n_half .+ a

# Title with length-aware fontsize
title_str = "Employee Engagement Survey · bar-diverging-likert · julia · makie · anyplot.ai"
title_fs  = length(title_str) > 67 ? round(Int, 20 * 67 / length(title_str)) : 20

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_fs,
    titlecolor         = INK,
    xlabel             = "← $(DISAGREE)        Response Share (%)        $(AGREE) →",
    xlabelcolor        = INK,
    xlabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelcolor    = INK_SOFT,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = :transparent,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = true,
    ygridvisible       = false,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12f0),
    yticks             = (y_pos, questions),
)

ax.xtickformat = vs -> ["$(abs(round(Int, v)))%" for v in vs]

# Stacked horizontal bars using barplot! with direction=:x — idiomatic Makie approach.
# Left side: N/2 (innermost, stack=1), D (stack=2), SD (stack=3) — negative widths stack leftward.
barplot!(ax,
    vcat(y_pos, y_pos, y_pos),
    vcat(-n_half, -d, -sd);
    direction   = :x,
    stack       = vcat(fill(1, n_q), fill(2, n_q), fill(3, n_q)),
    color       = vcat(fill(COL_N, n_q), fill(COL_D, n_q), fill(COL_SD, n_q)),
    gap         = 0.26,
    strokewidth = 0,
)

# Right side: N/2 (innermost, stack=1), A (stack=2), SA (stack=3) — positive widths stack rightward.
barplot!(ax,
    vcat(y_pos, y_pos, y_pos),
    vcat(n_half, a, sa);
    direction   = :x,
    stack       = vcat(fill(1, n_q), fill(2, n_q), fill(3, n_q)),
    color       = vcat(fill(COL_N, n_q), fill(COL_A, n_q), fill(COL_SA, n_q)),
    gap         = 0.26,
    strokewidth = 0,
)

# Center reference line
vlines!(ax, [0.0]; color = INK_SOFT, linewidth = 2.0, linestyle = :solid)

# Percentage labels inside segments ≥ 8%
label_fs = 10

for i in 1:n_q
    yi = y_pos[i]
    for (x0, w) in [
        (sd_off[i], sd[i]),
        (d_off[i],  d[i]),
        (a_off[i],  a[i]),
        (sa_off[i], sa[i]),
    ]
        if w >= 8.0
            text!(ax, x0 + w / 2, yi;
                  text     = "$(round(Int, w))%",
                  align    = (:center, :center),
                  color    = colorant"#FFFFFF",
                  fontsize = label_fs)
        end
    end
    # One label for the whole neutral share, set in its right half so the 0 % line stays clear of it
    text!(ax, n_half[i] / 2, yi;
          text     = "$(round(Int, n[i]))%",
          align    = (:center, :center),
          color    = colorant"#FFFFFF",
          fontsize = label_fs)
end

# x-axis padding to avoid tight right/left margins
max_right = maximum(n_half .+ a .+ sa)
max_left  = maximum(sd .+ d .+ n_half)
xlims!(ax, -(max_left + 8), max_right + 8)
ax.xticks = collect(-20 * floor(Int, (max_left + 8) / 20):20:20 * floor(Int, (max_right + 8) / 20))

# Legend (horizontal, frameless)
Legend(
    fig[2, 1],
    [
        PolyElement(color = COL_SD,    strokecolor = :transparent),
        PolyElement(color = COL_D,     strokecolor = :transparent),
        PolyElement(color = COL_N,     strokecolor = :transparent),
        PolyElement(color = COL_A,     strokecolor = :transparent),
        PolyElement(color = COL_SA,    strokecolor = :transparent),
    ],
    levels;
    orientation     = :horizontal,
    framevisible    = false,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK_SOFT,
    labelsize       = 12,
    patchsize       = (24, 14),
    tellwidth       = false,
    tellheight      = true,
)

rowsize!(fig.layout, 2, Fixed(60))

save("plot-$(THEME).png", fig; px_per_unit = 2)
