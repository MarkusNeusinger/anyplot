# anyplot.ai
# frontier-efficient: Efficient Frontier for Portfolio Optimization
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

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
# Imprint sequential ramp for colored marks (style guide, "Continuous Data")
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const RISK = "Risk (Annualized Std. Dev.)"          # role: risk
const RETURN = "Expected Return (Annualized)"       # role: return
const RISK_FREE = 0.02                              # annualized risk-free rate, sets the Sharpe ratio

# Data: replace this block with your own table, for example df = CSV.read("portfolios.csv", DataFrame)
# One row per portfolio: risk, return and one weight column per asset (named after the asset)
Random.seed!(42)
asset_names = ["US Equities", "Intl Equities", "Corp Bonds", "Real Estate", "Commodities", "Cash"]
sample_return = [0.10, 0.085, 0.04, 0.075, 0.055, 0.02]
sample_volatility = [0.18, 0.20, 0.06, 0.16, 0.22, 0.01]
# Single-factor correlation model: rho_ij = beta_i * beta_j (i != j), 1 on the diagonal
market_beta = [0.75, 0.70, -0.10, 0.60, 0.35, 0.0]
sample_correlation = market_beta * market_beta' + Diagonal(1 .- market_beta .^ 2)
sample_covariance = Diagonal(sample_volatility) * sample_correlation * Diagonal(sample_volatility)

# 400 long-only portfolios, weights uniform on the simplex
weights = [(raw = -log.(rand(length(asset_names))); raw ./ sum(raw)) for _ in 1:400]
df = hcat(
    DataFrame(
        RISK => [sqrt(w' * sample_covariance * w) for w in weights],
        RETURN => [dot(w, sample_return) for w in weights],
    ),
    DataFrame(reduce(hcat, weights)', asset_names),
)

# Plot: the asset model behind the portfolios is recovered from df by least squares
# (return is linear in the weights, risk^2 is quadratic in them), then the
# efficient frontier follows in closed form (unconstrained mean-variance)
rows = dropmissing(df)
weight_cols = setdiff(names(rows), [RISK, RETURN])
W = Matrix{Float64}(rows[!, weight_cols])
n_assets = length(weight_cols)
expected_return = W \ rows[!, RETURN]
pairs = [(i, j) for i in 1:n_assets for j in i:n_assets]
design = hcat([(i == j ? 1.0 : 2.0) .* W[:, i] .* W[:, j] for (i, j) in pairs]...)
theta = design \ (rows[!, RISK] .^ 2)
covariance = zeros(n_assets, n_assets)
for (t, (i, j)) in enumerate(pairs)
    covariance[i, j] = theta[t]
    covariance[j, i] = theta[t]
end
eig = eigen(Symmetric(covariance))
covariance = eig.vectors * Diagonal(max.(eig.values, 1e-8)) * eig.vectors'

cov_inv = inv(covariance)
ones_vec = ones(n_assets)
A = ones_vec' * cov_inv * ones_vec
B = ones_vec' * cov_inv * expected_return
C = expected_return' * cov_inv * expected_return
D = max(A * C - B^2, 1e-12)

min_var_return = B / A
min_var_risk = sqrt(1 / A)

frontier_return = collect(range(min_var_return, maximum(expected_return) * 1.08; length = 200))
frontier_risk = sqrt.(max.((A .* frontier_return .^ 2 .- 2 .* B .* frontier_return .+ C) ./ D, 0.0))

# Tangency (maximum Sharpe ratio) portfolio
tangency_raw = cov_inv * (expected_return .- RISK_FREE)
tangency_weights = tangency_raw ./ sum(tangency_raw)
tangency_return = dot(tangency_weights, expected_return)
tangency_risk = sqrt(tangency_weights' * covariance * tangency_weights)

# Sharpe ratio of every simulated portfolio, drawn as color
sharpe = (df[!, RETURN] .- RISK_FREE) ./ df[!, RISK]
sharpe_range = extrema(skipmissing(sharpe))

# Capital market line: from the risk-free rate through the tangency portfolio
max_risk_axis = max(maximum(skipmissing(df[!, RISK])), maximum(frontier_risk)) * 1.05
cml_risk = [0.0, max_risk_axis]
cml_return = RISK_FREE .+ (tangency_return - RISK_FREE) / tangency_risk .* cml_risk

pct_format(values) = [string(round(Int, v * 100), "%") for v in values]
callout(v) = string(round(v * 100, digits = 1), "%")

# Round-number tick step (1, 2 or 5 x 10^k) from the data range, shown as whole percent
function nice_step(span)
    raw = span / 8
    mag = 10.0^floor(log10(raw))
    return mag * first(m for m in (1, 2, 5, 10) if m * mag >= raw)
end
xstep = nice_step(max_risk_axis)
ystep = nice_step(maximum(frontier_return) - min_var_return)
xtick_vals = 0:xstep:max_risk_axis
ytick_vals = (floor(min_var_return / ystep) * ystep):ystep:(ceil(maximum(frontier_return) / ystep) * ystep)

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

scatter!(
    ax, df[!, RISK], df[!, RETURN];
    color = coalesce.(sharpe, NaN), colormap = ANYPLOT_SEQ_MARKS,
    colorrange = sharpe_range,
    markersize = 9, alpha = 0.55, strokewidth = 0,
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

# Callouts sit in empty regions clear of the frontier and the capital market line
text!(
    ax, min_var_risk, min_var_return;
    text = "Min variance\n$(callout(min_var_return)) return / $(callout(min_var_risk)) risk",
    color = INK, fontsize = 12, align = (:left, :center), offset = (20, -4),
)
text!(
    ax, tangency_risk, tangency_return;
    text = "Max Sharpe\n$(callout(tangency_return)) return / $(callout(tangency_risk)) risk",
    color = INK, fontsize = 12, align = (:right, :bottom), offset = (-18, 14),
)

Colorbar(
    fig[1, 2];
    limits = sharpe_range,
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

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
