# anyplot.ai
# logistic-regression: Logistic Regression Curve Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using LinearAlgebra
using Random
using Statistics

# Theme tokens
THEME       = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const THRESHOLD_COLOR = colorant"#DDCC77"  # decision threshold: amber warning anchor

# Constants
const DECISION_THRESHOLD = 0.5  # default decision threshold of a binary classifier
# Semantic exception: outcome maps to health status (green = healthy, matte red = adverse)
const OUTCOME_LABEL = Dict(0.0 => "No diabetes", 1.0 => "Diabetes")
const OUTCOME_COLOR = Dict(0.0 => IMPRINT_PALETTE[1], 1.0 => IMPRINT_PALETTE[5])

# Columns: set these to your table's column names
const GLUCOSE = "Fasting Glucose (mg/dL)"     # role: x
const DIAGNOSIS = "Diabetes diagnosis (0/1)"  # role: y
const PROBABILITY = "Probability of Diabetes" # role: probability
const CI_LOWER = "95% CI lower"               # role: ci_lower
const CI_UPPER = "95% CI upper"               # role: ci_upper

# Data: replace this block with your own table, for example df = CSV.read("model.csv", DataFrame)
Random.seed!(42)
n = 220
glucose = clamp.(120.0 .+ 28.0 .* randn(n), 65.0, 210.0)
glucose_z = (glucose .- mean(glucose)) ./ std(glucose)
true_prob = 1.0 ./ (1.0 .+ exp.(-(-0.3 .+ 1.6 .* glucose_z)))
diagnosis = Float64.(rand(n) .< true_prob)

# Logistic fit by Newton-Raphson (IRLS), then the predicted probability and its 95% interval
design = hcat(ones(n), glucose_z)
beta = zeros(2)
weights = ones(n)
for _ in 1:25
    mu = 1.0 ./ (1.0 .+ exp.(-(design * beta)))
    global weights = max.(mu .* (1.0 .- mu), 1e-8)
    global beta = beta + (design' * (design .* weights)) \ (design' * (diagnosis .- mu))
end
covariance = inv(design' * (design .* weights))
eta = design * beta
se_eta = [sqrt(design[i, :]' * covariance * design[i, :]) for i in 1:n]
inv_logit(v) = 1.0 ./ (1.0 .+ exp.(-v))

df = DataFrame(
    GLUCOSE => glucose,
    DIAGNOSIS => diagnosis,
    PROBABILITY => inv_logit(eta),
    CI_LOWER => inv_logit(eta .- 1.96 .* se_eta),
    CI_UPPER => inv_logit(eta .+ 1.96 .* se_eta),
)

# Plot: reads only df and the constants above
points = dropmissing(df, [GLUCOSE, DIAGNOSIS])
curve = sort(dropmissing(df, [GLUCOSE, PROBABILITY, CI_LOWER, CI_UPPER]), GLUCOSE)
classes = sort(unique(points[!, DIAGNOSIS]))
y_jitter = points[!, DIAGNOSIS] .+ (rand(MersenneTwister(42), nrow(points)) .- 0.5) .* 0.08

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "logistic-regression · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = GLUCOSE,
    ylabel            = PROBABILITY,
    xlabelsize        = 16,
    ylabelsize        = 16,
    yticks            = 0:0.2:1,
    xlabelcolor      = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 13,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
)
ylims!(ax, -0.08, 1.08)

band!(ax, curve[!, GLUCOSE], curve[!, CI_LOWER], curve[!, CI_UPPER]; color = (INK, 0.15), label = "95% confidence band")
hlines!(ax, [DECISION_THRESHOLD]; color = THRESHOLD_COLOR, linewidth = 2.5, linestyle = :dash,
        label = "Decision threshold (p = $(DECISION_THRESHOLD))")
lines!(ax, curve[!, GLUCOSE], curve[!, PROBABILITY]; color = INK, linewidth = 3, label = "Fitted probability")
for (i, cls) in enumerate(classes)
    mask = points[!, DIAGNOSIS] .== cls
    scatter!(ax, points[mask, GLUCOSE], y_jitter[mask];
             color = get(OUTCOME_COLOR, cls, IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]),
             markersize = 11, alpha = 0.6, strokewidth = 0, label = get(OUTCOME_LABEL, cls, string(cls)))
end

axislegend(ax; position = :rb, backgroundcolor = ELEVATED_BG, framevisible = false, labelcolor = INK_SOFT, labelsize = 13)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
