# anyplot.ai
# lift-curve: Model Lift Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (Imprint palette)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const Y_TRUE  = "Fraud (0/1)"   # role: y_true
const Y_SCORE = "Model score"   # role: y_score

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
# Fraud detection: a small fraction of transactions are fraudulent, and a
# model score concentrates most fraud cases near the top of the ranking.
Random.seed!(42)
n_transactions = 5000
is_fraud = rand(n_transactions) .< 0.08
model_score = ifelse.(is_fraud, randn(n_transactions) .+ 2.8, randn(n_transactions))
df = DataFrame(Y_TRUE => Int.(is_fraud), Y_SCORE => model_score)

# Plot: reads only df and the constants above
ranking = sortperm(df[!, Y_SCORE]; rev = true)
sorted_fraud = df[!, Y_TRUE][ranking]
n = length(sorted_fraud)
population_pct = (1:n) ./ n .* 100
baseline_rate = sum(sorted_fraud) / n
lift = cumsum(sorted_fraud) ./ (1:n) ./ baseline_rate

decile_idx = round.(Int, (0.1:0.1:1.0) .* n)
decile_pct = population_pct[decile_idx]
decile_lift = lift[decile_idx]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "lift-curve · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Population Targeted (%)",
    ylabel             = "Cumulative Lift (× random selection)",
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
    xticks             = 0:10:100,
    yticks             = 0:2:ceil(Int, maximum(lift)),
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    limits             = (0, maximum(population_pct), 0, maximum(lift) * 1.08),
)

band!(ax, population_pct, fill(1.0, n), lift; color = (IMPRINT_PALETTE[1], 0.18))
reference_line = hlines!(ax, [1.0]; color = INK_SOFT, linestyle = :dash, linewidth = 2)
model_line = lines!(ax, population_pct, lift; color = IMPRINT_PALETTE[1], linewidth = 3)
scatter!(ax, decile_pct, decile_lift; color = IMPRINT_PALETTE[1], markersize = 16, strokewidth = 1.5, strokecolor = PAGE_BG)

axislegend(
    ax,
    [model_line, reference_line],
    ["Fraud model", "Random selection (no lift)"];
    position = :rt,
    labelcolor = INK,
    backgroundcolor = PAGE_BG,
    framevisible = false,
)

# Callout on the first decile marker, placed in the open area right of the curve
callout_x = decile_pct[1] + 12
callout_y = decile_lift[1] + 0.15 * maximum(lift)
arrows2d!(
    ax, [callout_x - 0.5], [callout_y], [decile_pct[1] - callout_x + 1.8], [decile_lift[1] - callout_y];
    color = INK_SOFT, shaftwidth = 2, tipwidth = 12, tiplength = 12,
)
text!(
    ax, callout_x, callout_y;
    text = "Top 10% → $(round(decile_lift[1], digits = 1))x lift",
    color = INK,
    fontsize = 22,
    font = :bold,
    align = (:left, :center),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
