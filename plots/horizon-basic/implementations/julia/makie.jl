# anyplot.ai
# horizon-basic: Horizon Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const POS_COLOR = IMPRINT_PALETTE[3]  # Imprint blue: above-baseline deviation, apart from the red under color-vision deficiency
const NEG_COLOR = IMPRINT_PALETTE[5]  # matte red: below-baseline deviation

# Constants
const N_BANDS = 3  # folded bands per polarity, the horizon technique's 2-4 range
# Opaque colors of the three bands as they look in the rows (low to high), for the legend swatches
const POS_SWATCHES = THEME == "light" ?
    [colorant"#BAC5D6", colorant"#6A86B4", colorant"#4467A3"] :
    [colorant"#293548", colorant"#3B5785", colorant"#4467A3"]
const NEG_SWATCHES = THEME == "light" ?
    [colorant"#DFB2AD", colorant"#BE5A59", colorant"#AE3030"] :
    [colorant"#4E2220", colorant"#8F2B2B", colorant"#AE3030"]

# Columns: set these to your table's column names
const HOUR      = "Time (hours)"                  # role: date
const DEVIATION = "CPU load deviation (pp)"       # role: value
const SERVER    = "Server"                        # role: series

# Data: replace this block with your own table, for example df = CSV.read("cpu.csv", DataFrame)
# Ten server CPU-load deviations (percentage points) from a 24h rolling
# baseline, sampled every 10 minutes.
Random.seed!(42)
server_names = [
    "api-gateway", "auth-service", "web-frontend", "payments-svc",
    "search-index", "cache-redis", "db-primary", "db-replica",
    "worker-queue", "load-balancer",
]
n_points = 145
hours = collect(range(0.0, 24.0; length = n_points))
deviations = Float64[]
for _ in server_names
    walk = cumsum(randn(n_points) .* 0.9)
    trend = range(walk[1], walk[end]; length = n_points)
    append!(deviations, walk .- collect(trend))
end
df = DataFrame(
    HOUR => repeat(hours, length(server_names)),
    DEVIATION => deviations,
    SERVER => repeat(server_names; inner = n_points),
)

# Plot: reads only df and the constants above
servers = unique(df[!, SERVER])
n_series = length(servers)
band_height = maximum(abs.(skipmissing(df[!, DEVIATION]))) / N_BANDS
band_alphas = range(0.35, 1.0; length = N_BANDS)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1:2], "horizon-basic · julia · makie · anyplot.ai";
    fontsize = 22, color = INK, font = :bold, halign = :left, tellwidth = false,
)
Label(
    fig[2, 1:2],
    "CPU load deviation from 24h baseline, folded into $(N_BANDS) bands of ≈$(round(band_height, digits = 2))pp each per server — stronger color marks larger deviation";
    fontsize = 14, color = INK_SOFT, halign = :left, tellwidth = false,
)

for (i, name) in enumerate(servers)
    ax = Axis(
        fig[2 + i, 1];
        ylabel              = name,
        ylabelsize          = 14,
        ylabelcolor         = INK,
        ylabelrotation      = 0,
        backgroundcolor     = PAGE_BG,
        xgridvisible        = false,
        ygridvisible        = false,
        topspinevisible     = false,
        rightspinevisible   = false,
        leftspinevisible    = false,
        bottomspinevisible  = (i == n_series),
        bottomspinecolor    = INK_SOFT,
    )

    rows = df[isequal.(df[!, SERVER], name), :]
    t = Float64.(coalesce.(rows[!, HOUR], NaN))
    values = coalesce.(rows[!, DEVIATION], NaN)
    baseline = zeros(length(t))
    for b in 1:N_BANDS
        folded_pos = clamp.(values .- (b - 1) * band_height, 0.0, band_height)
        band!(ax, t, baseline, folded_pos; color = (POS_COLOR, band_alphas[b]))

        folded_neg = clamp.(.-values .- (b - 1) * band_height, 0.0, band_height)
        band!(ax, t, baseline, folded_neg; color = (NEG_COLOR, band_alphas[b]))
    end

    limits!(ax, extrema(skipmissing(df[!, HOUR])), (0.0, band_height))
    hideydecorations!(ax; label = false)

    if i == n_series
        ax.xlabel = HOUR
        ax.xlabelsize = 15
        ax.xlabelcolor = INK
        ax.xticklabelsize = 13
        ax.xticklabelcolor = INK_SOFT
        ax.xtickcolor = INK_SOFT
    else
        hidexdecorations!(ax)
    end
end

band_labels = ["$(round((b - 1) * band_height, digits = 1))–$(round(b * band_height, digits = 1)) pp" for b in 1:N_BANDS]
Legend(
    fig[3:(2 + n_series), 2],
    [
        [PolyElement(color = c) for c in POS_SWATCHES],
        [PolyElement(color = c) for c in NEG_SWATCHES],
    ],
    [band_labels, band_labels],
    ["Above baseline", "Below baseline"];
    framevisible = false,
    labelsize = 14,
    labelcolor = INK,
    titlesize = 14,
    titlecolor = INK,
    patchsize = (18, 14),
    patchlabelgap = 8,
    rowgap = 4,
    groupgap = 16,
    tellheight = false,
    valign = :top,
    halign = :left,
)

rowgap!(fig.layout, 4)
colgap!(fig.layout, 16)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
