# anyplot.ai
# bar-error: Bar Chart with Error Bars
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
BRAND    = colorant"#009E73"  # Imprint palette position 1 — ALWAYS first series

# Columns: set these to your table's column names
const CATALYST = "Catalyst"            # role: category
const YIELD    = "Reaction Yield (%)"  # role: value
const ERROR    = "Deviation from catalyst mean (pts)"  # role: error

# Data: 30 simulated runs per catalyst. Yield is bounded by a 100% ceiling, so
# the upside spread compresses relative to the downside the closer the mean
# sits to it — modeled as an asymmetric half-normal mixture, giving genuinely
# asymmetric error bars derived from the runs themselves.
Random.seed!(42)
catalysts     = ["Pd/C", "Pt/C", "Ru/C", "Ni", "Cu", "Fe"]
true_mean     = [87.4, 82.1, 74.9, 71.6, 63.8, 54.2]
true_std_low  = [3.6, 5.2, 5.8, 6.3, 7.3, 8.4]   # downside spread
true_std_high = [2.1, 3.4, 4.2, 5.0, 6.2, 7.6]   # upside spread, ceiling-compressed
n_runs = 30

runs = [
    tm .+ ifelse.(rand(n_runs) .< 0.5, -tsl .* abs.(randn(n_runs)), tsh .* abs.(randn(n_runs)))
    for (tm, tsl, tsh) in zip(true_mean, true_std_low, true_std_high)
]
df = DataFrame(
    CATALYST => repeat(catalysts; inner = n_runs),
    YIELD => vcat(runs...),
    ERROR => vcat([r .- mean(r) for r in runs]...),
)

# Plot: reads only df and the constants above
cats = unique(df[!, CATALYST])
x = 1:length(cats)
run_vals = [collect(skipmissing(df[df[!, CATALYST] .== c, YIELD])) for c in cats]
dev_vals = [collect(skipmissing(df[df[!, CATALYST] .== c, ERROR])) for c in cats]
mean_yield = mean.(run_vals)
lower_err  = -quantile.(dev_vals, 0.16)
upper_err  = quantile.(dev_vals, 0.84)
best = argmax(mean_yield)
runner_up = partialsortperm(mean_yield, min(2, length(cats)), rev = true)
n_per = round(Int, nrow(df) / length(cats))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "bar-error · julia · makie · anyplot.ai",
    titlesize         = 32,
    titlecolor        = INK,
    subtitle          = "Bars: mean · whiskers: 16th–84th percentile · dots: individual runs (n = $(n_per) per catalyst)",
    subtitlesize      = 20,
    subtitlecolor     = INK_SOFT,
    xlabel            = CATALYST,
    ylabel            = YIELD,
    xlabelsize        = 21,
    ylabelsize        = 21,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 17,
    yticklabelsize    = 17,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    xticks            = (x, cats),
    yticks            = 0:20:100,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

barplot!(ax, x, mean_yield;
    color       = BRAND,
    strokecolor = PAGE_BG,
    strokewidth = 1.5,
    width       = 0.6,
)

# Jittered individual runs behind the summary; stronger alpha on the dark page
dot_alpha = THEME == "light" ? 0.30 : 0.42
row_x = [findfirst(==(c), cats) for c in df[!, CATALYST]]
jitter_x = row_x .+ (rand(nrow(df)) .- 0.5) .* 0.32
scatter!(ax, jitter_x, coalesce.(df[!, YIELD], NaN);
    color       = (INK, dot_alpha),
    markersize  = 6,
    strokewidth = 0,
)

errorbars!(ax, x, mean_yield, lower_err, upper_err;
    color        = INK,
    linewidth    = 2.5,
    whiskerwidth = 20,
)

# Curly bracket spanning the top two caps, labelled with the yield gap
gap = round(mean_yield[best] - mean_yield[runner_up]; digits = 1)
bracket!(ax,
    x[best], maximum(run_vals[best]) + 2,
    x[runner_up], maximum(run_vals[runner_up]) + 2;
    text        = "+$(gap) pts vs runner-up",
    style       = :curly,
    orientation = :up,
    offset      = 6,
    width       = 20,
    rotation    = 0,
    align       = (:center, :bottom),
    color       = INK_SOFT,
    textcolor   = INK,
    fontsize    = 17,
    linewidth   = 1.5,
)

ylims!(ax, 0, maximum(skipmissing(df[!, YIELD])) * 1.2)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
