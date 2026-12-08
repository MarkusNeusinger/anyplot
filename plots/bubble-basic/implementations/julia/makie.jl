# anyplot.ai
# bubble-basic: Basic Bubble Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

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
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const BUDGET  = "Production Budget (USD Millions)"  # role: x
const RATING  = "Critic Rating (out of 10)"         # role: y
const REVENUE = "Box Office Revenue (USD Millions)" # role: size

# Data: replace this block with your own table, for example df = CSV.read("films.csv", DataFrame)
Random.seed!(42)
n           = 90
budget_norm = rand(n) .^ 1.4                 # more indie films than tentpoles
budget      = 5.0 .+ 245.0 .* budget_norm
rating      = clamp.(5.0 .+ 2.5 .* budget_norm .+ 1.15 .* randn(n), 1.5, 9.8)
sweet_spot  = (budget .- 115.0) ./ 70.0
box_office  = clamp.(
    0.8 .* budget .* (1.0 .+ 1.8 .* exp.(-0.5 .* sweet_spot .^ 2)) .+ 25.0 .* randn(n),
    10.0, 900.0,
)
df = DataFrame(BUDGET => budget, RATING => rating, REVENUE => box_office)

# Plot: reads only df and the constants above
rows = dropmissing(df, [BUDGET, RATING, REVENUE])

# Marker diameter grows with sqrt(revenue), so bubble area is proportional to revenue
rev_min, rev_max = extrema(skipmissing(rows[!, REVENUE]))
bubble_size(v) = 15.0 + 42.0 * sqrt(clamp((v - rev_min) / (rev_max - rev_min), 0.0, 1.0))

title_str = "Film Portfolio Analysis · bubble-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = 29,
    titlecolor        = INK,
    xlabel            = BUDGET,
    ylabel            = RATING,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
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
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

scatter!(ax, rows[!, BUDGET], rows[!, RATING];
    color       = IMPRINT_PALETTE[1],
    markersize  = bubble_size.(rows[!, REVENUE]),
    alpha       = 0.5,
    strokewidth = 1.0,
    strokecolor = RGBAf(INK.r, INK.g, INK.b, 0.4),
)

# Size legend: reference bubbles span the data's revenue range, drawn like the data marks
ref_vals = round.(Int, range(rev_min, rev_max; length = 4))
size_elems = [
    MarkerElement(
        color       = (IMPRINT_PALETTE[1], 0.5),
        marker      = :circle,
        markersize  = bubble_size(v),
        strokewidth = 1.0,
        strokecolor = RGBAf(INK.r, INK.g, INK.b, 0.4),
    )
    for v in ref_vals
]

Legend(fig[1, 2],
    size_elems,
    "\$" .* string.(ref_vals) .* "M",
    "Box Office Revenue";
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK_SOFT,
    titlecolor      = INK,
    patchsize       = (64, 44),
    labelsize       = 16,
)

colgap!(fig.layout, 1, 18)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
