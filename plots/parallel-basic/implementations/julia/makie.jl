# anyplot.ai
# parallel-basic: Basic Parallel Coordinates Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: all eight positions, brand green first
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green, ALWAYS first series
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
const LABEL_PAD = 0.06  # gap between an axis end and its min/max label, in normalized units

# Columns: set these to your table's column names
# Axis order groups the four dimensions that move together with price
# (Price, Rating, Storage, Camera) so adjacent axes stay low-crossing, and
# places the two that buck that trend (Weight, Battery) together at the end.
const DIMENSIONS = ["Price (\$)", "Rating (1-5)", "Storage (GB)", "Camera (MP)", "Weight (g)", "Battery (hrs)"]  # role: dimension_
const TIER = "Tier"  # role: category

# Data: replace this block with your own table, for example df = CSV.read("phones.csv", DataFrame)
Random.seed!(42)
tier_names = ["Budget", "Mid-range", "Premium"]
n_per_tier = 20
# Per tier: mean and sd of price, rating, battery, weight, storage, camera
tier_params = [
    (300.0, 50.0, 3.5, 0.4, 20.0, 3.0, 190.0, 15.0, 64.0, 16.0, 12.0, 3.0),
    (600.0, 80.0, 4.0, 0.3, 15.0, 3.0, 175.0, 12.0, 128.0, 20.0, 48.0, 8.0),
    (1100.0, 120.0, 4.5, 0.25, 12.0, 2.5, 200.0, 10.0, 256.0, 32.0, 108.0, 15.0),
]
# Storage ships in fixed capacities (GB); each price tier offers two of them
storage_tiers = Dict("Budget" => [64, 128], "Mid-range" => [128, 256], "Premium" => [256, 512])
price = Float64[]
rating = Float64[]
battery = Float64[]
weight = Float64[]
storage = Float64[]
camera = Float64[]
tier = String[]
for (t, (p_mu, p_sd, r_mu, r_sd, b_mu, b_sd, w_mu, w_sd, s_mu, s_sd, c_mu, c_sd)) in zip(tier_names, tier_params)
    append!(price, p_mu .+ p_sd .* randn(n_per_tier))
    append!(rating, clamp.(r_mu .+ r_sd .* randn(n_per_tier), 1.0, 5.0))
    append!(battery, clamp.(b_mu .+ b_sd .* randn(n_per_tier), 4.0, 40.0))
    append!(weight, clamp.(w_mu .+ w_sd .* randn(n_per_tier), 60.0, 400.0))
    append!(storage, Float64.(rand(storage_tiers[t], n_per_tier)))
    append!(camera, clamp.(c_mu .+ c_sd .* randn(n_per_tier), 5.0, 200.0))
    append!(tier, fill(t, n_per_tier))
end
df = DataFrame(
    DIMENSIONS[1] => price,
    DIMENSIONS[2] => rating,
    DIMENSIONS[3] => storage,
    DIMENSIONS[4] => camera,
    DIMENSIONS[5] => weight,
    DIMENSIONS[6] => battery,
    TIER => tier,
)

# Plot: reads only df and the constants above
n_dims = length(DIMENSIONS)
tiers = unique(df[!, TIER])
columns = [coalesce.(df[!, d], NaN) for d in DIMENSIONS]
col_min = [minimum(filter(!isnan, c)) for c in columns]
col_max = [maximum(filter(!isnan, c)) for c in columns]

# Min-max normalize each dimension to a shared [0, 1] vertical scale
data_norm = hcat([(columns[j] .- col_min[j]) ./ (col_max[j] - col_min[j]) for j in 1:n_dims]...)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title               = "parallel-basic · julia · makie · anyplot.ai",
    titlesize           = 20,
    titlecolor          = INK,
    titlefont           = :bold,
    backgroundcolor     = PAGE_BG,
    xticks              = (1:n_dims, DIMENSIONS),
    xticklabelsize      = 13,
    xticklabelcolor     = INK_SOFT,
    xticksvisible       = false,
    yticksvisible       = false,
    yticklabelsvisible  = false,
    ylabelvisible       = false,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinevisible  = false,
    xgridvisible        = false,
    ygridvisible        = false,
)

ylims!(ax, -2 * LABEL_PAD, 1 + 2 * LABEL_PAD)
xlims!(ax, 0.6, n_dims + 0.4)

# One vertical reference axis per dimension
# (drawn only across the data range, so the min/max labels beyond the ends stay clear of them)
for j in 1:n_dims
    lines!(ax, [j, j], [0, 1]; color = INK_SOFT, linewidth = 1.2)
end

# One connecting line per observation, colored by tier, drawn brand-first
for (k, t) in enumerate(tiers)
    for i in findall(isequal(t), df[!, TIER])
        lines!(ax, 1:n_dims, data_norm[i, :]; color = (IMPRINT_PALETTE[k], 0.38), linewidth = 1.5)
    end
end

# Original min/max labels at each axis end — the normalized scale alone hides units
for j in 1:n_dims
    text!(ax, j, 1 + LABEL_PAD; text = string(round(col_max[j]; digits = 1)),
          align = (:center, :bottom), fontsize = 12, color = INK_MUTED)
    text!(ax, j, -LABEL_PAD; text = string(round(col_min[j]; digits = 1)),
          align = (:center, :top), fontsize = 12, color = INK_MUTED)
end

Legend(
    fig[1, 2],
    [LineElement(color = IMPRINT_PALETTE[k], linewidth = 3) for k in eachindex(tiers)],
    tiers,
    TIER;
    backgroundcolor = PAGE_BG,
    framevisible     = false,
    labelcolor       = INK_SOFT,
    labelsize        = 12,
    titlecolor       = INK,
    titlesize        = 13,
)

colsize!(fig.layout, 1, Relative(0.88))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
