# anyplot.ai
# bar-pareto: Pareto Chart with Cumulative Line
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

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red (semantic: threshold / error)
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
const THRESHOLD = 80.0  # the Pareto 80/20 reference line, in percent

# Columns: set these to your table's column names
const CATEGORY = "Issue Category"  # role: category
const COUNT    = "Ticket Count"    # role: count

# Data: replace this block with your own table, for example df = CSV.read("tickets.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    CATEGORY => ["Billing Issues", "Login Problems", "Delivery Delays",
                 "Product Damage", "Wrong Item", "App Crashes", "Other"],
    COUNT    => [342, 289, 213, 178, 145, 98, 65],
)

# Plot: reads only df and the constants above
rows    = sort(dropmissing(df, [CATEGORY, COUNT]), COUNT; rev = true)
labels  = string.(rows[!, CATEGORY])
counts  = rows[!, COUNT]
n       = length(counts)
xs      = collect(1:n)
cum_pct = cumsum(counts) ./ sum(counts) .* 100

# Interpolated x where the cumulative line first reaches the threshold
cross_idx = findfirst(cum_pct .>= THRESHOLD)
cross_x   = cross_idx == 1 ? 1.0 :
            xs[cross_idx - 1] +
            (THRESHOLD - cum_pct[cross_idx - 1]) /
            (cum_pct[cross_idx] - cum_pct[cross_idx - 1])

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

# Primary axis: bars (left y = counts)
ax1 = Axis(
    fig[1, 1];
    title              = "bar-pareto · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = CATEGORY,
    ylabel             = COUNT,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    topspinevisible    = false,
    rightspinevisible  = false,
    backgroundcolor    = PAGE_BG,
    xticks             = (xs, labels),
    xticklabelrotation = π / 4,
    xticklabelalign    = (:right, :top),
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    yminorgridvisible  = false,
    xminorgridvisible  = false,
)

# Secondary axis: cumulative % line (right y = 0-100%)
ax2 = Axis(
    fig[1, 1];
    yaxisposition      = :right,
    ylabel             = "Cumulative %",
    ylabelcolor        = INK,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    rightspinecolor    = INK_SOFT,
    topspinevisible    = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    backgroundcolor    = :transparent,
    yticks             = (collect(0:20:100), ["0%", "20%", "40%", "60%", "80%", "100%"]),
    yticklabelsize     = 12,
    ylabelsize         = 14,
    xgridvisible       = false,
    ygridvisible       = false,
)
hidexdecorations!(ax2)
linkxaxes!(ax1, ax2)

# Both axes start at zero on the floor, so the bar baseline and 0% coincide
ylims!(ax1, 0, maximum(counts) * 1.1)
ylims!(ax2, 0, 110)

# Bars (descending order, Imprint brand green)
barplot!(ax1, xs, counts;
    color       = IMPRINT_PALETTE[1],
    strokecolor = PAGE_BG,
    strokewidth = 1,
    gap         = 0.15,
)

# Threshold line (matte red dashed, the style guide's semantic anchor)
hlines!(ax2, [THRESHOLD];
    color     = IMPRINT_PALETTE[5],
    linestyle = :dash,
    linewidth = 1.8,
)

# Cumulative % line with markers at bar centers
lines!(ax2, xs, cum_pct;
    color     = IMPRINT_PALETTE[3],
    linewidth = 2.5,
)
scatter!(ax2, xs, cum_pct;
    color        = IMPRINT_PALETTE[3],
    markersize   = 10,
    strokewidth  = 1.0,
    strokecolor  = PAGE_BG,
)

# Threshold crossing: diamond + label reveal the "vital few"
scatter!(ax2, [cross_x], [THRESHOLD];
    color       = IMPRINT_PALETTE[5],
    marker      = :diamond,
    markersize  = 14,
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
)
text!(ax2, [cross_x + 0.2], [THRESHOLD + 9];
    text     = ["Top $(cross_idx) of $(n) categories"],
    color    = INK,
    fontsize = 12,
    align    = [(:left, :bottom)],
)

Legend(
    fig[1, 2],
    [
        PolyElement(color = IMPRINT_PALETTE[1], strokecolor = PAGE_BG, strokewidth = 1),
        LineElement(color = IMPRINT_PALETTE[3], linewidth = 2.5),
        LineElement(color = IMPRINT_PALETTE[5], linestyle = :dash, linewidth = 1.8),
    ],
    [COUNT, "Cumulative %", "$(round(Int, THRESHOLD))% Threshold"],
    framecolor       = INK_SOFT,
    backgroundcolor  = ELEVATED_BG,
    labelcolor       = INK,
    labelsize        = 12,
    patchsize        = (24, 10),
    margin           = (8, 8, 8, 8),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
