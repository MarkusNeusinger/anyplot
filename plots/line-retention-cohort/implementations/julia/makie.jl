# anyplot.ai
# line-retention-cohort: User Retention Curve by Cohort
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-20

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

# Imprint palette: all eight positions, one per cohort in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const TARGET = 20.0  # retention threshold the reference line marks, in percent

# Columns: set these to your table's column names
const WEEK = "Weeks Since Signup"        # role: time_period
const RETENTION = "Retention Rate (%)"   # role: retention_rate
const COHORT = "Signup Cohort"           # role: cohort
const COHORT_SIZE = "Cohort size"        # role: cohort_size

# Data: replace this block with your own table, for example df = CSV.read("retention.csv", DataFrame)
Random.seed!(42)
cohorts = ["Jan 2025", "Feb 2025", "Mar 2025", "Apr 2025"]
sizes = [1248, 1571, 2034, 2413]
weeks = 0:12
# Long-tail retention a * exp(-b * t) + c, normalised so t = 0 gives 100%; parameters improve Jan to Apr
a_vals = [55.0, 58.0, 62.0, 66.0]
b_vals = [0.30, 0.28, 0.26, 0.24]
c_vals = [13.0, 16.0, 18.0, 22.0]
raw = [a_vals[i] * exp(-b_vals[i] * t) + c_vals[i] for i in eachindex(cohorts) for t in weeks]
first_week = [a_vals[i] + c_vals[i] for i in eachindex(cohorts) for t in weeks]
df = DataFrame(
    WEEK => repeat(collect(weeks), length(cohorts)),
    RETENTION => raw ./ first_week .* 100.0,
    COHORT => repeat(cohorts; inner = length(weeks)),
    COHORT_SIZE => repeat(sizes; inner = length(weeks)),
)

# Plot: reads only df and the constants above
groups = unique(df[!, COHORT])
group_size = [first(skipmissing(df[df[!, COHORT] .== g, COHORT_SIZE])) for g in groups]
with_commas(n) = replace(string(n), r"(?<=\d)(?=(\d{3})+$)" => ",")
labels = ["$g (n=$(with_commas(n)))" for (g, n) in zip(groups, group_size)]
# Thicker lines for newer cohorts to emphasise improving retention
line_widths = length(groups) == 1 ? [3.0] : collect(range(2.0, 3.5; length = length(groups)))
week_min, week_max = extrema(skipmissing(df[!, WEEK]))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-retention-cohort · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = WEEK,
    ylabel             = RETENTION,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    yticks             = 0:20:100,
    xticks             = WilkinsonTicks(7),
)

ax.ytickformat = vs -> ["$(round(Int, v))%" for v in vs]

ylims!(ax, 0, 108)
xlims!(ax, week_min, week_max)

# Reference line first, so the curves are drawn in front of it
hlines!(ax, [TARGET];
    color     = INK_MUTED,
    linewidth = 1.5,
    linestyle = :dash,
)
text!(ax, "$(round(Int, TARGET))% target";
    position = (week_max - 0.3, TARGET - 1.5),
    align    = (:right, :top),
    fontsize = 12,
    color    = INK_MUTED,
)

for (i, g) in enumerate(groups)
    rows = df[df[!, COHORT] .== g, :]
    x = rows[!, WEEK]
    y = coalesce.(rows[!, RETENTION], NaN)
    lines!(ax, x, y;
        color     = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))],
        linewidth = line_widths[i],
        label     = labels[i],
    )
    scatter!(ax, x, y;
        color       = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))],
        markersize  = 10,
        strokewidth = 1,
        strokecolor = PAGE_BG,
    )
end

axislegend(ax;
    title           = COHORT,
    titlecolor      = INK,
    titlesize       = 12,
    position        = :rt,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    framevisible    = true,
    framewidth      = 0.8,
    labelcolor      = INK,
    labelsize       = 12,
    rowgap          = 4,
    padding         = (8, 8, 6, 6),
    margin          = (4, 4, 4, 4),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
