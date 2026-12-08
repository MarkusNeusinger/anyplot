# anyplot.ai
# line-loss-training: Training Loss Curve
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # warning / caution — early-stopping marker

# Columns: set these to your table's column names
const EPOCH      = "Epoch"            # role: epoch
const TRAIN_LOSS = "Training loss"    # role: train_loss
const VAL_LOSS   = "Validation loss"  # role: val_loss

# Data: replace this block with your own table, for example df = CSV.read("history.csv", DataFrame)
Random.seed!(42)  # reproducible synthetic training history
epochs = collect(1:80)
n = length(epochs)
train_base = 2.0 .* exp.(-0.065 .* epochs) .+ 0.03
train_loss = clamp.(train_base .* (1 .+ 0.04 .* randn(n)), 0.02, Inf)
overfit_start = 45
val_loss = [
    clamp(
        2.2 * exp(-0.058 * e) + 0.16 + (e > overfit_start ? 0.0035 * (e - overfit_start)^1.3 : 0.0) + 0.035 * randn(),
        0.05, Inf,
    ) for e in epochs
]
df = DataFrame(EPOCH => epochs, TRAIN_LOSS => train_loss, VAL_LOSS => val_loss)

# Plot: reads only df and the constants above
val_curve = coalesce.(df[!, VAL_LOSS], NaN)
best_idx = argmin(replace(val_curve, NaN => Inf))
best_epoch = df[best_idx, EPOCH]
best_val_loss = val_curve[best_idx]

loss_values = filter(isfinite, vcat(val_curve, coalesce.(df[!, TRAIN_LOSS], NaN)))
loss_lo, loss_hi = extrema(loss_values)
round_ticks = [round(m * 10.0^k; sigdigits = 3) for k in -6:6 for m in (1, 2, 5)]
loss_ticks = filter(t -> loss_lo * 0.9 <= t <= loss_hi * 1.1, round_ticks)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-loss-training · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = EPOCH,
    ylabel             = "Cross-Entropy Loss (log scale)",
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
    yscale             = log10,
    yticks             = (loss_ticks, string.(loss_ticks)),
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

vlines!(ax, [best_epoch]; color = ANYPLOT_AMBER, linewidth = 1.5, linestyle = :dash)

lines!(ax, df[!, EPOCH], coalesce.(df[!, TRAIN_LOSS], NaN); color = IMPRINT_PALETTE[1], linewidth = 3.0, label = TRAIN_LOSS)
lines!(ax, df[!, EPOCH], val_curve; color = IMPRINT_PALETTE[2], linewidth = 3.0, label = VAL_LOSS)

scatter!(ax, [best_epoch], [best_val_loss];
    color = ANYPLOT_AMBER, markersize = 18, strokewidth = 1.5, strokecolor = PAGE_BG,
    label = "Early-stopping epoch")

text!(ax, best_epoch + 3, best_val_loss * 1.9;
    text     = "Best val loss @ epoch $(best_epoch)",
    color    = INK_SOFT,
    fontsize = 13,
    align    = (:left, :baseline),
)

axislegend(ax;
    position      = :rt,
    labelcolor    = INK_SOFT,
    framevisible  = false,
    backgroundcolor = PAGE_BG,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
