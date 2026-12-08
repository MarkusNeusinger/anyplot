# anyplot.ai
# bar-horizontal: Horizontal Bar Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-05

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette position 1 — ALWAYS first (and here only) categorical series
const BRAND = colorant"#009E73"

# Columns: set these to your table's column names
const COUNTRY    = "Country"               # role: category
const POPULATION = "Population (Millions)" # role: value

# Data: replace this block with your own table, for example df = CSV.read("population.csv", DataFrame)
# Most populous countries, 2024 estimate (millions).
df = DataFrame(
    COUNTRY => ["India", "China", "United States", "Indonesia", "Pakistan",
                "Nigeria", "Brazil", "Bangladesh", "Russia", "Mexico"],
    POPULATION => [1441.0, 1425.0, 335.0, 279.0, 240.0, 227.0, 216.0, 173.0, 144.0, 130.0],
)

# Plot: reads only df and the constants above
# Rank largest to smallest; the y-axis grows upward, so rank 1 gets the top position.
ranked = sort(dropmissing(df, [COUNTRY, POPULATION]), POPULATION; rev = true)
n      = nrow(ranked)
values = ranked[!, POPULATION]
ypos   = n:-1:1
top    = maximum(skipmissing(values))

# Focal-point insight: the leader against the smallest ranked entry.
leader_ratio = round(top / minimum(skipmissing(values)); digits = 1)
subtitle = "$(ranked[1, COUNTRY]) leads the ranking with $(leader_ratio)× the population of " *
           "$(n)th-ranked $(ranked[n, COUNTRY])"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "bar-horizontal · julia · makie · anyplot.ai",
    titlesize         = 22,
    titlecolor        = INK,
    subtitle          = subtitle,
    subtitlesize      = 14,
    subtitlecolor     = INK_SOFT,
    xlabel            = POPULATION,
    xlabelsize        = 14,
    xlabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinevisible  = false,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible      = false,
    yticksvisible     = false,
    yticks            = (collect(ypos), string.(ranked[!, COUNTRY])),
)

# The leader's bar gets an outline as a deliberate focal point, the same brand fill as the rest.
barplot!(ax, collect(ypos)[2:end], values[2:end]; direction = :x, color = BRAND, width = 0.65)
barplot!(ax, [ypos[1]], [values[1]]; direction = :x, color = BRAND, width = 0.65,
         strokewidth = 2.5, strokecolor = INK)

# Value labels at the end of each bar; the leader's label is bolder to match the outline.
text!(ax, values[2:end] .+ top * 0.02, collect(ypos)[2:end];
      text = string.(round.(Int, values[2:end])),
      align = (:left, :center), fontsize = 12, color = INK_SOFT)

text!(ax, [values[1] + top * 0.02], [ypos[1]];
      text = [string(round(Int, values[1]))],
      align = (:left, :center), fontsize = 14, color = INK)

xlims!(ax, 0, top * 1.15)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
