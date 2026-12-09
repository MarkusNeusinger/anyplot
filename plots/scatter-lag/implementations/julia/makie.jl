# anyplot.ai
# scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-24

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for colored marks (theme-specific stops)
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Makie-distinctive: base theme for tick alignment and spine weight
const ANYPLOT_MAKIE_THEME = Theme(
    Axis = (
        xtickalign = 1,
        ytickalign = 1,
        spinewidth = 0.7,
    ),
)

# Columns: set these to your table's column names
const VALUE = "Value"          # role: value
const LAG_ORDER = "Lag order"  # role: lag

# Data: replace this block with your own series, for example df = CSV.read("series.csv", DataFrame)
Random.seed!(42)
n = 500
phi = 0.85
values = zeros(n)
values[1] = randn()
for i in 2:n
    values[i] = phi * values[i-1] + 0.5 * randn()
end
df = DataFrame(VALUE => values, LAG_ORDER => fill(1, n))

# Plot: reads only df and the constants above
lag = max(1, round(Int, first(skipmissing(df[!, LAG_ORDER]))))
series = df[!, VALUE]
count = length(series) - lag
pairs = DataFrame(
    x = series[1:count],
    y = series[1+lag:end],
    t = collect(1:count),
)
dropmissing!(pairs)
x = pairs.x
y = pairs.y
r_val = cor(x, y)
x_label = "y(t)"
y_label = "y(t + $lag)"

# Both axes show the same variable, so they share one range
lo = min(minimum(x), minimum(y)) - 0.3
hi = max(maximum(x), maximum(y)) + 0.3

with_theme(ANYPLOT_MAKIE_THEME) do
    fig = Figure(
        size            = (1600, 900),
        fontsize        = 14,
        backgroundcolor = PAGE_BG,
    )

    ax = Axis(
        fig[1, 1];
        title              = "scatter-lag · julia · makie · anyplot.ai",
        titlesize          = 24,
        titlecolor         = INK,
        xlabel             = x_label,
        ylabel             = y_label,
        xlabelsize         = 20,
        ylabelsize         = 20,
        xlabelcolor        = INK,
        ylabelcolor        = INK,
        xticklabelsize     = 16,
        yticklabelsize     = 16,
        xticklabelcolor    = INK_SOFT,
        yticklabelcolor    = INK_SOFT,
        xtickcolor         = INK_SOFT,
        ytickcolor         = INK_SOFT,
        backgroundcolor    = PAGE_BG,
        topspinevisible    = false,
        rightspinevisible  = false,
        leftspinecolor     = INK_SOFT,
        bottomspinecolor   = INK_SOFT,
        xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
        ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
        xminorgridvisible  = false,
        yminorgridvisible  = false,
        aspect             = nothing,
    )
    limits!(ax, lo, hi, lo, hi)

    # Diagonal reference line y = x
    lines!(ax, [lo, hi], [lo, hi];
        color     = INK_SOFT,
        linewidth = 1.5,
        linestyle = :dash,
    )

    # Scatter colored by observation index using the Imprint sequential ramp
    sc = scatter!(ax, x, y;
        color       = pairs.t,
        colormap    = ANYPLOT_SEQ_MARKS,
        markersize  = 9,
        alpha       = 0.72,
        strokewidth = 0,
    )

    # Colorbar labeling the temporal axis
    Colorbar(fig[1, 2], sc;
        label             = "Observation index",
        labelsize         = 20,
        labelcolor        = INK,
        tickcolor         = INK_SOFT,
        ticklabelcolor    = INK_SOFT,
        ticklabelsize     = 16,
        spinewidth        = 0,
        width             = 14,
        tellheight        = false,
    )

    # Correlation coefficient annotation in data coordinates, clear of the points
    text!(ax, "r = $(round(r_val; digits = 2))";
        position = (lo + 0.03 * (hi - lo), hi - 0.04 * (hi - lo)),
        align    = (:left, :top),
        fontsize = 20,
        color    = INK,
        font     = :bold,
    )

    # Save
    save("plot-$(THEME).png", fig; px_per_unit = 2)
end
