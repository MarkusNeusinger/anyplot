# anyplot.ai
# learning-curve-basic: Model Learning Curve
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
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
const TRAIN_SIZE = "Training Set Size"      # role: train_sizes
const FOLD = "Fold"                         # role: fold
const TRAIN_SCORE = "Training score"        # role: train_scores
const VALIDATION_SCORE = "Validation score" # role: validation_scores

# Data: replace this block with your own table, for example df = CSV.read("learning_curve.csv", DataFrame)
# Digit classifier learning curve: one row per training size and cross-validation
# fold. Training accuracy starts near-perfect and eases down as the model sees
# more examples; validation accuracy starts low and climbs toward it.
Random.seed!(42)
n_folds = 8
train_sizes = [80, 160, 240, 360, 480, 640, 800, 1000, 1250, 1500]
train_mean_target = 0.995 .- 0.055 .* (1 .- exp.(-train_sizes ./ 900))
val_mean_target = 0.965 .- 0.28 .* exp.(-train_sizes ./ 500)
train_std_target = 0.05 .* exp.(-train_sizes ./ 500) .+ 0.004
val_std_target = 0.09 .* exp.(-train_sizes ./ 600) .+ 0.008

train_scores = Float64[]
validation_scores = Float64[]
for j in eachindex(train_sizes)
    append!(train_scores, clamp.(train_mean_target[j] .+ train_std_target[j] .* randn(n_folds), 0.0, 1.0))
    append!(validation_scores, clamp.(val_mean_target[j] .+ val_std_target[j] .* randn(n_folds), 0.0, 1.0))
end
df = DataFrame(
    TRAIN_SIZE => repeat(train_sizes; inner = n_folds),
    FOLD => repeat(1:n_folds, length(train_sizes)),
    TRAIN_SCORE => train_scores,
    VALIDATION_SCORE => validation_scores,
)

# Plot: reads only df and the constants above
curves = combine(
    groupby(df, TRAIN_SIZE; sort = true),
    TRAIN_SCORE => (v -> mean(skipmissing(v))) => "train_mean",
    TRAIN_SCORE => (v -> std(skipmissing(v))) => "train_std",
    VALIDATION_SCORE => (v -> mean(skipmissing(v))) => "val_mean",
    VALIDATION_SCORE => (v -> std(skipmissing(v))) => "val_std",
)
sizes = curves[!, TRAIN_SIZE]
train_mean, train_std = Float64.(coalesce.(curves.train_mean, NaN)), Float64.(coalesce.(curves.train_std, 0.0))
val_mean, val_std = Float64.(coalesce.(curves.val_mean, NaN)), Float64.(coalesce.(curves.val_std, 0.0))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "learning-curve-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TRAIN_SIZE,
    ylabel             = "Accuracy",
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
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    topspinevisible    = false,
    rightspinevisible  = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible       = false,
    yminorgridvisible  = false,
)

train_color = IMPRINT_PALETTE[1]
val_color = IMPRINT_PALETTE[2]

band!(ax, sizes, train_mean .- train_std, train_mean .+ train_std; color = (train_color, 0.18))
band!(ax, sizes, val_mean .- val_std, val_mean .+ val_std; color = (val_color, 0.18))

lines!(ax, sizes, train_mean; color = train_color, linewidth = 3, label = TRAIN_SCORE)
scatter!(ax, sizes, train_mean; color = train_color, markersize = 13, strokewidth = 1.5, strokecolor = PAGE_BG)

lines!(ax, sizes, val_mean; color = val_color, linewidth = 3, label = VALIDATION_SCORE)
scatter!(ax, sizes, val_mean; color = val_color, markersize = 13, strokewidth = 1.5, strokecolor = PAGE_BG)

lo = min(minimum(val_mean .- val_std), minimum(train_mean .- train_std))
hi = max(maximum(val_mean .+ val_std), maximum(train_mean .+ train_std))
pad = (hi - lo) * 0.05
ylims!(ax, lo - pad, hi + pad)

axislegend(ax; position = :rb, labelcolor = INK_SOFT, framevisible = false, labelsize = 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
