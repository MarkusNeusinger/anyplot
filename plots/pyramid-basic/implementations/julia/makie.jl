# anyplot.ai
# pyramid-basic: Basic Pyramid Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID     = RGBAf(INK.r, INK.g, INK.b, 0.15)

# Imprint palette — Agree is positive sentiment (brand green, position 1),
# Disagree is negative sentiment (matte red, semantic anchor)
const AGREE_COLOR    = colorant"#009E73"
const DISAGREE_COLOR = colorant"#AE3030"

# Columns: set these to your table's column names
const POLICY   = "Policy"        # role: category
const DISAGREE = "Disagree (%)"  # role: value_left
const AGREE    = "Agree (%)"     # role: value_right

# Data — employee survey on workplace policies, sorted most- to least-agreed
df = DataFrame(
    POLICY => [
        "Flexible Hours",
        "Remote Work Days",
        "Four-Day Workweek",
        "Unlimited PTO Policy",
        "Open Floor Plan",
        "Annual Performance Reviews",
        "Mandatory Team Retreats",
        "Return-to-Office Mandate",
        "Mandatory Overtime",
    ],
    DISAGREE => [8, 15, 20, 24, 47, 52, 58, 68, 79],
    AGREE    => [82, 74, 68, 61, 39, 33, 28, 22, 12],
)

# Plot
policies = df[!, POLICY]
positions = 1:length(policies)
side_max = maximum(skipmissing(vcat(df[!, AGREE], df[!, DISAGREE])))
tick_max = floor(Int, side_max / 20) * 20
title_str = "Employee Policy Survey · pyramid-basic · julia · makie · anyplot.ai"
title_fontsize = round(Int, 20 * min(1.0, 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_fontsize,
    titlecolor        = INK,
    xlabel            = "Respondents",
    xlabelcolor       = INK,
    xlabelsize        = 14,
    xticklabelcolor   = INK_SOFT,
    xticklabelsize    = 12,
    xticks            = (-tick_max:20:tick_max, [string(abs(v)) * "%" for v in -tick_max:20:tick_max]),
    yticks            = (positions, policies),
    yticklabelcolor   = INK_SOFT,
    yticklabelsize    = 12,
    yreversed         = true,
    backgroundcolor   = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = GRID,
    ygridvisible       = false,
)
xlims!(ax, -side_max * 1.16, side_max * 1.16)

barplot!(ax, positions, -df[!, DISAGREE]; direction = :x, color = DISAGREE_COLOR, label = "Disagree")
barplot!(ax, positions, df[!, AGREE]; direction = :x, color = AGREE_COLOR, label = "Agree")
vlines!(ax, 0; color = INK_SOFT, linewidth = 1)

Legend(fig[1, 2], ax; framevisible = false, labelcolor = INK)
colsize!(fig.layout, 2, Auto(0.18))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
