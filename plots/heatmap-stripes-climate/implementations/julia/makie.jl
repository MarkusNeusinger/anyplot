# anyplot.ai
# heatmap-stripes-climate: Climate Warming Stripes
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-02

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME   = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK     = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const TITLE   = "heatmap-stripes-climate · julia · makie · anyplot.ai"

# Imprint diverging ramp (fields): blue for cold, page color at zero, red for warm
const IMPRINT_DIV = cgrad([colorant"#4467A3", PAGE_BG, colorant"#AE3030"])

# Columns: set these to your table's column names
const YEAR    = "Year"                         # role: year
const ANOMALY = "Temperature anomaly (°C)"     # role: anomaly

# Data: replace this block with your own table, for example df = CSV.read("anomalies.csv", DataFrame)
Random.seed!(42)
n = 174
t = range(0.0, 1.0; length = n)
variability = 0.12 .* randn(n)
for idx in [22, 41, 63, 91, 141]
    variability[idx] -= 0.25
    idx + 1 <= n && (variability[idx + 1] -= 0.08)
end
df = DataFrame(
    YEAR => 1850 .+ (0:(n - 1)),
    ANOMALY => -0.50 .+ 1.20 .* t .^ 2.0 .+ variability,
)

# Plot: reads only df and the constants above
years = df[!, YEAR]
values = df[!, ANOMALY]
max_abs = maximum(abs, skipmissing(values))

fig = Figure(
    size            = (1600, 900),
    backgroundcolor = PAGE_BG,
)

ax = Axis(fig[1, 1]; backgroundcolor = PAGE_BG)
hidedecorations!(ax)
hidespines!(ax)

# One vertical stripe per year: an n x 1 heatmap, equal widths, no gaps
heatmap!(ax, 1:length(years), 1:1, reshape(coalesce.(values, NaN), length(years), 1);
    colormap   = IMPRINT_DIV,
    colorrange = (-max_abs, max_abs),
)
xlims!(ax, 0.5, length(years) + 0.5)
ylims!(ax, 0.5, 1.5)

Label(fig[2, 1], TITLE;
    fontsize  = 26,
    color     = INK,
    tellwidth = false,
    padding   = (0, 0, 10, 6),
)

rowsize!(fig.layout, 1, Relative(0.88))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
