# anyplot.ai
# bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 87/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: columns take position 1, the line position 2
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const MONTH = "Month"                                      # role: period
const HOUSING_STARTS = "Housing starts (units)"            # role: bar_value
const BUILD_TIME = "Average build time (months)"           # role: line_value

# Data: replace this block with your own table, for example df = CSV.read("housing.csv", DataFrame)
df = DataFrame(
    MONTH => ["Jan 2025", "Feb 2025", "Mar 2025", "Apr 2025", "May 2025", "Jun 2025",
              "Jul 2025", "Aug 2025", "Sep 2025", "Oct 2025", "Nov 2025", "Dec 2025"],
    HOUSING_STARTS => [312, 298, 405, 486, 552, 590, 574, 548, 497, 431, 352, 287],
    BUILD_TIME => [8.4, 8.6, 8.5, 8.9, 9.3, 9.8, 10.1, 10.0, 9.7, 9.4, 9.0, 8.8],
)

# Plot: reads only df and the constants above
periods = string.(coalesce.(df[!, MONTH], ""))
x = 1:nrow(df)
bars = coalesce.(df[!, HOUSING_STARTS], NaN)
line = coalesce.(df[!, BUILD_TIME], NaN)
bar_top = maximum(skipmissing(df[!, HOUSING_STARTS]))
line_lo, line_hi = extrema(skipmissing(df[!, BUILD_TIME]))
line_pad = max(line_hi - line_lo, abs(line_hi) * 0.05, 1e-6) * 0.25
bar_color = IMPRINT_PALETTE[1]
line_color = IMPRINT_PALETTE[2]

title = "Housing Starts and Build Time · bar-line-dual-axis · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax_bars = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    xlabel = MONTH,
    ylabel = HOUSING_STARTS,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = bar_color,
    xticks = (x, periods),
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = bar_color,
    xtickcolor = INK_SOFT,
    ytickcolor = bar_color,
    leftspinecolor = bar_color,
    bottomspinecolor = INK_SOFT,
    topspinevisible = false,
    rightspinevisible = false,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    backgroundcolor = PAGE_BG,
)

ax_line = Axis(
    fig[1, 1];
    ylabel = BUILD_TIME,
    ylabelsize = 14,
    ylabelcolor = line_color,
    yaxisposition = :right,
    yticks = WilkinsonTicks(8; k_min = 6),
    yticklabelsize = 12,
    yticklabelcolor = line_color,
    ytickcolor = line_color,
    rightspinecolor = line_color,
    leftspinevisible = false,
    topspinevisible = false,
    bottomspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
    xminorgridvisible = false,
    yminorgridvisible = false,
    backgroundcolor = :transparent,
)
hidexdecorations!(ax_line)
linkxaxes!(ax_bars, ax_line)

barplot!(ax_bars, x, bars; color = bar_color, width = 0.62, strokewidth = 0)
ylims!(ax_bars, 0, bar_top * 1.12)

scatterlines!(
    ax_line, x, line;
    color = line_color,
    linewidth = 3.5,
    markersize = 16,
    markercolor = line_color,
    strokecolor = PAGE_BG,
    strokewidth = 2,
)
ylims!(ax_line, line_lo - line_pad, line_hi + line_pad)
xlims!(ax_bars, 0.4, nrow(df) + 0.6)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
