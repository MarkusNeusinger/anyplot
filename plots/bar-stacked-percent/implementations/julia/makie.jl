# anyplot.ai
# bar-stacked-percent: 100% Stacked Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Fixed (non-theme-adaptive) dark ink for segment labels drawn on the lighter
# Imprint hues — the underlying fill color never changes between themes, so
# the label color that contrasts against it shouldn't either.
const LABEL_DARK  = colorant"#1A1A17"
const LABEL_LIGHT = colorant"#FFFFFF"

# Semantic-exception color mapping (style guide "Semantic exception"):
# renewables carries a strong reader expectation of green, so brand green is
# reassigned to Renewables; ochre (earth/commodity) goes to Coal, blue
# (gas-flame association) to Natural Gas, lavender to Nuclear. Any other
# source falls back to its palette position.
const SOURCE_COLORS = Dict(
    "Coal"        => IMPRINT_PALETTE[4],
    "Natural Gas" => IMPRINT_PALETTE[3],
    "Nuclear"     => IMPRINT_PALETTE[2],
    "Renewables"  => IMPRINT_PALETTE[1],
)
const LABEL_COLORS = Dict(
    "Coal"        => LABEL_DARK,
    "Natural Gas" => LABEL_LIGHT,
    "Nuclear"     => LABEL_DARK,
    "Renewables"  => LABEL_LIGHT,
)

# Columns: set these to your table's column names
const YEAR       = "Year"              # role: category
const SOURCE     = "Source"            # role: component
const GENERATION = "Generation (TWh)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("generation.csv", DataFrame)
# Global electricity generation mix (TWh, illustrative) — one row per year and
# source. Coal share erodes as renewables scale up.
df = DataFrame(
    YEAR => repeat(["2010", "2013", "2016", "2019", "2022", "2025"]; inner = 4),
    SOURCE => repeat(["Coal", "Natural Gas", "Nuclear", "Renewables"], 6),
    GENERATION => [
        42.0, 23.0, 13.0,  8.0,
        41.0, 24.0, 11.0, 14.0,
        38.0, 25.0, 10.0, 20.0,
        33.0, 24.0, 10.0, 27.0,
        27.0, 23.0,  9.0, 35.0,
        21.0, 21.0,  9.0, 45.0,
    ],
)

# Plot: reads only df and the constants above
rows    = dropmissing(df, [YEAR, SOURCE, GENERATION])
years   = unique(rows[!, YEAR])
sources = unique(rows[!, SOURCE])
x       = [findfirst(==(y), years) for y in rows[!, YEAR]]
stack   = [findfirst(==(s), sources) for s in rows[!, SOURCE]]

# Normalize each year's rows so segments sum to exactly 100%.
year_totals = [sum(rows[rows[!, YEAR] .== y, GENERATION]) for y in years]
height      = 100 .* rows[!, GENERATION] ./ year_totals[x]
whole       = round(maximum(sum(height[x .== i]) for i in eachindex(years)))

source_colors = [
    get(SOURCE_COLORS, s, IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))])
    for (i, s) in enumerate(sources)
]
colors = source_colors[stack]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "bar-stacked-percent · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = YEAR,
    ylabel            = "Share of Electricity Generation (%)",
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = true,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yminorgridvisible = false,
)

barplot!(
    ax, x, height;
    stack       = stack,
    color       = colors,
    width       = 0.65,
    gap         = 0.25,
    strokewidth = 0,
)

ax.xticks = (eachindex(years), years)
ticks = 0:20:whole
ax.yticks = (ticks, ["$(round(Int, t))%" for t in ticks])

# --- Segment labels: percentage text where the segment has room -----------
for r in eachindex(height)
    pct = height[r]
    pct < 6.0 && continue
    y_top    = sum(height[(x .== x[r]) .& (stack .<= stack[r])])
    y_center = y_top - pct / 2
    text!(
        ax, Point2f(x[r], y_center);
        text     = "$(round(Int, pct))%",
        align    = (:center, :center),
        fontsize = 12,
        color    = get(LABEL_COLORS, sources[stack[r]], LABEL_LIGHT),
    )
end

# --- Callout: mark where renewables overtake coal --------------------------
# First year in which the leader of the last year passes the leader of the
# first year; no callout when they are the same source or never cross.
share = zeros(length(years), length(sources))
for r in eachindex(height)
    share[x[r], stack[r]] = height[r]
end
leader      = argmax(share[end, :])
incumbent   = argmax(share[1, :])
crossover_x = leader == incumbent ? nothing : findfirst(share[:, leader] .> share[:, incumbent])
if crossover_x !== nothing
    lines!(ax, [crossover_x, crossover_x], [whole, whole * 1.025]; color = INK_SOFT, linewidth = 1.5)
    text!(
        ax, Point2f(crossover_x, whole * 1.035);
        text     = "$(sources[leader]) overtake $(sources[incumbent])",
        align    = (:center, :bottom),
        fontsize = 13,
        color    = INK,
    )
end

Legend(
    fig[1, 2], [PolyElement(color = c) for c in source_colors], sources;
    labelcolor  = INK,
    labelsize   = 13,
    framevisible = false,
    backgroundcolor = PAGE_BG,
)

# Fix the y-range last so no later plot/legend call can reset it via autolimits.
ylims!(ax, 0, whole * 1.12)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
