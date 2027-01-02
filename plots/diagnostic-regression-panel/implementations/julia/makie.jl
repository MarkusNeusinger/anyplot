# anyplot.ai
# diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using LinearAlgebra

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: position 1 for the data points, position 4 for the smoother,
# position 5 (matte red) flags the influential points
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const AMBER = colorant"#DDCC77"  # semantic anchor: Cook's distance warning contours

# Constants
# Standard normal quantile (inverse CDF), Acklam's rational approximation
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

# LOWESS: a tricube-weighted straight line through the nearest `span` share of the points
function lowess_smooth(x, y, x_eval, span)
    k = clamp(ceil(Int, span * length(x)), 3, length(x))
    y_smooth = similar(x_eval)
    for i in eachindex(x_eval)
        dist = abs.(x .- x_eval[i])
        reach = max(partialsort(dist, k), 1e-12)
        w = [d < reach ? (1 - (d / reach)^3)^3 : 0.0 for d in dist]
        X = hcat(ones(length(x)), x .- x_eval[i])
        sw = sqrt.(w)
        beta = (X .* sw) \ (y .* sw)
        y_smooth[i] = beta[1]
    end
    return y_smooth
end

# Columns: set these to your table's column names
const FITTED = "Fitted Values (% relief)"          # role: fitted
const RESIDUALS = "Residuals (% relief)"            # role: residuals
const STD_RESIDUALS = "Standardized Residuals"      # role: std_residuals
const LEVERAGE = "Leverage"                         # role: leverage
const COOKS_D = "Cook's distance"                   # role: cooks_d

# Data: replace this block with your own table, for example df = CSV.read("model_diagnostics.csv", DataFrame)
# A dose-response regression with mild non-linearity, heteroscedastic noise and a couple
# of injected influential observations, fitted by ordinary least squares.
Random.seed!(42)
n = 90
dose_mg = rand(n) .* 90.0 .+ 5.0                 # drug dose administered, 5-95 mg
dose_mg[1] = 150.0                               # extrapolated high-dose (high-leverage) point
dose_mg[2] = 92.0

mu = 14.0 .+ 0.85 .* dose_mg .- 0.0035 .* dose_mg .^ 2  # true response plateaus at high dose
noise_scale = 0.9 .+ 0.045 .* dose_mg             # variance grows with dose (heteroscedastic)
response_pct = mu .+ noise_scale .* randn(n)      # percent symptom relief
response_pct[1] += 10.0                           # push the high-leverage point off-trend
response_pct[3] -= 8.5                            # a second, non-leverage but large residual

