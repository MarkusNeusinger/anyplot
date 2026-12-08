# anyplot.ai
# streamgraph-basic: Basic Stream Graph
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-05

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green, ALWAYS first series (Imprint palette)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const MONTH = "Month"                          # role: time
const GENRE = "Genre"                          # role: category
const HOURS = "Streaming hours (millions)"     # role: value

# Data: replace this block with your own table, for example df = CSV.read("streaming.csv", DataFrame)
Random.seed!(42)
genres = ["Pop", "Hip-Hop", "Rock", "Electronic"]
n_months = 24
base_level = [420.0, 260.0, 340.0, 180.0]
trend      = [3.5, 6.5, -4.0, 9.0]
wave_amp   = [55.0, 35.0, 45.0, 65.0]
wave_phase = [0.4, 2.1, 1.0, 3.4]
months = [Date(2024, 1, 1) + Month(t - 1) for t in 1:n_months]
hours = Float64[]
for g in eachindex(genres), t in 1:n_months
    seasonal = wave_amp[g] * sin(2π * t / 12 + wave_phase[g])
    noise = randn() * base_level[g] * 0.05
    push!(hours, max(0.0, base_level[g] + trend[g] * t + seasonal + noise))
end
df = DataFrame(
    MONTH => repeat(months, length(genres)),
    GENRE => repeat(genres; inner = n_months),
    HOURS => hours,
)

# Plot: reads only df and the constants above
genre_names = unique(df[!, GENRE])
month_list = unique(df[!, MONTH])
n_genres = length(genre_names)
n_months = length(month_list)
raw_values = zeros(Float64, n_months, n_genres)
for (g, name) in enumerate(genre_names)
    rows = df[coalesce.(df[!, GENRE] .== name, false), :]
    for (m, v) in zip(rows[!, MONTH], rows[!, HOURS])
        raw_values[findfirst(==(m), month_list), g] = coalesce(v, 0.0)
    end
end

# Smooth interpolation (Catmull-Rom spline) so each genre's layer flows
# organically between the monthly samples instead of showing sharp knots.
steps_per_segment = 12
n_smooth = (n_months - 1) * steps_per_segment + 1
x_smooth = collect(range(1, n_months; length = n_smooth))
smooth_values = zeros(Float64, n_smooth, n_genres)

for g in 1:n_genres
    idx = 1
    for i in 1:(n_months - 1)
        p0 = raw_values[max(i - 1, 1), g]
        p1 = raw_values[i, g]
        p2 = raw_values[i + 1, g]
        p3 = raw_values[min(i + 2, n_months), g]
        last_step = i == n_months - 1 ? steps_per_segment : steps_per_segment - 1
        for s in 0:last_step
            u = s / steps_per_segment
            u2 = u * u
            u3 = u2 * u
            val = 0.5 * ((2p1) + (-p0 + p2) * u +
                         (2p0 - 5p1 + 4p2 - p3) * u2 +
                         (-p0 + 3p1 - 3p2 + p3) * u3)
            smooth_values[idx, g] = max(val, 0.0)
            idx += 1
        end
    end
end

# Symmetric ("silhouette") baseline centered on zero — the defining streamgraph trait
totals = vec(sum(smooth_values; dims = 2))
baseline = -totals ./ 2
cum = cumsum(smooth_values; dims = 2)
layer_lower = zeros(Float64, n_smooth, n_genres)
layer_upper = zeros(Float64, n_smooth, n_genres)
for g in 1:n_genres
    layer_lower[:, g] = baseline .+ (g == 1 ? zeros(n_smooth) : cum[:, g - 1])
    layer_upper[:, g] = baseline .+ cum[:, g]
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "streamgraph-basic · julia · makie · anyplot.ai",
    titlesize          = 36,
    titlecolor         = INK,
    titlefont          = :bold,
    xlabel             = MONTH,
    xlabelsize         = 16,
    xlabelcolor        = INK,
    ylabel             = HOURS,
    ylabelsize         = 16,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    yticksvisible      = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)

for g in 1:n_genres
    band!(ax, x_smooth, layer_lower[:, g], layer_upper[:, g];
        color = IMPRINT_PALETTE[g])
end

# Thin background-colored strokes between adjacent bands sharpen layer
# separation where two saturated fills touch directly (style guide's
# optional outline pattern, applied here as inter-band edging).
for g in 1:(n_genres - 1)
    lines!(ax, x_smooth, layer_upper[:, g]; color = PAGE_BG, linewidth = 1.5)
end

xtick_positions = unique(vcat(1:6:n_months, n_months))
xtick_labels = [Dates.format(month_list[i], "u yyyy") for i in xtick_positions]
ax.xticks = (xtick_positions, xtick_labels)
xlims!(ax, 0.2, n_months + 0.8)

Legend(fig[1, 2],
    [PolyElement(color = IMPRINT_PALETTE[g]) for g in 1:n_genres],
    genre_names;
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 13,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
