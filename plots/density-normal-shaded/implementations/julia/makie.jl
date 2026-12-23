# anyplot.ai
# density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: the curve takes position 1; the tails take blue (cold) and red (warm), a semantic reassignment
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const COLD = IMPRINT_PALETTE[3]
const WARM = IMPRINT_PALETTE[5]

# Constants
const Z_CRIT = 1.96   # two-sided 5 % cut-off in standard deviations
const SD_SPAN = 4     # the axis spans this many standard deviations each side of the mean

# Standard normal CDF through the Abramowitz-Stegun 7.1.26 erf approximation (error below 1.5e-7)
function normal_cdf(z)
    t = 1 / (1 + 0.3275911 * abs(z) / sqrt(2))
    poly = t * (0.254829592 + t * (-0.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429))))
    erf_abs = 1 - poly * exp(-z^2 / 2)
    return z >= 0 ? (1 + erf_abs) / 2 : (1 - erf_abs) / 2
end

# Trapezoid integral of y over x
trapz(x, y) = sum((x[2:end] .- x[1:(end - 1)]) .* (y[2:end] .+ y[1:(end - 1)]) ./ 2)

# Linear interpolation of y at x0 on sorted x
function interp_at(x, y, x0)
    i = clamp(searchsortedlast(x, x0), 1, length(x) - 1)
    return y[i] + (y[i + 1] - y[i]) * (x0 - x[i]) / (x[i + 1] - x[i])
end

# Columns: set these to your table's column names
const SST = "August mean sea surface temperature (°C)"  # role: x
const DENSITY = "Probability density (per °C)"          # role: density

# Data: replace this block with your own table, for example df = CSV.read("sst_density.csv", DataFrame)
mean_sst = 18.6   # climatological August mean at an offshore mooring
sd_sst = 0.9      # year-to-year standard deviation
grid = range(mean_sst - SD_SPAN * sd_sst, mean_sst + SD_SPAN * sd_sst; length = 401)
temps = sort(vcat(collect(grid), mean_sst - Z_CRIT * sd_sst, mean_sst + Z_CRIT * sd_sst))
df = DataFrame(
    SST => temps,
    DENSITY => exp.(-((temps .- mean_sst) ./ sd_sst) .^ 2 ./ 2) ./ (sd_sst * sqrt(2π)),
)

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [SST, DENSITY]), SST)
x = Float64.(rows[!, SST])
d = Float64.(rows[!, DENSITY])
area = trapz(x, d)
mu = trapz(x, x .* d) / area
sigma = sqrt(trapz(x, (x .- mu) .^ 2 .* d) / area)
lo = mu - Z_CRIT * sigma
hi = mu + Z_CRIT * sigma
peak = maximum(d)
p_tail = normal_cdf(-Z_CRIT)

title = "Unusual August Sea Temperatures · density-normal-shaded · julia · makie · anyplot.ai"
title_size = round(Int, 20 * min(1.0, 67 / length(title)))

# Ticks: every standard deviation step, with the cut-offs replacing the steps next to them
steps = filter(k -> all(abs(k - z) > 0.5 for z in (-Z_CRIT, Z_CRIT)), -SD_SPAN:SD_SPAN)
tick_z = sort(vcat(Float64.(steps), -Z_CRIT, Z_CRIT))
sigma_label(z) = z == 0 ? "μ" : (z > 0 ? "+" : "−") * (isinteger(z) ? @sprintf("%d", abs(z)) : @sprintf("%.2f", abs(z))) * "σ"
temp_label(z) = isinteger(z) ? @sprintf("%.1f", mu + z * sigma) : @sprintf("%.2f", mu + z * sigma)
tick_labels = [temp_label(z) * "\n" * sigma_label(z) for z in tick_z]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = title_size,
    titlecolor = INK,
    subtitle = @sprintf("Shaded: Augusts beyond ±%.2fσ of the mean · both tails together P = %.3f", Z_CRIT, 2 * p_tail),
    subtitlesize = 15,
    subtitlecolor = INK_SOFT,
    xlabel = SST,
    ylabel = DENSITY,
    xlabelsize = 16,
    ylabelsize = 16,
    xticklabelsize = 13,
    yticklabelsize = 13,
    xticks = (mu .+ tick_z .* sigma, tick_labels),
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    topspinevisible = false,
    rightspinevisible = false,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    backgroundcolor = PAGE_BG,
)

# Each tail filled on its own from the curve down to zero, starting exactly at its cut-off
left = x .< lo
right = x .> hi
fill_alpha = THEME == "light" ? 0.55 : 0.75
band!(ax, vcat(x[left], lo), 0, vcat(d[left], interp_at(x, d, lo)); color = (COLD, fill_alpha))
band!(ax, vcat(hi, x[right]), 0, vcat(interp_at(x, d, hi), d[right]); color = (WARM, fill_alpha))
for (cut, col) in ((lo, COLD), (hi, WARM))
    lines!(ax, [cut, cut], [0, interp_at(x, d, cut)]; color = col, linewidth = 2.5)
end

curve = sort(df, SST)
lines!(ax, coalesce.(curve[!, SST], NaN), coalesce.(curve[!, DENSITY], NaN); color = IMPRINT_PALETTE[1], linewidth = 4)

# Probability labels beside each tail
label_z = (Z_CRIT + SD_SPAN) / 2
text!(ax, mu - label_z * sigma, peak * 0.2;
    text = @sprintf("Unusually cold\nP(below %.2f °C) = %.3f\nthis tail alone", lo, p_tail),
    align = (:center, :bottom), color = INK, fontsize = 17, font = :bold, justification = :center)
text!(ax, mu + label_z * sigma, peak * 0.2;
    text = @sprintf("Unusually warm\nP(above %.2f °C) = %.3f\nthis tail alone", hi, p_tail),
    align = (:center, :bottom), color = INK, fontsize = 17, font = :bold, justification = :center)
text!(ax, mu, peak * 0.4;
    text = @sprintf("%.3f within ±%.2fσ", 1 - 2 * p_tail, Z_CRIT),
    align = (:center, :center), color = INK_SOFT, fontsize = 15, justification = :center)

xlims!(ax, minimum(x), maximum(x))
ylims!(ax, 0, peak * 1.08)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
