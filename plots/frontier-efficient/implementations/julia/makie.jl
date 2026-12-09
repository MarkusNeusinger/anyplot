# anyplot.ai
# frontier-efficient: Efficient Frontier for Portfolio Optimization
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using LinearAlgebra

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Imprint sequential ramp for marks, with its own stops per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Constants: the asset universe (5 assets, annualized figures) and the risk-free rate
const EXPECTED_RETURN = [0.10, 0.085, 0.04, 0.075, 0.055]
const VOLATILITY      = [0.18, 0.20, 0.06, 0.16, 0.22]
const RISK_FREE_RATE  = 0.02
# Single-factor correlation model: rho_ij = beta_i * beta_j (i != j), 1 on the
# diagonal; positive definite as long as every |beta| < 1.
const MARKET_BETA = [0.75, 0.70, -0.10, 0.60, 0.35]
const COVARIANCE = Diagonal(VOLATILITY) *
    (MARKET_BETA * MARKET_BETA' + Diagonal(1 .- MARKET_BETA .^ 2)) * Diagonal(VOLATILITY)

# Columns: set these to your table's column names
const RISK   = "Risk (Annualized Std. Dev.)"      # role: risk
const RETURN = "Expected Return (Annualized)"     # role: return

# Data: replace this block with your own table, for example df = CSV.read("portfolios.csv", DataFrame)
Random.seed!(42)
n_portfolios = 400
weights = let raw = -log.(rand(n_portfolios, length(EXPECTED_RETURN)))   # uniform on the simplex
    raw ./ sum(raw; dims = 2)
end
df = DataFrame(
    RISK   => [sqrt(w' * COVARIANCE * w) for w in eachrow(weights)],
    RETURN => weights * EXPECTED_RETURN,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [RISK, RETURN])
sharpe = (rows[!, RETURN] .- RISK_FREE_RATE) ./ rows[!, RISK]

# Analytic efficient frontier (unconstrained mean-variance, closed form)
cov_inv = inv(COVARIANCE)
ones_vec = ones(length(EXPECTED_RETURN))
A = ones_vec' * cov_inv * ones_vec
B = ones_vec' * cov_inv * EXPECTED_RETURN
C = EXPECTED_RETURN' * cov_inv * EXPECTED_RETURN
D = A * C - B^2

min_var_return = B / A
min_var_risk = sqrt(1 / A)

frontier_return = collect(range(min_var_return, maximum(EXPECTED_RETURN) * 1.08; length = 200))
frontier_risk = sqrt.((A .* frontier_return .^ 2 .- 2 .* B .* frontier_return .+ C) ./ D)

# Tangency (maximum Sharpe ratio) portfolio
tangency_raw = cov_inv * (EXPECTED_RETURN .- RISK_FREE_RATE)
tangency_weights = tangency_raw ./ sum(tangency_raw)
tangency_return = dot(tangency_weights, EXPECTED_RETURN)
tangency_risk = sqrt(tangency_weights' * COVARIANCE * tangency_weights)

# Capital market line: from the risk-free rate through the tangency portfolio
max_risk_axis = max(maximum(rows[!, RISK]), maximum(frontier_risk)) * 1.05
cml_risk = [0.0, max_risk_axis]
cml_return = RISK_FREE_RATE .+ (tangency_return - RISK_FREE_RATE) / tangency_risk .* cml_risk

pct_format(values) = [string(round(Int, v * 100), "%") for v in values]

# Round tick steps (1, 2 or 5 times a power of ten) from each axis range
nice_step(range_width) = 2 * 10.0^floor(log10(range_width / 4))
x_step = nice_step(max_risk_axis)
y_step = nice_step(maximum(frontier_return) - RISK_FREE_RATE)
xtick_vals = 0:x_step:max_risk_axis
ytick_vals = (floor(RISK_FREE_RATE / y_step) * y_step):y_step:maximum(frontier_return)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "frontier-efficient · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = RISK,
    ylabel             = RETURN,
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
    xticks             = xtick_vals,
    yticks             = ytick_vals,
    xtickformat        = pct_format,
    ytickformat        = pct_format,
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
xlims!(ax, 0, max_risk_axis)
ylims!(ax, RISK_FREE_RATE - 0.004, maximum(frontier_return) + 0.006)

scatter!(
    ax, rows[!, RISK], rows[!, RETURN];
    color = sharpe, colormap = ANYPLOT_SEQ_MARKS,
    colorrange = (minimum(sharpe), maximum(sharpe)),
    markersize = 11, alpha = 0.6, strokewidth = 0,
)

lines!(ax, cml_risk, cml_return; color = INK_SOFT, linewidth = 2, linestyle = :dash, label = "Capital market line")
lines!(ax, frontier_risk, frontier_return; color = BRAND, linewidth = 4.5, label = "Efficient frontier")

scatter!(
    ax, [min_var_risk], [min_var_return];
    color = IMPRINT_PALETTE[2], marker = :diamond, markersize = 24,
    strokewidth = 1.5, strokecolor = PAGE_BG, label = "Minimum-variance portfolio",
)
scatter!(
    ax, [tangency_risk], [tangency_return];
    color = IMPRINT_PALETTE[4], marker = :star5, markersize = 26,
    strokewidth = 1.5, strokecolor = PAGE_BG, label = "Max Sharpe (tangency) portfolio",
)

# Callouts: return / risk of the two key portfolios
callout(v) = string(round(v * 100, digits = 1), "%")
text!(
    ax, min_var_risk, min_var_return;
    text = "Min variance\n$(callout(min_var_return)) / $(callout(min_var_risk))",
    color = INK_SOFT, fontsize = 11, align = (:left, :top), offset = (10, -10),
)
text!(
    ax, tangency_risk, tangency_return;
    text = "Tangency\n$(callout(tangency_return)) / $(callout(tangency_risk))",
    color = INK_SOFT, fontsize = 11, align = (:right, :bottom), offset = (-14, 14),
)

Colorbar(
    fig[1, 2];
    limits = (minimum(sharpe), maximum(sharpe)),
    colormap = ANYPLOT_SEQ_MARKS,
    label = "Sharpe ratio",
    labelcolor = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
    width = 22,
)

axislegend(
    ax; position = :rb, framevisible = true,
    backgroundcolor = ELEVATED_BG, framecolor = INK_SOFT,
    labelcolor = INK, labelsize = 12, patchsize = (24, 12),
)

colsize!(fig.layout, 1, Relative(0.92))

# --- Save ---------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
