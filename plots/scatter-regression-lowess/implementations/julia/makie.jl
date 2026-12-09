# anyplot.ai
# scatter-regression-lowess: Scatter Plot with LOWESS Regression
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const FRAC = 0.35  # LOWESS bandwidth: share of the points in each local fit

# Columns: set these to your table's column names
const LIGHT = "Light Intensity (μmol photons m⁻² s⁻¹)"   # role: x
const PHOTO = "Net Photosynthesis (μmol CO₂ m⁻² s⁻¹)"    # role: y

# Data: replace this block with your own table, for example df = CSV.read("photosynthesis.csv", DataFrame)
Random.seed!(42)
n = 200
light = sort(rand(n) .* 2000)
response = 13.5 .* (1 .- exp.(-light ./ 280)) .- 0.0016 .* light
df = DataFrame(LIGHT => light, PHOTO => response .+ randn(n) .* 0.9)

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [LIGHT, PHOTO]), LIGHT)
x = Float64.(rows[!, LIGHT])
y = Float64.(rows[!, PHOTO])
m = length(x)

# LOWESS: tricube-weighted local linear fit at each evaluation point. The pointwise
# 95% band uses the fit's own linear weights l_j (fit = sum l_j * y_j), so its
# variance is sigma^2 * sum(l_j^2) with sigma^2 from the residuals of the fit.
k = ceil(Int, FRAC * m)
eval_x = collect(range(minimum(x), maximum(x); length = 200))
fitted_y = similar(eval_x)
leverage = similar(eval_x)
for (i, x0) in enumerate(eval_x)
    dist = abs.(x .- x0)
    d_max = sort(dist)[k]
    w = ifelse.(dist .<= d_max, (1 .- clamp.(dist ./ d_max, 0, 1) .^ 3) .^ 3, 0.0)
    sw = sum(w)
    xbar = sum(w .* x) / sw
    sxx = sum(w .* (x .- xbar) .^ 2)
    lin = w ./ sw .+ w .* (x .- xbar) .* (x0 - xbar) ./ sxx
    fitted_y[i] = sum(lin .* y)
    leverage[i] = sum(lin .^ 2)
end

fit_at_x = [fitted_y[argmin(abs.(eval_x .- xi))] for xi in x]
sigma = sqrt(sum((y .- fit_at_x) .^ 2) / (m - 2))
band_half = 1.96 .* sigma .* sqrt.(leverage)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "scatter-regression-lowess · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = LIGHT,
    ylabel            = PHOTO,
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
)

scatter!(
    ax, x, y;
    color = (IMPRINT_PALETTE[1], 0.7), markersize = 10,
    strokecolor = PAGE_BG, strokewidth = 1, label = "Observations",
)
band!(
    ax, eval_x, fitted_y .- band_half, fitted_y .+ band_half;
    color = (IMPRINT_PALETTE[3], 0.40), label = "95% confidence band",
)
lines!(ax, eval_x, fitted_y; color = IMPRINT_PALETTE[3], linewidth = 3, label = "LOWESS fit")

axislegend(ax; position = :lt, backgroundcolor = ELEVATED_BG, labelcolor = INK, framevisible = false)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
