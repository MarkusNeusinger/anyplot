# anyplot.ai
# scatter-annotated: Annotated Scatter Plot with Text Labels
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
const COMPANY = "Company"                    # role: label
const RD_SPEND = "R&D Spend (\$M)"           # role: x
const REVENUE_GROWTH = "Revenue Growth (%)"  # role: y

# Data: replace this block with your own table, for example df = CSV.read("companies.csv", DataFrame)
Random.seed!(42)
company_names = [
    "NovaSys", "ByteForge", "QuantumLeap", "DataWeave", "CloudPeak", "SwiftAI",
    "NeuralArc", "EdgeStack", "VectorFlow", "PixelCraft", "StreamLine", "CoreLogic",
    "BrightPath", "ZenithTech", "ApexData", "TrueNorth", "SilverBit", "GreenSpark",
    "BluePeak", "RedShift", "OrbitLabs", "FusionWorks", "PrimeCode", "NextWave",
]
n = length(company_names)
spend = round.(exp.(randn(n) .* 0.4 .+ 2.5); digits=1)

# Log-normal spend naturally throws a far-right tail; cap the single biggest
# spender's gap above the rest to 20% of the remaining cluster's range so the
# outlier still reads as notable without stranding the right side of the canvas.
sorted_spend = sort(spend)
gap_cap = 0.2 * (sorted_spend[end-1] - sorted_spend[1])
if maximum(spend) - sorted_spend[end-1] > gap_cap
    spend[argmax(spend)] = round(sorted_spend[end-1] + gap_cap; digits=1)
end
growth = round.(0.9 .* spend .+ randn(n) .* 6 .+ 5; digits=1)
df = DataFrame(COMPANY => company_names, RD_SPEND => spend, REVENUE_GROWTH => growth)

# Plot
rows = dropmissing(df, [COMPANY, RD_SPEND, REVENUE_GROWTH])
company_names = string.(rows[!, COMPANY])
rd_spend = Float64.(rows[!, RD_SPEND])
revenue_growth = Float64.(rows[!, REVENUE_GROWTH])
n = nrow(rows)

# Highlight a handful of notable points instead of labeling all 24: the
# biggest / leanest spenders, the top / bottom growers, and the two
# companies whose growth deviates most from the spend-growth trend. Some
# extremes coincide (e.g. the same company is both min-growth and
# min-spend), so backfill with the next-most-extreme distinct index until
# six distinct companies are highlighted.
trend_residual = revenue_growth .- 0.9 .* rd_spend
slot_rankings = [
    sortperm(revenue_growth; rev=true), sortperm(revenue_growth),
    sortperm(rd_spend; rev=true), sortperm(rd_spend),
    sortperm(trend_residual; rev=true), sortperm(trend_residual),
]
labeled_idx = Int[]
for ranking in slot_rankings
    for idx in ranking
        if idx ∉ labeled_idx
            push!(labeled_idx, idx)
            break
        end
    end
end

cx, cy = mean(rd_spend), mean(revenue_growth)
x_range = maximum(rd_spend) - minimum(rd_spend)
y_range = maximum(revenue_growth) - minimum(revenue_growth)

# Axis limits padded from the data so the offset labels have room
x_lo, x_hi = minimum(rd_spend) - 0.15 * x_range, maximum(rd_spend) + 0.2 * x_range
y_lo, y_hi = minimum(revenue_growth) - 0.2 * y_range, maximum(revenue_growth) + 0.2 * y_range

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "scatter-annotated · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = RD_SPEND,
    ylabel            = REVENUE_GROWTH,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

unlabeled_idx = setdiff(1:n, labeled_idx)
scatter!(ax, rd_spend[unlabeled_idx], revenue_growth[unlabeled_idx];
    color = BRAND, alpha = 0.7, markersize = 15, strokewidth = 1, strokecolor = PAGE_BG)

# Highlighted points get a larger, fully-opaque marker with a dark ring so
# the labeled subset reads as an unambiguous focal point — the ring makes
# the distinction independent of alpha-blending, which is easy to lose in
# a saved raster next to the merely-translucent unlabeled markers.
scatter!(ax, rd_spend[labeled_idx], revenue_growth[labeled_idx];
    color = BRAND, alpha = 1.0, markersize = 24, strokewidth = 2, strokecolor = INK)

# Explicit limits so an offset label can never fall outside the axis viewport.
xlims!(ax, x_lo, x_hi)
ylims!(ax, y_lo, y_hi)

# annotation! draws each label with a leader line to its data point. The
# offsets are in pixels and point away from the data centroid; the markers stay
# at their data values.
label_dx = [rd_spend[i] >= cx ? 70 : -70 for i in labeled_idx]
label_dy = [revenue_growth[i] >= cy ? 55 : -55 for i in labeled_idx]
annotation!(ax, label_dx, label_dy, rd_spend[labeled_idx], revenue_growth[labeled_idx];
    text = company_names[labeled_idx], fontsize = 13, textcolor = INK_SOFT,
    color = (INK_SOFT, 0.6), style = Ann.Styles.Line(),
    labelspace = :relative_pixel)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
