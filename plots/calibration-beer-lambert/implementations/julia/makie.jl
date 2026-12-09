# anyplot.ai
# calibration-beer-lambert: Beer-Lambert Calibration Curve
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-03

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics
using Printf

# Theme tokens (Imprint palette — theme-adaptive chrome)
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — Imprint brand green (always first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const CONCENTRATION = "Concentration (mg/L)"  # role: concentration
const ABSORBANCE    = "Absorbance"            # role: absorbance

# Data: nitrate colorimetric assay, UV-Vis at 540 nm; replace with your own table, for example df = CSV.read("standards.csv", DataFrame)
Random.seed!(42)
conc = Float64[0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 15.0]  # mg/L
absorb = 0.065 .* conc .+ randn(length(conc)) .* 0.008     # Beer-Lambert: A = εlc
absorb[1] = max(0.0, absorb[1])                            # blank must be non-negative
df = DataFrame(CONCENTRATION => conc, ABSORBANCE => absorb)

# Plot: reads only df and the constants above
# Linear regression (ordinary least squares)
rows = dropmissing(df, [CONCENTRATION, ABSORBANCE])
x = rows[!, CONCENTRATION]
y = rows[!, ABSORBANCE]
n = length(x)
x_mean = mean(x)
y_mean = mean(y)
sxx = sum((x .- x_mean) .^ 2)
slope = sum((x .- x_mean) .* (y .- y_mean)) / sxx
intercept = y_mean - slope * x_mean

# Goodness of fit
ss_res = sum((y .- (slope .* x .+ intercept)) .^ 2)
r_squared = 1.0 - ss_res / sum((y .- y_mean) .^ 2)

# Regression line and 95% prediction interval
x_fit = collect(range(0.0, maximum(x) * 1.1, length = 300))
y_fit = slope .* x_fit .+ intercept
se_pred = sqrt.(ss_res / (n - 2) .* (1.0 ./ n .+ (x_fit .- x_mean) .^ 2 ./ sxx))
# Student t quantile (97.5 %, n - 2 degrees of freedom) by Cornish-Fisher expansion
z = 1.959964
dof = n - 2
t_crit = z + (z^3 + z) / (4dof) + (5z^5 + 16z^3 + 3z) / (96dof^2)
y_upper = y_fit .+ t_crit .* se_pred
y_lower = y_fit .- t_crit .* se_pred

# Unknown sample: determine concentration from measured absorbance
unknown_abs = 0.53 * maximum(y)
unknown_conc = (unknown_abs - intercept) / slope

# Annotation strings
eq_str = @sprintf("y = %.4fx %+.4f\nR² = %.4f", slope, intercept, r_squared)
unknown_label = @sprintf("Unknown sample (A = %.3f)", unknown_abs)

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "calibration-beer-lambert · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = CONCENTRATION,
    ylabel             = ABSORBANCE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# 95% prediction interval band
band!(ax, x_fit, y_lower, y_upper;
    color = (IMPRINT_PALETTE[1], 0.3),
    label = "95% Prediction interval")

# Regression line
lines!(ax, x_fit, y_fit;
    color     = IMPRINT_PALETTE[1],
    linewidth = 2.5,
    label     = "Linear fit")

# Calibration standard points
scatter!(ax, x, y;
    color       = IMPRINT_PALETTE[1],
    markersize  = 14,
    strokecolor = PAGE_BG,
    strokewidth = 1,
    label       = "Calibration standards",
)

# Dashed guide lines for unknown sample determination (no legend entry)
lines!(ax, [0.0, unknown_conc], [unknown_abs, unknown_abs];
    color     = IMPRINT_PALETTE[3],
    linewidth = 1.5,
    linestyle = :dash,
)
lines!(ax, [unknown_conc, unknown_conc], [0.0, unknown_abs];
    color     = IMPRINT_PALETTE[3],
    linewidth = 1.5,
    linestyle = :dash,
)

# Unknown sample marker
scatter!(ax, [unknown_conc], [unknown_abs];
    color       = IMPRINT_PALETTE[3],
    markersize  = 16,
    marker      = :diamond,
    strokecolor = PAGE_BG,
    strokewidth = 1,
    label       = unknown_label,
)

# Regression equation and R² annotation (lower-right area, data coordinates)
text!(ax, maximum(x_fit) * 0.96, maximum(y) * 0.04;
    text     = eq_str,
    align    = (:right, :bottom),
    color    = INK_MUTED,
    fontsize = 15,
)

xlims!(ax, -0.03 * maximum(x_fit), maximum(x_fit) * 1.03)
ylims!(ax, -0.05 * maximum(y), maximum(y) * 1.17)

# Legend — identifies all four visual elements for unfamiliar readers
axislegend(ax;
    position        = :lt,
    labelcolor      = INK,
    labelsize       = 12,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    framevisible    = true,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
