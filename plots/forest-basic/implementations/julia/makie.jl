# anyplot.ai
# forest-basic: Meta-Analysis Forest Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
const STUDY = "Study"                         # role: study
const EFFECT = "Risk ratio"                   # role: effect_size
const CI_LOWER = "CI lower (95%)"             # role: ci_lower
const CI_UPPER = "CI upper (95%)"             # role: ci_upper
const WEIGHT = "Weight (%)"                   # role: weight

# Data: replace this block with your own table, for example df = CSV.read("trials.csv", DataFrame)
# 12 statin-vs-placebo RCTs, major cardiovascular events (risk ratio, 95% CI), approximating the published results
trial_names = [
    "4S (1994)", "WOSCOPS (1995)", "CARE (1996)", "AFCAPS/TexCAPS (1998)",
    "LIPID (1998)", "HPS (2002)", "PROSPER (2002)", "ASCOT-LLA (2003)",
    "CARDS (2004)", "TNT (2005)", "SPARCL (2006)", "JUPITER (2008)",
]
risk_ratio = [0.66, 0.69, 0.77, 0.63, 0.76, 0.76, 0.85, 0.64, 0.63, 0.78, 0.84, 0.56]
ci_low = [0.59, 0.57, 0.64, 0.50, 0.68, 0.72, 0.75, 0.50, 0.48, 0.69, 0.71, 0.46]
ci_high = [0.75, 0.83, 0.91, 0.79, 0.85, 0.81, 0.97, 0.83, 0.83, 0.89, 1.00, 0.69]
study_se = (log.(ci_high) .- log.(ci_low)) ./ (2 * 1.96)
inverse_variance = 1 ./ study_se .^ 2
order = sortperm(risk_ratio; rev = true)
df = DataFrame(
    STUDY => trial_names[order],
    EFFECT => risk_ratio[order],
    CI_LOWER => ci_low[order],
    CI_UPPER => ci_high[order],
    WEIGHT => (inverse_variance ./ sum(inverse_variance) .* 100)[order],
)

# Plot: pooled estimate (inverse-variance, log scale) from the table, then the chart
rows = dropmissing(df)
n_studies = nrow(rows)
log_effect = log.(rows[!, EFFECT])
log_se = (log.(rows[!, CI_UPPER]) .- log.(rows[!, CI_LOWER])) ./ (2 * 1.96)
pooled_weights = 1 ./ log_se .^ 2
pooled_log = sum(log_effect .* pooled_weights) / sum(pooled_weights)
pooled_se = sqrt(1 / sum(pooled_weights))
pooled_estimate = exp(pooled_log)
pooled_lower = exp(pooled_log - 1.96 * pooled_se)
pooled_upper = exp(pooled_log + 1.96 * pooled_se)

study_ys = collect((n_studies + 1):-1:2)
pooled_y = 1
marker_sizes = 14 .+ 26 .* (rows[!, WEIGHT] ./ maximum(rows[!, WEIGHT]))
x_low = minimum(rows[!, CI_LOWER]) - 0.07
x_high = maximum(rows[!, CI_UPPER]) + 0.22

# --- Plot ---------------------------------------------------------------
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "forest-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Risk Ratio for Major Cardiovascular Events (95% CI)",
    xlabelsize         = 14,
    xlabelcolor        = INK,
    xticks             = ceil(x_low / 0.2) * 0.2:0.2:x_high,
    xticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    yticks             = (vcat(study_ys, pooled_y), vcat(rows[!, STUDY], "Pooled effect")),
    yticklabelsize     = 12,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = true,
    ygridvisible       = false,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

xlims!(ax, x_low, x_high)
ylims!(ax, pooled_y - 0.7, n_studies + 1.8)

vlines!(ax, [1.0]; color = INK_SOFT, linestyle = :dash, linewidth = 2)

rangebars!(ax, study_ys, rows[!, CI_LOWER], rows[!, CI_UPPER];
    direction = :x, color = BRAND, linewidth = 2.5, whiskerwidth = 14)
scatter!(ax, rows[!, EFFECT], study_ys;
    markersize = marker_sizes, color = BRAND, strokewidth = 1.5, strokecolor = PAGE_BG)

pooled_half_height = 0.32
diamond = Point2f[
    (pooled_lower, pooled_y),
    (pooled_estimate, pooled_y + pooled_half_height),
    (pooled_upper, pooled_y),
    (pooled_estimate, pooled_y - pooled_half_height),
]
poly!(ax, diamond; color = INK, strokewidth = 0)

legend_elements = [
    MarkerElement(marker = :circle, color = BRAND, markersize = 16,
        strokewidth = 1.5, strokecolor = PAGE_BG),
    MarkerElement(marker = :diamond, color = INK, markersize = 18),
]
Legend(fig[1, 1], legend_elements, ["Individual study", "Pooled effect"];
    tellwidth = false, tellheight = false, halign = :right, valign = :top,
    margin = (10, 10, 10, 10), framevisible = false, labelcolor = INK_SOFT,
    labelsize = 12)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
