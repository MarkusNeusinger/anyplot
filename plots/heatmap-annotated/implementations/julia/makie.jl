# anyplot.ai
# heatmap-annotated: Annotated Heatmap
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-05

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics
using Printf

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint diverging ramp for fields: the midpoint is the page color
const ANYPLOT_DIV_FIELDS = cgrad([colorant"#AE3030", PAGE_BG, colorant"#4467A3"])

# Cell-annotation contrast colors, picked per cell from the fill's luminance
const DARK_TEXT  = colorant"#1A1A17"
const LIGHT_TEXT = colorant"#F0EFE8"

# Constants
const STRONG_THRESHOLD = 0.5  # |r| at or above this counts as a strong relationship

# Columns: set these to your table's column names
const VARIABLE_X = "Variable (column)"  # role: x
const VARIABLE_Y = "Variable (row)"     # role: y
const CORRELATION = "Correlation"       # role: value

# Data: replace this block with your own table, for example df = CSV.read("matrix.csv", DataFrame)
Random.seed!(42)
variables = [
    "Temperature", "Humidity", "Wind Speed", "Pressure",
    "Rainfall", "Solar Radiation", "Cloud Cover", "Visibility",
]
n_samples = 200

cloud_cover = randn(n_samples) .* 15 .+ 50
temperature = randn(n_samples) .* 5 .+ 20
humidity = -0.6 .* temperature .+ randn(n_samples) .* 8 .+ 70
wind_speed = randn(n_samples) .* 3 .+ 15
pressure = -0.4 .* temperature .+ randn(n_samples) .* 5 .+ 1013
rainfall = 0.5 .* humidity .+ randn(n_samples) .* 10
solar_radiation = 0.7 .* temperature .- 0.4 .* cloud_cover .+ randn(n_samples) .* 10 .+ 200
visibility = -0.5 .* humidity .- 0.3 .* cloud_cover .+ randn(n_samples) .* 5 .+ 20

measurements = hcat(
    temperature, humidity, wind_speed, pressure,
    rainfall, solar_radiation, cloud_cover, visibility,
)
corr_matrix = cor(measurements)
df = DataFrame(
    VARIABLE_X => repeat(variables; inner = length(variables)),
    VARIABLE_Y => repeat(variables; outer = length(variables)),
    CORRELATION => vec(corr_matrix),
)

# Plot: reads only df and the constants above
cols = unique(df[!, VARIABLE_X])
rows = unique(df[!, VARIABLE_Y])
n_cols = length(cols)
n_rows = length(rows)

# z[i, j]: value of column i, row j (a missing cell stays NaN and draws no fill)
z = fill(NaN, n_cols, n_rows)
for r in eachrow(df)
    z[findfirst(==(r[VARIABLE_X]), cols), findfirst(==(r[VARIABLE_Y]), rows)] = coalesce(r[CORRELATION], NaN)
end
limit = maximum(abs, filter(!isnan, z))

fig = Figure(
    size = (1200, 1200),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "heatmap-annotated · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xticks = (1:n_cols, cols),
    yticks = (1:n_rows, rows),
    xticklabelrotation = pi / 4,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xticklabelsize = 13,
    yticklabelsize = 13,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
    aspect = DataAspect(),
    yreversed = true,
)

hm = heatmap!(
    ax, 1:n_cols, 1:n_rows, z;
    colormap = ANYPLOT_DIV_FIELDS, colorrange = (-limit, limit),
)

# Page-colored cell borders keep neighbouring near-zero cells apart
for k in 0.5:(n_cols + 0.5)
    vlines!(ax, k; color = PAGE_BG, linewidth = 2)
end
for k in 0.5:(n_rows + 0.5)
    hlines!(ax, k; color = PAGE_BG, linewidth = 2)
end

for i in 1:n_cols, j in 1:n_rows
    value = z[i, j]
    isnan(value) && continue
    is_strong = cols[i] != rows[j] && abs(value) >= STRONG_THRESHOLD

    fill_color = ANYPLOT_DIV_FIELDS[(value / limit + 1) / 2]
    luminance = 0.299 * red(fill_color) + 0.587 * green(fill_color) + 0.114 * blue(fill_color)
    text_color = luminance > 0.5 ? DARK_TEXT : LIGHT_TEXT

    # Outline the strongest relationships so they read as the focal points
    if is_strong
        lines!(
            ax, [i - 0.5, i + 0.5, i + 0.5, i - 0.5, i - 0.5], [j - 0.5, j - 0.5, j + 0.5, j + 0.5, j - 0.5];
            color = INK, linewidth = 3,
        )
    end

    text!(
        ax, i, j;
        text = @sprintf("%.2f", value),
        align = (:center, :center),
        fontsize = 16,
        font = is_strong ? :bold : :regular,
        color = text_color,
    )
end

Colorbar(
    fig[1, 2], hm;
    label = CORRELATION,
    labelsize = 14,
    labelcolor = INK,
    ticklabelsize = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
