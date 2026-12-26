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
const EFFECT = "Difference (Hedges' g)"       # role: effect_size
const CI_LOWER = "CI lower (95%)"             # role: ci_lower
const CI_UPPER = "CI upper (95%)"             # role: ci_upper
const WEIGHT = "Weight (%)"                   # role: weight

# Data: replace this block with your own table, for example df = CSV.read("trials.csv", DataFrame)
# 12 invented trials of children's music lessons vs. other lessons, effect on verbal memory (Hedges' g, 95% CI)
trial_names = [
    "Juarez 2020", "Okafor 2018", "Lindqvist 2016", "Tanaka 2021",
    "Moreau 2019", "Haddad 2015", "Kowalski 2017", "Brennan 2022",
    "Silva 2014", "Nakamura 2023", "Petrov 2013", "Adeyemi 2012",
]
hedges_g = [0.71, 0.58, 0.52, 0.47, 0.41, 0.36, 0.30, 0.24, 0.17, 0.09, -0.05, -0.24]
interval_width = [1.40, 1.10, 0.90, 0.40, 0.60, 1.00, 0.50, 0.80, 1.20, 0.45, 0.70, 0.95]
ci_low = hedges_g .- interval_width ./ 2
ci_high = hedges_g .+ interval_width ./ 2
study_se = (ci_high .- ci_low) ./ (2 * 1.96)
inverse_variance = 1 ./ study_se .^ 2
order = sortperm(hedges_g; rev = true)
df = DataFrame(
    STUDY => trial_names[order],
    EFFECT => hedges_g[order],
    CI_LOWER => ci_low[order],
    CI_UPPER => ci_high[order],
    WEIGHT => (inverse_variance ./ sum(inverse_variance) .* 100)[order],
)

# Plot: pooled estimate (inverse-variance, linear scale) from the table, then the chart
rows = dropmissing(df)
n_studies = nrow(rows)
row_se = (rows[!, CI_UPPER] .- rows[!, CI_LOWER]) ./ (2 * 1.96)
pooled_weights = 1 ./ row_se .^ 2
pooled_estimate = sum(rows[!, EFFECT] .* pooled_weights) / sum(pooled_weights)
pooled_se = sqrt(1 / sum(pooled_weights))
pooled_lower = pooled_estimate - 1.96 * pooled_se
pooled_upper = pooled_estimate + 1.96 * pooled_se

study_ys = collect((n_studies + 1):-1:2)
pooled_y = 1
# marker area (diameter squared) proportional to weight; the lightest study gets a 11-unit marker
marker_sizes = 11 .* sqrt.(rows[!, WEIGHT] ./ minimum(rows[!, WEIGHT]))
x_low = minimum(rows[!, CI_LOWER]) - 0.1
x_high = maximum(rows[!, CI_UPPER]) + 0.1

# --- Plot ---------------------------------------------------------------
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Music Lessons and Verbal Memory · forest-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Difference in verbal memory (Hedges' g, 95% CI)",
    xlabelsize         = 14,
    xlabelcolor        = INK,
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

vlines!(ax, [0.0]; color = INK_SOFT, linestyle = :dash, linewidth = 2)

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

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
