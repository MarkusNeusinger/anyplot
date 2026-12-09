# anyplot.ai
# gain-curve: Cumulative Gains Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const BRAND = colorant"#009E73"  # Imprint palette position 1 — model curve

# Columns: set these to your table's column names
const Y_TRUE = "Actual default"           # role: y_true
const Y_SCORE = "Predicted risk score"    # role: y_score

# Data: credit scoring model for loan default detection; replace with your own
# table, for example df = CSV.read("scores.csv", DataFrame)
Random.seed!(42)
n_applicants = 5000
default_rate = 0.12
actual = rand(n_applicants) .< default_rate

# Risk score correlates with the true default label but is imperfect,
# mirroring a realistic model (AUC well above random, short of perfect).
latent = ifelse.(actual, randn(n_applicants) .+ 1.8, randn(n_applicants))
df = DataFrame(Y_TRUE => Int.(actual), Y_SCORE => 1 ./ (1 .+ exp.(-latent)))

# Plot: reads only df and the constants above
order = sortperm(df[!, Y_SCORE]; rev = true)
y_true_sorted = df[!, Y_TRUE][order]

total_positives = sum(y_true_sorted)
n_rows = nrow(df)
pct_population = vcat(0.0, (1:n_rows) ./ n_rows .* 100)
pct_captured = vcat(0.0, cumsum(y_true_sorted) ./ total_positives .* 100)

positive_rate_pct = total_positives / n_rows * 100
perfect_x = [0.0, positive_rate_pct, 100.0]
perfect_y = [0.0, 100.0, 100.0]

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "gain-curve · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = "Population Targeted (%)",
    ylabel = "Positives Captured (%)",
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
    limits = (0, 100, 0, 100),
    xticks = 0:10:100,
    yticks = 0:10:100,
)

lines!(ax, perfect_x, perfect_y;
    color = INK_MUTED, linewidth = 2, linestyle = :dot, label = "Perfect model")
lines!(ax, [0, 100], [0, 100];
    color = INK, linewidth = 2, linestyle = :dash, label = "Random targeting")
lines!(ax, pct_population, pct_captured;
    color = BRAND, linewidth = 3.5, label = "Model")

axislegend(ax;
    position = :rb,
    labelcolor = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT,
    framevisible = true,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
