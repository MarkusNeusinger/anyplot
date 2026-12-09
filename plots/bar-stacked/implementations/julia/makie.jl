# anyplot.ai
# bar-stacked: Stacked Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 87/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette — 8 hues, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (ALWAYS first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const MONTH = "Month"                          # role: category
const SOURCE = "Energy Source"                 # role: component
const GENERATION = "Electricity Generation (GWh)"  # role: value

# Data
# Monthly grid-generation mix (GWh): fossil sources receding, renewables rising.
# Rows run bottom → top of each stack: legacy baseload first, renewables last.
df = DataFrame(
    MONTH => repeat(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"], 4),
    SOURCE => repeat(["Coal", "Natural Gas", "Wind", "Solar"]; inner = 8),
    GENERATION => [
        42.0, 38.0, 34.0, 30.0, 28.0, 26.0, 25.0, 24.0,
        30.0, 29.0, 28.0, 28.0, 27.0, 27.0, 26.0, 26.0,
        10.0, 11.0, 13.0, 15.0, 17.0, 19.0, 21.0, 22.0,
        6.0, 8.0, 10.0, 12.0, 15.0, 17.0, 19.0, 20.0,
    ],
)

# Plot
months = unique(df[!, MONTH])
sources = unique(df[!, SOURCE])
n_sources = length(sources)
x_idx = [findfirst(==(m), months) for m in df[!, MONTH]]
stack = [findfirst(==(s), sources) for s in df[!, SOURCE]]
# The last (top) source takes palette position 1, the one below it position 2, ...
palette_pos = n_sources + 1 .- stack
values = coalesce.(df[!, GENERATION], 0.0)
totals = [sum(values[x_idx .== i]) for i in eachindex(months)]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "bar-stacked · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = MONTH,
    ylabel             = GENERATION,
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
)
ax.xticks = (eachindex(months), months)

barplot!(
    ax, x_idx, values;
    stack = stack, color = IMPRINT_PALETTE[palette_pos], width = 0.72,
    strokewidth = 1.25, strokecolor = PAGE_BG,
)

text!(
    ax, eachindex(months), totals;
    text  = [string(round(Int, t)) for t in totals],
    align = (:center, :bottom),
    offset = (0, 6),
    color = INK,
    fontsize = 14,
    font = :bold,
    strokewidth = 0.75,
    strokecolor = PAGE_BG,
)

ylims!(ax, 0, maximum(totals) * 1.18)

elements = [PolyElement(color = IMPRINT_PALETTE[n_sources + 1 - i]) for i in n_sources:-1:1]
Legend(
    fig[1, 2], elements, reverse(sources), SOURCE;
    framevisible = false,
    labelcolor   = INK,
    labelsize    = 13,
    titlecolor   = INK,
    titlesize    = 14,
    titlefont    = :bold,
    titlehalign  = :left,
)

# --- Save -----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
