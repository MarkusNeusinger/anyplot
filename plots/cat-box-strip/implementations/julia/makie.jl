# anyplot.ai
# cat-box-strip: Box Plot with Strip Overlay
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DOSE = "Caffeine Dose"              # role: category
const REACTION = "Reaction Time (ms)"     # role: value

# Data: replace this block with your own table, for example df = CSV.read("reaction.csv", DataFrame)
Random.seed!(42)
groups = ["Placebo", "50mg", "100mg", "200mg"]
group_means = [420.0, 390.0, 355.0, 345.0]
group_sds = [55.0, 48.0, 42.0, 50.0]
group_sizes = [90, 90, 90, 90]
category = String[]
value = Float64[]
for (g, mu, sigma, n) in zip(groups, group_means, group_sds, group_sizes)
    append!(category, fill(g, n))
    append!(value, mu .+ sigma .* randn(n))
end
df = DataFrame(DOSE => category, REACTION => value)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DOSE, REACTION])
levels = unique(rows[!, DOSE])
group_index = [findfirst(==(c), levels) for c in rows[!, DOSE]]
colors = IMPRINT_PALETTE[mod1.(group_index, length(IMPRINT_PALETTE))]
box_colors = IMPRINT_PALETTE[mod1.(eachindex(levels), length(IMPRINT_PALETTE))]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "cat-box-strip · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DOSE,
    ylabel             = REACTION,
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
    xticks             = (1:length(levels), levels),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

boxplot!(
    ax, group_index, rows[!, REACTION];
    color = [RGBAf(c.r, c.g, c.b, 0.35) for c in colors],
    strokecolor = box_colors,
    strokewidth = 1.5,
    mediancolor = INK,
    whiskercolor = INK,
    medianlinewidth = 3,
    whiskerlinewidth = 1.5,
    width = 0.55,
    show_outliers = false,
    whiskerwidth = 0.4,
    gap = 0.0,
)

jitter = (rand(length(group_index)) .- 0.5) .* 0.28
scatter!(
    ax, group_index .+ jitter, rows[!, REACTION];
    color = colors,
    markersize = 9,
    strokewidth = 0,
    alpha = 0.45,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
