# anyplot.ai
# forest-basic: Meta-Analysis Forest Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (Imprint palette)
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
const STUDY = "Study"                        # role: study
const EFFECT = "Risk ratio"                  # role: effect_size
const CI_LOWER = "CI lower"                  # role: ci_lower
const CI_UPPER = "CI upper"                  # role: ci_upper
const WEIGHT = "Weight (%)"                  # role: weight

# Data: fixed-effect meta-analysis of 12 statin RCTs; replace with your own table, for example df = CSV.read("studies.csv", DataFrame)
Random.seed!(42)
trial_names = [
    "4S (1994)", "WOSCOPS (1995)", "CARE (1996)", "AFCAPS/TexCAPS (1998)",
    "LIPID (1998)", "HPS (2002)", "PROSPER (2002)", "ASCOT-LLA (2003)",
    "CARDS (2004)", "TNT (2005)", "SPARCL (2006)", "JUPITER (2008)",
]
n_studies = length(trial_names)
sample_sizes = rand(60:900, n_studies)
study_se = 1.1 ./ sqrt.(sample_sizes)
log_rr = log(0.75) .+ randn(n_studies) .* 0.22 .+ randn(n_studies) .* study_se
inverse_variance = 1 ./ study_se .^ 2
df = DataFrame(
    STUDY => trial_names,
    EFFECT => exp.(log_rr),
    CI_LOWER => exp.(log_rr .- 1.96 .* study_se),
    CI_UPPER => exp.(log_rr .+ 1.96 .* study_se),
    WEIGHT => inverse_variance ./ sum(inverse_variance) .* 100,
)
sort!(df, EFFECT; rev = true)

# Plot: reads only df and the constants above
n = nrow(df)
study_ys = collect((n + 1):-1:2)
pooled_y = 1
marker_sizes = 14 .+ 26 .* (coalesce.(df[!, WEIGHT], 0.0) ./ maximum(skipmissing(df[!, WEIGHT])))

# Fixed-effect pooling on the log scale, with each study's variance recovered from its interval
complete = dropmissing(df, [EFFECT, CI_LOWER, CI_UPPER])
log_se = (log.(complete[!, CI_UPPER]) .- log.(complete[!, CI_LOWER])) ./ (2 * 1.96)
weights = 1 ./ log_se .^ 2
pooled_log = sum(log.(complete[!, EFFECT]) .* weights) / sum(weights)
pooled_se = sqrt(1 / sum(weights))
pooled_estimate = exp(pooled_log)
pooled_lower = exp(pooled_log - 1.96 * pooled_se)
pooled_upper = exp(pooled_log + 1.96 * pooled_se)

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
    xticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    yticks             = (vcat(study_ys, pooled_y), vcat(df[!, STUDY], "Pooled effect")),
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

x_low = minimum(skipmissing(df[!, CI_LOWER]))
x_high = maximum(skipmissing(df[!, CI_UPPER]))
x_pad = (x_high - x_low) * 0.05
xlims!(ax, x_low - x_pad, x_high + x_pad)
ylims!(ax, -0.5, n + 1.8)

vlines!(ax, [1.0]; color = INK_SOFT, linestyle = :dash, linewidth = 2)

rangebars!(ax, study_ys, coalesce.(df[!, CI_LOWER], NaN), coalesce.(df[!, CI_UPPER], NaN);
    direction = :x, color = BRAND, linewidth = 2.5, whiskerwidth = 14)
scatter!(ax, coalesce.(df[!, EFFECT], NaN), study_ys;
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
    PolyElement(color = INK),
]
Legend(fig[1, 1], legend_elements, ["Individual study", "Pooled effect"];
    tellwidth = false, tellheight = false, halign = :right, valign = :bottom,
    margin = (10, 10, 10, 10), framevisible = false, labelcolor = INK_SOFT,
    labelsize = 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
