# anyplot.ai
# histogram-returns-distribution: Returns Distribution Histogram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using DataFrames
using Dates
using Colors
using Random
using Statistics
using Printf

# --- Theme tokens -------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # warning — tail events beyond 2 std dev
const ANYPLOT_NEUTRAL = INK             # reference line — fitted normal curve

# Columns: set these to your table's column names
const DATE = "Date"            # role: date
const RETURNS = "Return (%)"   # role: returns

# Data: replace this block with your own table, for example df = CSV.read("returns.csv", DataFrame)
# One trading year of daily ETF returns (%). A minority of days carry a larger
# negative shock, producing the fat left tail and mild negative skew typical
# of real equity return series.
Random.seed!(42)
n_days = 252
base_returns = 1.1 .* randn(n_days) .+ 0.05
is_shock_day = rand(n_days) .< 0.07
crash_shocks = -abs.(2.6 .* randn(n_days))
daily_returns = ifelse.(is_shock_day, base_returns .+ crash_shocks, base_returns)
trading_days = filter(d -> dayofweek(d) <= 5, Date(2025, 1, 1):Day(1):Date(2025, 12, 31))
df = DataFrame(DATE => trading_days[1:n_days], RETURNS => daily_returns)

# Plot: reads only df and the constants above
returns =collect(skipmissing(df[!, RETURNS]))
n_obs = length(returns)
mean_return = mean(returns)
std_return = std(returns)
z_scores = (returns .- mean_return) ./ std_return
skewness = mean(z_scores .^ 3)
excess_kurtosis = mean(z_scores .^ 4) - 3

# --- Histogram binning (manual, so tail bins can be recolored) ------------
n_bins = 22
lo, hi = minimum(returns), maximum(returns)
edges = range(lo, hi; length = n_bins + 1)
bin_width = step(edges)
counts = zeros(Int, n_bins)
for r in returns
    idx = clamp(Int(floor((r - lo) / bin_width)) + 1, 1, n_bins)
    counts[idx] += 1
end
bin_centers = [edges[i] + bin_width / 2 for i in 1:n_bins]
densities = counts ./ (n_obs * bin_width)  # density normalization

tail_threshold = 2 * std_return
is_tail_bin = [abs(c - mean_return) > tail_threshold for c in bin_centers]

# Normal distribution fitted to the sample, for comparison
normal_xs = range(lo, hi; length = 200)
normal_pdf(x) = exp(-0.5 * ((x - mean_return) / std_return)^2) / (std_return * sqrt(2π))
normal_ys = normal_pdf.(normal_xs)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "histogram-returns-distribution · julia · makie · anyplot.ai",
    titlesize          = 25,
    titlecolor         = INK,
    xlabel             = RETURNS,
    ylabel             = "Density",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

barplot!(
    ax, bin_centers[.!is_tail_bin], densities[.!is_tail_bin];
    color = IMPRINT_PALETTE[1], width = bin_width, gap = 0.0,
    label = "Daily returns (|z| ≤ 2σ)",
)
barplot!(
    ax, bin_centers[is_tail_bin], densities[is_tail_bin];
    color = ANYPLOT_AMBER, width = bin_width, gap = 0.0,
    label = "Tail events (|z| > 2σ)",
)
lines!(
    ax, normal_xs, normal_ys;
    color = ANYPLOT_NEUTRAL, linewidth = 3, linestyle = :dash, label = "Normal fit",
)

# Legend built declaratively from the axis's own labeled plot objects, rather
# than hand-assembled proxy elements — Makie collects the legend entries for us.
Legend(
    fig[1, 2], ax;
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 12,
    backgroundcolor = PAGE_BG,
)

stats_text = @sprintf(
    "Mean: %.2f%%\nStd Dev: %.2f%%\nSkewness: %.2f\nExcess Kurtosis: %.2f",
    mean_return, std_return, skewness, excess_kurtosis,
)
poly!(
    ax, Rect2f(0.02, 0.84, 0.17, 0.13);
    color = (ELEVATED_BG, 0.92), strokecolor = INK_SOFT, strokewidth = 1,
    space = :relative,
)
text!(
    ax, 0.03, 0.955;
    text = stats_text, space = :relative, align = (:left, :top),
    color = INK, fontsize = 16, font = :bold,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
