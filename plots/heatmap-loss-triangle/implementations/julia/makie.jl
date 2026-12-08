# anyplot.ai
# heatmap-loss-triangle: Actuarial Loss Development Triangle
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint continuous ramps (fields: colored cells that fill the plot)
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])
const PROJECTED_SHARE = 0.55  # weight of the ramp color in a projected cell; the rest is the page

# Columns: set these to your table's column names
const ACCIDENT_YEAR = "Accident year"                     # role: accident_year
const DEV_PERIOD    = "Development period (years)"        # role: development_period
const CUMULATIVE    = "Cumulative paid claims (USD thousand)"  # role: cumulative_amount
const IS_PROJECTED  = "Projected"                          # role: is_projected

# Data: replace this block with your own table, for example df = CSV.read("triangle.csv", DataFrame)
Random.seed!(42)
n_years = 10
ultimate = [42.5, 48.2, 51.8, 55.3, 60.1, 63.7, 58.9, 67.4, 72.1, 78.5]  # USD million
link_ratios = [3.421, 1.845, 1.412, 1.198, 1.087, 1.042, 1.018, 1.008, 1.003]
share_paid = reverse(cumprod(1 ./ reverse(link_ratios)))
share_paid = vcat(share_paid, 1.0)
year_noise = 1.0 .+ randn(n_years) .* 0.06
df = DataFrame(
    ACCIDENT_YEAR => repeat(2015:2024; inner = n_years),
    DEV_PERIOD => repeat(1:n_years; outer = n_years),
    CUMULATIVE => [ultimate[y] * 1000 * share_paid[d] * year_noise[y] for y in 1:n_years for d in 1:n_years],
    IS_PROJECTED => [d > n_years - y + 1 for y in 1:n_years for d in 1:n_years],
)

# Plot: reads only df and the constants above
years   = sort(unique(df[!, ACCIDENT_YEAR]))
periods = sort(unique(df[!, DEV_PERIOD]))
row_of  = Dict(y => i for (i, y) in enumerate(years))
col_of  = Dict(p => j for (j, p) in enumerate(periods))
rows    = [row_of[y] for y in df[!, ACCIDENT_YEAR]]
cols    = [col_of[p] for p in df[!, DEV_PERIOD]]
values  = Float64.(coalesce.(df[!, CUMULATIVE], NaN))
proj    = Bool.(coalesce.(df[!, IS_PROJECTED], false))

grid = fill(NaN, length(years), length(periods))
is_proj = fill(true, length(years), length(periods))
for k in eachindex(values)
    grid[rows[k], cols[k]] = values[k]
    is_proj[rows[k], cols[k]] = proj[k]
end
finite = filter(!isnan, values)
lo, hi = isempty(finite) ? (0.0, 1.0) : extrema(finite)
span = hi > lo ? hi - lo : 1.0

# Weighted age-to-age factors: sum of column j+1 over sum of column j, observed pairs only
factors = Float64[]
for j in 1:(length(periods) - 1)
    pair = [i for i in eachindex(years) if !is_proj[i, j + 1] && !isnan(grid[i, j + 1]) && !isnan(grid[i, j])]
    push!(factors, isempty(pair) ? NaN : sum(grid[pair, j + 1]) / sum(grid[pair, j]))
end

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(fig[1, 1],
    "Loss Development Triangle · heatmap-loss-triangle · julia · makie · anyplot.ai";
    fontsize  = 20,
    color     = INK,
    font      = :bold,
    padding   = (0, 0, 8, 0),
    tellwidth = false,
)

ax = Axis(
    fig[2, 1];
    backgroundcolor   = PAGE_BG,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
    xlabel            = DEV_PERIOD,
    ylabel            = ACCIDENT_YEAR,
    xlabelsize        = 16,
    ylabelsize        = 16,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
    xticks            = (eachindex(periods), string.(periods)),
    yticks            = (eachindex(years), string.(years)),
    yreversed         = true,
)

# One rectangle per cell: one sequential scale for every amount; projected cells are the same
# color tinted toward the page and outlined, so intensity always rises with the amount
half = 0.46
for k in eachindex(values)
    v = values[k]
    isnan(v) && continue
    ramp_color = RGB(IMPRINT_SEQ[(v - lo) / span])
    fill_color = proj[k] ? weighted_color_mean(PROJECTED_SHARE, ramp_color, PAGE_BG) : ramp_color
    poly!(ax,
        Point2f[(cols[k] - half, rows[k] - half), (cols[k] + half, rows[k] - half),
                (cols[k] + half, rows[k] + half), (cols[k] - half, rows[k] + half)];
        color       = fill_color,
        strokecolor = proj[k] ? INK_SOFT : PAGE_BG,
        strokewidth = proj[k] ? 1.2 : 1.5,
    )
    lum = 0.299 * red(fill_color) + 0.587 * green(fill_color) + 0.114 * blue(fill_color)
    amount = round(Int, v)
    label_str = replace(string(amount), r"(?<=\d)(?=(\d{3})+$)" => ",")
    text!(ax, cols[k], rows[k];
        text  = label_str,
        fontsize = 12,
        color = lum > 0.45 ? colorant"#1A1A17" : colorant"#F0EFE8",
        align = (:center, :center),
    )
end

# Evaluation boundary: staircase between the last observed and first projected cell of every row
last_obs = [maximum(cols[(rows .== i) .& .!proj]; init = 0) for i in eachindex(years)]
step_x = Float64[]
step_y = Float64[]
for i in eachindex(years)
    push!(step_x, last_obs[i] + 0.5, last_obs[i] + 0.5)
    push!(step_y, i - 0.5, i + 0.5)
end
lines!(ax, step_x, step_y; color = INK, linewidth = 3)

xlims!(ax, 0.5, length(periods) + 0.5)
ylims!(ax, length(years) + 0.5, 0.5)

# Factor row, aligned under the columns each factor links
ax_f = Axis(
    fig[3, 1];
    backgroundcolor   = PAGE_BG,
    ylabel            = "Age-to-age factor",
    ylabelcolor       = INK_SOFT,
    ylabelsize        = 14,
    xticksvisible     = false,
    xticklabelsvisible = false,
    yticksvisible     = false,
    yticklabelsvisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
    leftspinevisible  = false,
    rightspinevisible = false,
    topspinevisible   = false,
    bottomspinevisible = false,
)
linkxaxes!(ax, ax_f)
xlims!(ax_f, 0.5, length(periods) + 0.5)
ylims!(ax_f, 0, 1)
text!(ax_f, collect(1:length(factors)) .+ 0.5, fill(0.5, length(factors));
    text     = [isnan(f) ? "—" : string(round(f; digits = 3)) for f in factors],
    fontsize = 14,
    color    = INK,
    align    = (:center, :center),
)

Legend(fig[4, 1],
    [PolyElement(color = IMPRINT_SEQ[0.5], strokecolor = :transparent),
     PolyElement(color = weighted_color_mean(PROJECTED_SHARE, RGB(IMPRINT_SEQ[0.5]), PAGE_BG), strokecolor = INK_SOFT, strokewidth = 1.2),
     LineElement(color = INK, linewidth = 3)],
    ["Actual (observed)", "Projected (IBNR estimate)", "Latest evaluation diagonal"];
    orientation     = :horizontal,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 14,
    patchsize       = (24, 16),
    tellwidth       = false,
    padding         = (10, 10, 6, 6),
)

rowsize!(fig.layout, 2, Auto(1.0))
rowsize!(fig.layout, 3, Fixed(40))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
