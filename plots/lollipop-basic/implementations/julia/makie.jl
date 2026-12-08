# anyplot.ai
# lollipop-basic: Basic Lollipop Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME        = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG      = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK          = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT     = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (always first categorical series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const COUNTRY = "Country"                  # role: category
const SHARE = "Renewable Electricity Share (%)" # role: value

# Data: replace this block with your own table, for example df = CSV.read("energy.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    COUNTRY => ["Norway", "Iceland", "Austria", "Sweden", "New Zealand",
                "Germany", "UK", "Canada", "Australia", "USA"],
    SHARE => [98.0, 100.0, 71.0, 65.0, 84.0, 46.0, 39.0, 67.0, 24.0, 18.0],
)
sort!(df, SHARE)  # ascending so values rise left-to-right

# Plot: reads only df and the constants above
n = nrow(df)
values = Float64.(coalesce.(df[!, SHARE], NaN))
xs = collect(1:n)

# Stem point pairs for linesegments!: baseline, then value
stem_pts = Point2f[]
for (i, val) in enumerate(values)
    push!(stem_pts, Point2f(i, 0.0))
    push!(stem_pts, Point2f(i, val))
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "lollipop-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = COUNTRY,
    ylabel             = SHARE,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible  = false,
    xminorgridvisible  = false,
    xticks             = (xs, string.(df[!, COUNTRY])),
    xticklabelrotation = π / 6,
)

# Stems
linesegments!(ax, stem_pts; color = IMPRINT_PALETTE[1], linewidth = 2.5)

# Dots
scatter!(ax, xs, values;
    color       = IMPRINT_PALETTE[1],
    markersize  = 18,
    strokewidth = 2.0,
    strokecolor = PAGE_BG,
)

# Value labels above each dot
vmax = maximum(filter(!isnan, values))
for (i, val) in enumerate(values)
    isnan(val) && continue
    text!(ax, i, val + vmax * 0.03;
        text     = "$(round(Int, val))%",
        color    = INK_SOFT,
        fontsize = 12,
        align    = (:center, :bottom),
    )
end

ylims!(ax, 0, vmax * 1.15)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
