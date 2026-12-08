# anyplot.ai
# scatter-regression-linear: Scatter Plot with Linear Regression
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const TEMPERATURE = "Average Temperature (°C)"        # role: x
const ENERGY = "Daily Energy Consumption (kWh)"       # role: y

# Data: replace this block with your own table, for example df = CSV.read("energy.csv", DataFrame)
Random.seed!(42)
temperature = rand(15.0:0.1:35.0, 150)
df = DataFrame(
    TEMPERATURE => temperature,
    ENERGY => 12.0 .+ 3.4 .* temperature .+ randn(150) .* 15.0,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [TEMPERATURE, ENERGY])
x = rows[!, TEMPERATURE]
y = rows[!, ENERGY]
n = length(x)

# Ordinary least squares fit with a 95% confidence band for the mean response
x_mean = mean(x)
y_mean = mean(y)
sum_xx = sum((x .- x_mean) .^ 2)
slope = sum((x .- x_mean) .* (y .- y_mean)) / sum_xx
intercept = y_mean - slope * x_mean
ss_res = sum((y .- (intercept .+ slope .* x)) .^ 2)
r_squared = 1 - ss_res / sum((y .- y_mean) .^ 2)
residual_se = sqrt(ss_res / (n - 2))
t_critical = 1.96  # normal approximation for the 95% interval, valid for n > 100

x_line = range(minimum(x), maximum(x), length = 200)
y_line = intercept .+ slope .* x_line
se_fit = residual_se .* sqrt.(1 / n .+ (x_line .- x_mean) .^ 2 ./ sum_xx)
y_lower = y_line .- t_critical .* se_fit
y_upper = y_line .+ t_critical .* se_fit

POINT_COLOR = (IMPRINT_PALETTE[1], 0.65)
FIT_COLOR = IMPRINT_PALETTE[3]
BAND_COLOR = (IMPRINT_PALETTE[3], 0.16)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "scatter-regression-linear · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TEMPERATURE,
    ylabel             = ENERGY,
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
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

band!(ax, x_line, y_lower, y_upper; color = BAND_COLOR)
scatter!(ax, x, y; color = POINT_COLOR, markersize = 10, strokewidth = 0)
lines!(ax, x_line, y_line; color = FIT_COLOR, linewidth = 3)

# Equation callout: a drop-shadow rect under a bordered panel, in relative axis space
poly!(ax, Point2f[(0.022, 0.975), (0.335, 0.975), (0.335, 0.865), (0.022, 0.865)];
    space = :relative, color = (INK, 0.06), strokewidth = 0)
poly!(ax, Point2f[(0.015, 0.985), (0.328, 0.985), (0.328, 0.875), (0.015, 0.875)];
    space = :relative, color = (ELEVATED_BG, 0.92), strokecolor = INK_SOFT, strokewidth = 1)

equation_sign = intercept >= 0 ? "+" : "-"
equation = "y = $(round(slope, digits = 2))x $equation_sign $(round(abs(intercept), digits = 1))"
text!(ax, 0.035, 0.955; text = "$equation\nR² = $(round(r_squared, digits = 3))",
    space = :relative, align = (:left, :top), fontsize = 16, color = INK)

legend_elements = [
    MarkerElement(color = POINT_COLOR, marker = :circle, markersize = 10),
    LineElement(color = FIT_COLOR, linewidth = 3),
    PolyElement(color = BAND_COLOR),
]
Legend(fig[1, 2], legend_elements, ["Observed data", "Linear fit", "95% CI band"];
    framevisible    = false,
    labelcolor      = INK,
    labelsize       = 13,
    backgroundcolor = PAGE_BG,
    tellheight      = false,
    valign          = :top,
)
colsize!(fig.layout, 2, Relative(0.13))
colgap!(fig.layout, 1, 18)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
