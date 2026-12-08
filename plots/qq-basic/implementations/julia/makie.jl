# anyplot.ai
# qq-basic: Basic Q-Q Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 84/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Standard normal quantile (inverse CDF), Acklam's rational approximation --
function norm_quantile(p)
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
        1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
        6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
        -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
        3.754408661907416e+00)
    p_low = 0.02425
    p_high = 1 - p_low
    if p < p_low
        q = sqrt(-2 * log(p))
        return (((((c[1] * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) * q + c[6]) /
               ((((d[1] * q + d[2]) * q + d[3]) * q + d[4]) * q + 1)
    elseif p <= p_high
        q = p - 0.5
        r = q * q
        return (((((a[1] * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * r + a[6]) * q /
               (((((b[1] * r + b[2]) * r + b[3]) * r + b[4]) * r + b[5]) * r + 1)
    else
        q = sqrt(-2 * log(1 - p))
        return -(((((c[1] * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) * q + c[6]) /
               ((((d[1] * q + d[2]) * q + d[3]) * q + d[4]) * q + 1)
    end
end

# Columns: set these to your table's column names
const SAMPLE = "Reaction time (ms)"  # role: sample

# Data: replace this block with your own table, for example df = CSV.read("sample.csv", DataFrame)
# Reaction times (ms) from a simple cognitive task. Response-time data is
# classically right-skewed, giving the Q-Q plot a clear upward curve away
# from the reference line at the high end — a textbook normality check.
Random.seed!(42)
z = randn(180)
df = DataFrame(SAMPLE => 320.0 .+ 70.0 .* z .+ 18.0 .* z .^ 2)

# Plot: reads only df and the constants above
sample_q = sort(collect(skipmissing(df[!, SAMPLE])))
plot_pos = ((1:length(sample_q)) .- 0.5) ./ length(sample_q)
theoretical_q = mean(sample_q) .+ std(sample_q) .* norm_quantile.(plot_pos)
lo = min(minimum(theoretical_q), minimum(sample_q))
hi = max(maximum(theoretical_q), maximum(sample_q))
title_str = "qq-basic · julia · makie · anyplot.ai"

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = 24,
    titlecolor        = INK,
    xlabel            = "Theoretical Quantiles (ms)",
    ylabel            = "Sample Quantiles (ms)",
    xlabelsize        = 14,
    ylabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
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
    xminorgridvisible = false,
    yminorgridvisible = false,
)

lines!(ax, [lo, hi], [lo, hi]; color = INK_SOFT, linewidth = 2.0, linestyle = :dash)
scatter!(ax, theoretical_q, sample_q;
    color = (IMPRINT_PALETTE[1], 0.8), markersize = 9, strokewidth = 1.0, strokecolor = PAGE_BG)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
