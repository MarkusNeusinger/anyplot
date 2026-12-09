# anyplot.ai
# frontier-efficient: Efficient Frontier for Portfolio Optimization
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using Random
using DataFrames
using LinearAlgebra

Random.seed!(42)

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]
# Imprint marks ramp (single polarity), its own stops per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const RISK   = "Risk (Annualized Std. Dev.)"      # role: risk
const RETURN = "Expected Return (Annualized)"      # role: return
const RISK_FREE_RATE = 0.02                        # annualized risk-free rate for the CML and Sharpe ratio

# Data: replace this block with your own table: one row per portfolio, one weight column per asset
Random.seed!(42)
assets = ["US Equities", "Intl Equities", "Corp Bonds", "Real Estate", "Commodities"]
expected_return = [0.10, 0.085, 0.04, 0.075, 0.055]
volatility      = [0.18, 0.20, 0.06, 0.16, 0.22]

# Single-factor correlation model: rho_ij = beta_i * beta_j (i != j), 1 on the diagonal
market_beta = [0.75, 0.70, -0.10, 0.60, 0.35]
correlation = market_beta * market_beta' + Diagonal(1 .- market_beta .^ 2)
covariance = Diagonal(volatility) * correlation * Diagonal(volatility)

n_portfolios = 400
weights = [let raw = -log.(rand(length(assets))); raw ./ sum(raw) end for _ in 1:n_portfolios]
df = DataFrame(vcat(
    [RISK => [sqrt(w' * covariance * w) for w in weights], RETURN => [dot(w, expected_return) for w in weights]],
    [name => [w[j] for w in weights] for (j, name) in enumerate(assets)],
))

# Plot: reads only df and the constants above
rows = dropmissing(df)
sim_risk = rows[!, RISK]
sim_return = rows[!, RETURN]
sim_sharpe = (sim_return .- RISK_FREE_RATE) ./ sim_risk
sharpe_label = "Sharpe ratio"

# Recover the asset model from the portfolio table: returns are linear in the
# weights, variances are linear in the covariance entries
asset_names = [n for n in names(rows) if n != RISK && n != RETURN]
n_assets = length(asset_names)
W = Matrix(rows[!, asset_names])
expected_return = W \ sim_return
pairs_ij = [(i, j) for i in 1:n_assets for j in i:n_assets]
design = [(i == j ? 1.0 : 2.0) * W[r, i] * W[r, j] for r in axes(W, 1), (i, j) in pairs_ij]
cov_entries = design \ (sim_risk .^ 2)
covariance = zeros(n_assets, n_assets)
for (k, (i, j)) in enumerate(pairs_ij)
    covariance[i, j] = cov_entries[k]
    covariance[j, i] = cov_entries[k]
end

# Analytic efficient frontier (unconstrained mean-variance, closed form)
cov_inv = inv(covariance)
ones_vec = ones(n_assets)
A = ones_vec' * cov_inv * ones_vec
B = ones_vec' * cov_inv * expected_return
C = expected_return' * cov_inv * expected_return
D = A * C - B^2

min_var_return = B / A
min_var_risk = sqrt(1 / A)

frontier_return = range(min_var_return, maximum(expected_return) * 1.08; length = 200)
frontier_variance = (A .* frontier_return .^ 2 .- 2 .* B .* frontier_return .+ C) ./ D
frontier_risk = sqrt.(frontier_variance)

# Tangency (maximum Sharpe ratio) portfolio
tangency_raw = cov_inv * (expected_return .- RISK_FREE_RATE)
tangency_weights = tangency_raw ./ sum(tangency_raw)
tangency_return = dot(tangency_weights, expected_return)
tangency_risk = sqrt(tangency_weights' * covariance * tangency_weights)

# Capital market line: from the risk-free rate through the tangency portfolio
max_risk_axis = max(maximum(sim_risk), maximum(frontier_risk)) * 1.05
cml_risk = [0.0, max_risk_axis]
cml_return = RISK_FREE_RATE .+ (tangency_return - RISK_FREE_RATE) / tangency_risk .* cml_risk

# --- Plot --------------------------------------------------------------------
pct_format(values) = [string(round(v * 100, digits = 1), "%") for v in values]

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
    ax, sim_risk, sim_return;
    color = sim_sharpe, colormap = ANYPLOT_SEQ_MARKS,
    colorrange = (minimum(sim_sharpe), maximum(sim_sharpe)),
    markersize = 11, alpha = 0.6, strokewidth = 0,
)

lines!(ax, cml_risk, cml_return; color = INK_SOFT, linewidth = 2, linestyle = :dash, label = "Capital market line")
lines!(ax, frontier_risk, collect(frontier_return); color = BRAND, linewidth = 4.5, label = "Efficient frontier")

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

# Small callouts so the two key portfolios' return/risk are legible at a glance
callout(v) = string(round(v * 100, digits = 1), "%")
text!(
    ax, min_var_risk, min_var_return;
    text = "Min variance\n$(callout(min_var_return)) / $(callout(min_var_risk))",
    color = INK_SOFT, fontsize = 11, align = (:left, :top), offset = (10, -10),
)
text!(
    ax, tangency_risk, tangency_return;
    text = "Tangency\n$(callout(tangency_return)) / $(callout(tangency_risk))",
    color = INK_SOFT, fontsize = 11, align = (:right, :bottom), offset = (-14, 12),
)

Colorbar(
    fig[1, 2];
    limits = (minimum(sim_sharpe), maximum(sim_sharpe)),
    colormap = ANYPLOT_SEQ_MARKS,
    label = sharpe_label,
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
