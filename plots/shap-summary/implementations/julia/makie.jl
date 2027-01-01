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
# Feature values are in each feature's own unit and range; every SHAP value is
# a function of its feature value (plus a little noise), centred on zero.
Random.seed!(42)
n_samples = 220
centered(x) = x .- mean(x)

tenure = round.(1 .+ 71 .* rand(n_samples))
monthly = clamp.(round.(65 .+ 25 .* randn(n_samples); digits = 2), 20, 120)
contract = [u < 0.5 ? 1 : (u < 0.8 ? 12 : 24) for u in rand(n_samples)]
data_use = clamp.(round.(exp.(log(15) .+ 0.7 .* randn(n_samples)); digits = 1), 0.5, 80)
late = min.(floor.(-0.9 .* log.(rand(n_samples))), 4)
calls = clamp.(round.(2 .+ 1.5 .* randn(n_samples)), 0, 8)
total = round.(tenure .* monthly .* (1 .+ 0.03 .* randn(n_samples)); digits = 2)
dependents = Float64.(rand(n_samples) .< 0.3)
paperless = Float64.(rand(n_samples) .< 0.6)
senior = Float64.(rand(n_samples) .< 0.16)

z_data = clamp.((log.(data_use) .- log(15)) ./ 0.7, -2.2, 2.2)
z_total = (total .- mean(total)) ./ std(total)
contract_effect = [c == 1 ? 0.5 : (c == 12 ? -0.1 : -0.6) for c in contract]
noise(scale) = scale .* randn(n_samples)

features = [
    # name, feature values, SHAP values
    ("Tenure (Months)", tenure, -1.5 .* (tenure .- 36.5) ./ 35.5 .+ noise(0.12)),
    ("Monthly Charges (USD)", monthly, 0.55 .* (monthly .- 65) ./ 25 .+ noise(0.15)),
    ("Contract Length (Months)", contract, centered(contract_effect) .+ noise(0.12)),
    ("Late Payments", late, 0.4 .* (late .- mean(late)) .+ noise(0.12)),
    # U-shaped: light and heavy users both push the prediction up
    ("Data Use (GB per Month)", data_use, 0.3 .* (z_data .^ 2 .- 1) .+ noise(0.1)),
    ("Tech Support Calls", calls, 0.15 .* (calls .- mean(calls)) .+ noise(0.1)),
    ("Total Charges (USD)", total, 0.1 .* z_total .+ noise(0.1)),
    ("Dependents", dependents, -0.3 .* (dependents .- mean(dependents)) .+ noise(0.06)),
    ("Paperless Billing", paperless, 0.22 .* (paperless .- mean(paperless)) .+ noise(0.05)),
    ("Senior Citizen", senior, 0.5 .* (senior .- mean(senior)) .+ noise(0.05)),
]

df = DataFrame(
    FEATURE => reduce(vcat, [fill(f[1], n_samples) for f in features]),
    FEATURE_VALUE => reduce(vcat, [Float64.(f[2]) for f in features]),
    SHAP => reduce(vcat, [Float64.(f[3]) for f in features]),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [FEATURE, FEATURE_VALUE, SHAP])

# Sort features by mean absolute SHAP value, most important first.
names = unique(rows[!, FEATURE])
mean_abs_shap = [mean(abs.(rows[rows[!, FEATURE] .== f, SHAP])) for f in names]
ranked = names[sortperm(mean_abs_shap, rev = true)]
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

# x ticks every 0.5, in wider steps when the axis gets longer.
tick_step = 0.5 * 2.0^max(0, ceil(log2(2 * max_abs_shap / 8)))
x_ticks = collect(ceil(-max_abs_shap / tick_step) * tick_step:tick_step:floor(max_abs_shap / tick_step) * tick_step)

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
    xticks = x_ticks,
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