design = hcat(ones(n), dose_mg)                   # response_pct ~ 1 + dose_mg
n_params = size(design, 2)
fit_values = design * (design \ response_pct)
resid_raw = response_pct .- fit_values
hat_values = diag(design * inv(design' * design) * design')
sigma_hat = sqrt(sum(resid_raw .^ 2) / (n - n_params))
resid_std = resid_raw ./ (sigma_hat .* sqrt.(1 .- hat_values))
df = DataFrame(
    FITTED => fit_values,
    RESIDUALS => resid_raw,
    STD_RESIDUALS => resid_std,
    LEVERAGE => hat_values,
    COOKS_D => (resid_std .^ 2 .* hat_values) ./ (n_params .* (1 .- hat_values)),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [FITTED, RESIDUALS, STD_RESIDUALS, LEVERAGE, COOKS_D])
fitted = rows[!, FITTED]
residuals = rows[!, RESIDUALS]
std_residuals = rows[!, STD_RESIDUALS]
leverage = rows[!, LEVERAGE]
cooks_d = rows[!, COOKS_D]

n_obs = length(fitted)
p = max(1, round(Int, sum(leverage)))                   # the hat matrix trace equals the parameter count
sqrt_abs_std_resid = sqrt.(abs.(std_residuals))

ord = sortperm(std_residuals)
sorted_std_resid = std_residuals[ord]
ranks = invperm(ord)
plot_pos = ((1:n_obs) .- 0.5) ./ n_obs
theoretical_q = norm_quantile.(plot_pos)

top_idx = sortperm(cooks_d, rev = true)[1:3]      # 3 most influential observations

fitted_eval = collect(range(minimum(fitted), maximum(fitted), length = 120))
resid_smooth = lowess_smooth(fitted, residuals, fitted_eval, 2 / 3)
scale_smooth = lowess_smooth(fitted, sqrt_abs_std_resid, fitted_eval, 2 / 3)

title_str = "diagnostic-regression-panel · julia · makie · anyplot.ai"

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

Label(fig[1, 1:2], title_str; fontsize = 18, color = INK, font = :bold, padding = (0, 0, 6, 0))

# Chrome shared by the four panels
axis_style = (
    titlesize         = 15,
    titlecolor        = INK,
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
    xticksize         = 0,
    yticksize         = 0,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
)
point_color = (IMPRINT_PALETTE[1], 0.75)

# Panel 1: Residuals vs Fitted
ax1 = Axis(fig[2, 1]; axis_style..., title = "Residuals vs Fitted", xlabel = FITTED, ylabel = RESIDUALS)
hlines!(ax1, [0.0]; color = INK_SOFT, linewidth = 1.2, linestyle = :dash)
scatter!(ax1, fitted, residuals;
    color = point_color, markersize = 13, strokewidth = 0.8, strokecolor = PAGE_BG)
lines!(ax1, fitted_eval, resid_smooth; color = IMPRINT_PALETTE[4], linewidth = 2.8)
scatter!(ax1, fitted[top_idx], residuals[top_idx];
    color = :transparent, markersize = 17, strokewidth = 1.6, strokecolor = IMPRINT_PALETTE[5])
for i in top_idx
    text!(ax1, fitted[i], residuals[i]; text = string(i), fontsize = 14, color = INK,
        align = (:left, :center), offset = (14, 0))
end

# Panel 2: Normal Q-Q
ax2 = Axis(fig[2, 2]; axis_style..., title = "Normal Q-Q", xlabel = "Theoretical Quantiles", ylabel = STD_RESIDUALS)
qq_pad = 0.05 * (maximum(theoretical_q) - minimum(theoretical_q))
qq_lo = minimum(theoretical_q) - qq_pad
qq_hi = maximum(theoretical_q) + qq_pad
lines!(ax2, [qq_lo, qq_hi], [qq_lo, qq_hi]; color = INK_SOFT, linewidth = 1.2, linestyle = :dash)
scatter!(ax2, theoretical_q, sorted_std_resid;
    color = point_color, markersize = 13, strokewidth = 0.8, strokecolor = PAGE_BG)
scatter!(ax2, theoretical_q[ranks[top_idx]], std_residuals[top_idx];
    color = :transparent, markersize = 17, strokewidth = 1.6, strokecolor = IMPRINT_PALETTE[5])
for i in top_idx
    text!(ax2, theoretical_q[ranks[i]], std_residuals[i]; text = string(i), fontsize = 14,
        color = INK, align = (:left, :center), offset = (14, 0))
end
xlims!(ax2, qq_lo, qq_hi)

# Panel 3: Scale-Location
ax3 = Axis(fig[3, 1]; axis_style..., title = "Scale-Location", xlabel = FITTED, ylabel = "√|$(STD_RESIDUALS)|")
scatter!(ax3, fitted, sqrt_abs_std_resid;
    color = point_color, markersize = 13, strokewidth = 0.8, strokecolor = PAGE_BG)
lines!(ax3, fitted_eval, scale_smooth; color = IMPRINT_PALETTE[4], linewidth = 2.8)
scatter!(ax3, fitted[top_idx], sqrt_abs_std_resid[top_idx];
    color = :transparent, markersize = 17, strokewidth = 1.6, strokecolor = IMPRINT_PALETTE[5])
for i in top_idx
    text!(ax3, fitted[i], sqrt_abs_std_resid[i]; text = string(i), fontsize = 14,
        color = INK, align = (:left, :center), offset = (14, 0))
end

# Panel 4: Residuals vs Leverage, with Cook's distance contours
ax4 = Axis(fig[3, 2]; axis_style..., title = "Residuals vs Leverage", xlabel = LEVERAGE, ylabel = STD_RESIDUALS)
lev_max = min(maximum(leverage) * 1.15, 1.0)     # leverage never exceeds 1
resid_max = maximum(abs.(std_residuals)) * 1.35
h_grid = range(lev_max * 0.015, lev_max, length = 200)
hlines!(ax4, [0.0]; color = INK_SOFT, linewidth = 1.0, linestyle = :dash)
for cooks_level in (0.5, 1.0)
    r_curve = sqrt.(cooks_level .* p .* (1 .- h_grid) ./ h_grid)
    lines!(ax4, h_grid, r_curve; color = AMBER, linewidth = 3.0, linestyle = :dot)
    lines!(ax4, h_grid, -r_curve; color = AMBER, linewidth = 3.0, linestyle = :dot)
    # label sits below the curve's right end, in ink color for contrast on both pages
    text!(ax4, h_grid[end], r_curve[end]; text = "D=$(cooks_level)", fontsize = 12,
        color = INK, align = (:right, :top), offset = (-4, -6))
end
scatter!(ax4, leverage, std_residuals;
    color = point_color, markersize = 13, strokewidth = 0.8, strokecolor = PAGE_BG)
scatter!(ax4, leverage[top_idx], std_residuals[top_idx];
    color = :transparent, markersize = 17, strokewidth = 1.6, strokecolor = IMPRINT_PALETTE[5])
for i in top_idx
    text!(ax4, leverage[i], std_residuals[i]; text = string(i), fontsize = 14,
        color = INK, align = (:left, :center), offset = (14, 0))
end
xlims!(ax4, 0.0, lev_max)
ylims!(ax4, -resid_max, resid_max)

# Key for the smoother, the flagged points and the Cook's distance contours
Legend(fig[4, 1:2],
    [LineElement(color = IMPRINT_PALETTE[4], linewidth = 2.8),
     MarkerElement(marker = :circle, color = :transparent, strokecolor = IMPRINT_PALETTE[5],
        strokewidth = 1.6, markersize = 17),
     LineElement(color = AMBER, linewidth = 3.0, linestyle = :dot)],
    ["LOWESS smoother", "Top 3 by Cook's distance", "Cook's distance contour (D = 0.5, 1.0)"];
    orientation = :horizontal, labelsize = 12, labelcolor = INK,
    framecolor = INK_SOFT, backgroundcolor = ELEVATED_BG, padding = (10, 10, 6, 6), tellheight = true)

rowgap!(fig.layout, 18)
colgap!(fig.layout, 18)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
