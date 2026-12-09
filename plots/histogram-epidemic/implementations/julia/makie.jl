# anyplot.ai
# histogram-epidemic: Epidemic Curve (Epi Curve)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-30

using CairoMakie
using Colors
using DataFrames
using Random
using Dates

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette — confirmed: pos 1 (brand green), probable: pos 2 (lavender)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const AMBER = colorant"#DDCC77"   # semantic anchor — intervention events

# Columns: set these to your table's column names
const ONSET_DATE  = "Date of symptom onset"  # role: onset_date
const CASE_COUNT  = "Daily new cases"        # role: case_count
const CASE_TYPE   = "Case classification"    # role: case_type
const EVENT_DATE  = "Intervention date"      # role: events
const EVENT_LABEL = "Intervention"           # role: extra

# Data: replace this block with your own table, for example df = CSV.read("cases.csv", DataFrame)
# 90-day influenza-like outbreak, Oct–Dec 2023; one row per day and case class
Random.seed!(42)
days = 1:90
wave1 = [180.0 * exp(-0.5 * ((d - 22)^2) / 72.0) for d in days]
wave2 = [55.0 * exp(-0.5 * ((d - 62)^2) / 45.0) for d in days]
noise = randn(length(days)) .* 4.0
total_cases = max.(0, round.(Int, wave1 .+ wave2 .+ noise))
confirmed = round.(Int, total_cases .* 0.72)
event_rows = [25, 57]  # days that carry an intervention; the other rows leave it missing
df = DataFrame(
    ONSET_DATE => repeat(Date(2023, 10, 1) .+ Day.(days .- 1), 2),
    CASE_TYPE => repeat(["Confirmed", "Probable"]; inner = length(days)),
    CASE_COUNT => vcat(confirmed, total_cases .- confirmed),
    EVENT_DATE => [i in event_rows ? Date(2023, 10, 1) + Day(i - 1) : missing for i in 1:2*length(days)],
    EVENT_LABEL => [get(Dict(25 => "School closure", 57 => "Vaccination campaign"), i, missing) for i in 1:2*length(days)],
)

# Plot: reads only df and the constants above
first_date   = minimum(df[!, ONSET_DATE])
case_types   = unique(df[!, CASE_TYPE])
day_of(date) = Dates.value(date - first_date) + 1
day_index    = day_of.(df[!, ONSET_DATE])
n_days       = maximum(day_index)
daily_total  = [sum(df[day_index .== d, CASE_COUNT]) for d in 1:n_days]
cumulative   = cumsum(daily_total)
max_daily    = maximum(daily_total)

# Stacked barplot vectors (first class = stack 1 bottom, next on top)
stack_groups = [findfirst(isequal(t), case_types) for t in df[!, CASE_TYPE]]
bar_colors   = IMPRINT_PALETTE[mod1.(stack_groups, length(IMPRINT_PALETTE))]
events       = dropmissing(df, [EVENT_DATE, EVENT_LABEL])

# X-axis ticks — fortnightly + endpoints
tick_positions = unique(vcat(1, 15:15:n_days, n_days))
tick_labels    = [Dates.format(first_date + Day(d - 1), "d u") for d in tick_positions]

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

# Primary axis: daily case counts (left y-axis)
ax = Axis(
    fig[1, 1];
    title              = "histogram-epidemic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = ONSET_DATE,
    ylabel             = CASE_COUNT,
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
    xticks             = (tick_positions, tick_labels),
    xticklabelrotation = π / 6,
    xticklabelalign    = (:right, :center),
)

# Secondary axis: cumulative cases (right y-axis)
ax2 = Axis(
    fig[1, 1];
    yaxisposition      = :right,
    ylabel             = "Cumulative cases",
    ylabelsize         = 14,
    ylabelcolor        = INK_MUTED,
    yticklabelsize     = 12,
    yticklabelcolor    = INK_MUTED,
    ytickcolor         = INK_MUTED,
    rightspinecolor    = INK_MUTED,
    backgroundcolor    = :transparent,
    topspinevisible    = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)
hidexdecorations!(ax2)
linkxaxes!(ax, ax2)

# Stacked bars (epi curve histogram)
barplot!(ax, day_index, coalesce.(df[!, CASE_COUNT], NaN);
    stack       = stack_groups,
    color       = bar_colors,
    strokewidth = 0,
    width       = 1.0,
    gap         = 0,
)

# Cumulative line on secondary axis
lines!(ax2, 1:n_days, Float64.(cumulative);
    color     = INK_MUTED,
    linewidth = 2.0,
    linestyle = :dash,
)

# Intervention events — vertical lines with labels
for (event_date, label) in zip(events[!, EVENT_DATE], events[!, EVENT_LABEL])
    day = day_of(event_date)
    vlines!(ax, [Float64(day)]; color = AMBER, linewidth = 1.5, linestyle = :dash)
    text!(ax, day + 1, max_daily * 1.15;
        text    = label,
        fontsize = 12,
        color   = INK,
        align   = (:left, :center),
    )
end

# Axis limits
ylims!(ax, 0, max_daily * 1.25)
ylims!(ax2, 0, maximum(cumulative) * 1.3)
xlims!(ax, 0.5, n_days + 0.5)

# Legend
legend_entries = vcat(
    [PolyElement(color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokewidth = 0) for i in eachindex(case_types)],
    [
        LineElement(color = INK_MUTED, linewidth = 2.0, linestyle = :dash),
        LineElement(color = AMBER, linewidth = 1.5, linestyle = :dash),
    ],
)
legend_labels = vcat(case_types, ["Cumulative cases", EVENT_LABEL])

Legend(
    fig[1, 2],
    legend_entries,
    legend_labels;
    framecolor      = INK_SOFT,
    framevisible    = true,
    backgroundcolor = ELEVATED_BG,
    labelsize       = 12,
    labelcolor      = INK,
    padding         = (10, 10, 10, 10),
)

colsize!(fig.layout, 1, Relative(0.85))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
