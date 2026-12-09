# anyplot.ai
# line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-15

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Constants
const GROUP_HALF    = 0.42                # half-width of a month group on the x axis
const SUBSERIES_COL = IMPRINT_PALETTE[1]  # annual subseries
const MEAN_COL      = IMPRINT_PALETTE[3]  # monthly mean reference

# Columns: set these to your table's column names
const MONTH = "Month"                     # role: season
const YEAR  = "Year"                      # role: cycle
const TEMP  = "Average Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("temps.csv", DataFrame)
Random.seed!(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps  = [-3.2, -1.8, 4.5, 11.2, 17.8, 22.5, 25.1, 24.3, 18.6, 12.1, 4.8, -1.5]
years       = 1994:2023
df = DataFrame(
    MONTH => repeat(month_names; inner = length(years)),
    YEAR  => repeat(collect(years), length(month_names)),
    TEMP  => [base_temps[mi] + 0.04 * (y - first(years)) + randn() * 1.2
              for y in years, mi in eachindex(month_names)] |> vec,
)

# Plot: reads only df and the constants above
seasons   = unique(df[!, MONTH])
n_seasons = length(seasons)
first_yr  = minimum(df[!, YEAR])
last_yr   = maximum(df[!, YEAR])

# Pooled within-month warming slope (°C per year), for the annotation
slope = mean(
    let sub = dropmissing(df[df[!, MONTH] .== s, :], [YEAR, TEMP])
        cov(sub[!, YEAR], sub[!, TEMP]) / var(sub[!, YEAR])
    end for s in seasons
)

title_text = "Monthly Temperature Cycles · line-cycle-seasonal · julia · makie · anyplot.ai"
title_size = round(Int, 20 * (length(title_text) > 67 ? 67 / length(title_text) : 1.0))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_text,
    titlesize          = title_size,
    titlecolor         = INK,
    xlabel             = MONTH,
    ylabel             = TEMP,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticks             = (collect(1:n_seasons), seasons),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

xlims!(ax, 0.5, n_seasons + 0.5)

season_means = Float64[]
for (si, s) in enumerate(seasons)
    rows       = df[df[!, MONTH] .== s, :]
    rows       = sort(rows, YEAR)
    n_rows     = nrow(rows)
    x_range    = si - GROUP_HALF .+ 2 * GROUP_HALF .* (0:n_rows-1) ./ max(n_rows - 1, 1)
    group_mean = mean(skipmissing(rows[!, TEMP]))
    push!(season_means, group_mean)

    # Chronological subseries line within this month group
    lines!(ax, collect(x_range), coalesce.(rows[!, TEMP], NaN);
           color     = (SUBSERIES_COL, 0.72),
           linewidth = 1.4)

    # Horizontal mean reference line, the key seasonal comparison element
    lines!(ax, [si - GROUP_HALF, si + GROUP_HALF], [group_mean, group_mean];
           color     = MEAN_COL,
           linewidth = 3.5)

    # Subtle vertical divider between month groups
    if si < n_seasons
        vlines!(ax, si + 0.5;
                color     = RGBAf(INK.r, INK.g, INK.b, 0.10),
                linewidth = 0.8)
    end
end

# Seasonal arc: dashed curve connecting the monthly means
arc_color = RGBAf(INK.r, INK.g, INK.b, 0.65)
lines!(ax, collect(1.0:n_seasons), season_means;
       color     = arc_color,
       linewidth = 2.2,
       linestyle = :dash)

# Legend
elem_sub  = LineElement(color = SUBSERIES_COL, linewidth = 1.4)
elem_mean = LineElement(color = MEAN_COL,       linewidth = 3.5)
elem_arc  = LineElement(color = arc_color,      linewidth = 2.2, linestyle = :dash)
Legend(
    fig[1, 2],
    [elem_sub, elem_mean, elem_arc],
    ["Annual observations\n($(first_yr)–$(last_yr))", "Monthly mean", "Seasonal arc"];
    framecolor      = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.35f0),
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK_SOFT,
    labelsize       = 12,
    patchsize       = (25, 14),
    padding         = (12, 12, 10, 10),
)

colsize!(fig.layout, 1, Relative(0.84))

# Warming trend annotation, derived from the data
Label(fig[2, 1:2];
      text      = "↑ Upward slope within each seasonal group reveals +$(round(slope; digits = 2)) °C yr⁻¹ warming signal ($(first_yr)–$(last_yr))",
      fontsize  = 13,
      color     = INK_MUTED,
      tellwidth = false,
      halign    = :left,
      padding   = (4, 0, 2, 4))

rowgap!(fig.layout, 1, 4)
rowsize!(fig.layout, 2, Fixed(40))

save("plot-$(THEME).png", fig; px_per_unit = 2)
