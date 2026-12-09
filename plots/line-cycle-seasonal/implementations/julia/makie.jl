# anyplot.ai
# line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-15

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

Random.seed!(42)

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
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
const TITLE      = "Monthly Temperature Cycles · line-cycle-seasonal · julia · makie · anyplot.ai"
const TITLE_SIZE = round(Int, 20 * (length(TITLE) > 67 ? 67 / length(TITLE) : 1.0))
const GROUP_HALF = 0.42  # half-width of a month group around its integer x position

# Columns: set these to your table's column names
const MONTH = "Month"                       # role: season
const YEAR  = "Year"                        # role: cycle
const TEMP  = "Average Temperature (°C)"    # role: value

# Data: monthly average temperature (°C), mid-latitude city, 1994–2023; replace with your own table
Random.seed!(42)
base_temps   = [-3.2, -1.8, 4.5, 11.2, 17.8, 22.5, 25.1, 24.3, 18.6, 12.1, 4.8, -1.5]
month_names  = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
years        = 1994:2023
warming_rate = 0.04  # °C per year
df = DataFrame(
    MONTH => repeat(month_names; inner = length(years)),
    YEAR  => repeat(collect(years), length(month_names)),
    TEMP  => [base_temps[mi] + warming_rate * (y - first(years)) + randn() * 1.2
              for mi in eachindex(month_names) for y in years],
)

# Plot: reads only df and the constants above
months   = unique(df[!, MONTH])
n_months = length(months)
year_lo, year_hi = extrema(df[!, YEAR])

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = TITLE,
    titlesize          = TITLE_SIZE,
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
    xticks             = (collect(1:n_months), months),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

xlims!(ax, 0.5, n_months + 0.5)

# Seasonal groups: each month centered at its integer position ±GROUP_HALF
const SUBSERIES_COL = IMPRINT_PALETTE[1]  # #009E73 – brand green (annual subseries)
const MEAN_COL      = IMPRINT_PALETTE[3]  # #4467A3 – blue (monthly mean reference)

monthly_means = Float64[]

for (mi, month) in enumerate(months)
    center     = float(mi)
    rows       = sort(df[df[!, MONTH] .== month, :], YEAR)
    n_obs      = nrow(rows)
    x_range    = n_obs > 1 ? range(center - GROUP_HALF, center + GROUP_HALF; length = n_obs) : [center]
    y_vals     = coalesce.(rows[!, TEMP], NaN)
    group_mean = mean(skipmissing(rows[!, TEMP]))
    push!(monthly_means, group_mean)

    # Chronological subseries line within this month group
    lines!(ax, collect(x_range), y_vals;
           color     = (SUBSERIES_COL, 0.72),
           linewidth = 1.4)

    # Horizontal mean reference line — the key seasonal comparison element
    lines!(ax, [center - GROUP_HALF, center + GROUP_HALF], [group_mean, group_mean];
           color     = MEAN_COL,
           linewidth = 3.5)

    # Subtle vertical divider between month groups
    if mi < n_months
        vlines!(ax, center + 0.5;
                color     = RGBAf(INK.r, INK.g, INK.b, 0.10),
                linewidth = 0.8)
    end
end

# Seasonal arc: dashed curve connecting monthly means — highlights the annual cycle shape
arc_color = RGBAf(INK.r, INK.g, INK.b, 0.45)
lines!(ax, collect(1.0:n_months), monthly_means;
       color     = arc_color,
       linewidth = 1.5,
       linestyle = :dash)

# Legend
elem_sub  = LineElement(color = SUBSERIES_COL, linewidth = 1.4)
elem_mean = LineElement(color = MEAN_COL,       linewidth = 3.5)
elem_arc  = LineElement(color = arc_color,      linewidth = 1.5, linestyle = :dash)
Legend(
    fig[1, 2],
    [elem_sub, elem_mean, elem_arc],
    ["Annual observations\n($(year_lo)–$(year_hi))", "Monthly mean", "Seasonal arc"];
    framecolor      = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.35f0),
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK_SOFT,
    labelsize       = 12,
    patchsize       = (25, 14),
    padding         = (12, 12, 10, 10),
)

colsize!(fig.layout, 1, Relative(0.84))

# Warming trend annotation — makes the within-group slope insight explicit
Label(fig[2, 1:2];
      text    = "↑ Upward slope within each seasonal group reveals +0.04 °C yr⁻¹ warming signal (1994–2023)",
      fontsize = 11,
      color    = INK_MUTED,
      tellwidth = false,
      halign   = :left,
      padding  = (4, 0, 2, 4))

rowgap!(fig.layout, 1, 4)

save("plot-$(THEME).png", fig; px_per_unit = 2)
