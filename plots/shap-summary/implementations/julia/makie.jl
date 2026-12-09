# anyplot.ai
# shap-summary: SHAP Summary Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Makie
using DataFrames
using Colors
using Random
using Statistics

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette (brand green is position 1)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Imprint diverging ramp for marks: red - neutral grey - blue; flipped below so
# low feature values are blue and high ones red.
const ANYPLOT_DIV_MARKS = cgrad([colorant"#AE3030", THEME == "light" ? colorant"#6B6A63" : colorant"#686762", colorant"#4467A3"])

# Columns: set these to your table's column names
const FEATURE = "Feature"                                  # role: feature_names
const FEATURE_VALUE = "Feature value"                      # role: feature_values
const SHAP = "SHAP value (impact on model output)"         # role: shap_values

# Data: replace this block with your own table, for example df = CSV.read("shap.csv", DataFrame)
# Synthetic SHAP output for a customer-churn classifier (TreeExplainer-style).
Random.seed!(42)
feature_names_raw = [
    "Contract Type", "Tenure (Months)", "Monthly Charges", "Tech Support Calls",
    "Internet Service", "Total Charges", "Payment Method", "Dependents",
    "Paperless Billing", "Senior Citizen",
]
n_samples = 220
# Per-feature effect scale (drives mean |SHAP|) and sign of the value-effect
# correlation (a high feature value can push the prediction up OR down).
effect_scale = [0.95, 0.85, 0.78, 0.42, 0.38, 0.34, 0.24, 0.20, 0.16, 0.12]
direction    = [1, -1, 1, 1, -1, 1, -1, -1, 1, -1]
# Feature kinds: continuous, 3-level contract, or binary flag. Monthly Charges
# acts non-linearly (both low and high values push the prediction up).
n_levels  = [3, 0, 0, 0, 0, 0, 0, 2, 2, 2]   # 0 = continuous
quadratic = [false, false, true, false, false, false, false, false, false, false]

feature_values_raw = randn(n_samples, length(feature_names_raw))
for j in eachindex(feature_names_raw)
    n_levels[j] > 0 && (feature_values_raw[:, j] = Float64.(rand(0:(n_levels[j] - 1), n_samples)))
end
shap_values_raw = similar(feature_values_raw)
for j in eachindex(feature_names_raw)
    z = (feature_values_raw[:, j] .- mean(feature_values_raw[:, j])) ./ std(feature_values_raw[:, j])
    signal = quadratic[j] ? effect_scale[j] .* (clamp.(z, -1.8, 1.8) .^ 2 .- 1) : direction[j] .* z .* effect_scale[j]
    noise = randn(n_samples) .* effect_scale[j] .* 0.35
    shap_values_raw[:, j] = signal .+ noise
end

df = DataFrame(
    FEATURE => repeat(feature_names_raw; inner = n_samples),
    FEATURE_VALUE => vec(feature_values_raw),
    SHAP => vec(shap_values_raw),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [FEATURE, FEATURE_VALUE, SHAP])

# Sort features by mean absolute SHAP value, most important first.
features = unique(rows[!, FEATURE])
mean_abs_shap = [mean(abs.(rows[rows[!, FEATURE] .== f, SHAP])) for f in features]
ranked = features[sortperm(mean_abs_shap, rev = true)]
n_features = length(ranked)

# Beeswarm layout per feature: bin the SHAP values, stack same-bin points
# alternately above/below the row centre (layout only, x stays the SHAP value).
n_bins = 24
jitter_width = 0.38
xs = Float64[]
ys = Float64[]
colors = Float64[]
for (rank, f) in enumerate(ranked)
    sub = rows[rows[!, FEATURE] .== f, :]
    values = sub[!, SHAP]
    fvals = sub[!, FEATURE_VALUE]
    lo, hi = extrema(values)
    edges = range(lo, hi, length = n_bins + 1)
    counts = zeros(Int, n_bins)
    offsets = zeros(Float64, length(values))
    for i in eachindex(values)
        b = clamp(searchsortedlast(edges, values[i]), 1, n_bins)
        k = counts[b]
        offsets[i] = (isodd(k) ? -1.0 : 1.0) * ceil(k / 2)
        counts[b] += 1
    end
    flo, fhi = extrema(fvals)
    append!(xs, values)
    append!(ys, (n_features - rank + 1) .+ offsets ./ max(maximum(counts), 1) .* jitter_width)
    append!(colors, (fvals .- flo) ./ max(fhi - flo, eps()))
end

max_abs_shap = maximum(abs.(xs)) * 1.15

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "shap-summary · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = SHAP,
    ylabel = FEATURE,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelsize = 13,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible = false,
    yticks = (1:n_features, reverse(ranked)),
    xticks = (-ceil(Int, max_abs_shap)):0.5:ceil(Int, max_abs_shap),
)
xlims!(ax, -max_abs_shap, max_abs_shap)
ylims!(ax, 0.3, n_features + 0.7)

# Subtle accent band behind the top (most important) feature row.
hspan!(
    ax, n_features - 0.5, n_features + 0.5;
    color = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, 0.08),
)

vlines!(ax, 0; color = INK_SOFT, linewidth = 1.5, linestyle = :dash)

scatter!(
    ax, xs, ys;
    color = colors,
    colormap = reverse(ANYPLOT_DIV_MARKS),
    colorrange = (0, 1),
    markersize = 7,
    strokewidth = 0.5,
    strokecolor = PAGE_BG,
    alpha = 0.75,
)

Colorbar(
    fig[1, 2];
    colormap = reverse(ANYPLOT_DIV_MARKS),
    limits = (0, 1),
    label = FEATURE_VALUE,
    labelcolor = INK,
    ticks = ([0, 1], ["Low", "High"]),
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
    width = 18,
)
colsize!(fig.layout, 2, Relative(0.035))

# --- Save ------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
