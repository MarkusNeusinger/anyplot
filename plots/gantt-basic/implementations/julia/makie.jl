# anyplot.ai
# gantt-basic: Basic Gantt Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Dates

# Theme tokens
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
TODAY = Date(2026, 3, 10)  # the current date the chart marks with a vertical line

# Columns: set these to your table's column names
const TASK = "Task"             # role: task
const START = "Start date"      # role: start
const END = "End date"          # role: end
const CATEGORY = "Category"     # role: category

# Data: replace this block with your own table, for example df = CSV.read("plan.csv", DataFrame)
df = DataFrame(
    TASK => [
        "Requirements Gathering", "System Design", "Database Architecture",
        "Backend Development", "Frontend Development", "API Integration",
        "Unit Testing", "Integration Testing", "User Acceptance Testing",
        "Production Deployment",
    ],
    START => Date.([
        "2026-01-05", "2026-01-12", "2026-01-26", "2026-02-02", "2026-02-16",
        "2026-03-02", "2026-03-16", "2026-03-23", "2026-03-30", "2026-04-06",
    ]),
    END => Date.([
        "2026-01-16", "2026-01-30", "2026-02-06", "2026-03-06", "2026-03-13",
        "2026-03-20", "2026-03-27", "2026-04-03", "2026-04-10", "2026-04-17",
    ]),
    CATEGORY => [
        "Planning", "Planning", "Development", "Development", "Development",
        "Development", "Testing", "Testing", "Testing", "Deployment",
    ],
)

# Plot: reads only df and the constants above
tasks = df[!, TASK]
n_tasks = length(tasks)
start_nums = Dates.value.(df[!, START])
end_nums = Dates.value.(df[!, END])
durations = end_nums .- start_nums
y_positions = collect(n_tasks:-1:1)  # first task plotted at the top
categories = unique(df[!, CATEGORY])

title_str = "Software Launch Plan · gantt-basic · julia · makie · anyplot.ai"
title_fontsize = length(title_str) > 67 ? round(Int, 20 * 67 / length(title_str)) : 20

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

month_starts = firstdayofmonth(minimum(df[!, START])):Month(1):lastdayofmonth(maximum(df[!, END]))

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_fontsize,
    titlecolor        = INK,
    xlabel            = "Date",
    ylabel            = TASK,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticklabelsize    = 13,
    yticklabelsize    = 13,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible      = false,
    yticks            = (y_positions, tasks),
    xticks            = (Dates.value.(month_starts), Dates.format.(month_starts, "u yyyy")),
)

for (i, cat) in enumerate(categories)
    idx = findall(==(cat), df[!, CATEGORY])
    barplot!(
        ax, y_positions[idx], end_nums[idx];
        fillto    = start_nums[idx],
        direction = :x,
        width     = 0.6,
        color     = IMPRINT_PALETTE[i],
        label     = cat,
    )
end

today_num = Dates.value(TODAY)
for i in 1:n_tasks
    label_x = end_nums[i] + 2
    if label_x - 2 <= today_num <= label_x + 5  # keep the label clear of the Today line
        label_x = today_num + 2
    end
    text!(
        ax, label_x, y_positions[i];
        text = "$(durations[i])d", color = INK_SOFT, fontsize = 12, align = (:left, :center),
    )
end

vlines!(ax, [today_num]; color = INK_SOFT, linestyle = :dash, linewidth = 2)
text!(
    ax, today_num + 2, n_tasks + 0.75;
    text = "Today", color = INK_SOFT, fontsize = 13, align = (:left, :bottom),
)

ylims!(ax, 0.3, n_tasks + 1.3)
xlims!(ax, minimum(start_nums) - 8, maximum(end_nums) + 14)

Legend(
    fig[1, 2], ax, CATEGORY;
    framevisible    = false,
    backgroundcolor = PAGE_BG,
    labelcolor      = INK_SOFT,
    labelsize       = 14,
    titlesize       = 14,
    titlecolor      = INK,
    patchsize       = (22, 22),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
