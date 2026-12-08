# anyplot.ai
# line-styled: Styled Line Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const HOUR = "Time (hours)"            # role: x
const P50 = "p50"                      # role: y_
const P90 = "p90"                      # role: y_
const P99 = "p99"                      # role: y_
const P999 = "p99.9"                   # role: y_

# Data: replace this block with your own table, for example df = CSV.read("latency.csv", DataFrame)
Random.seed!(42)
hours = 0:167  # 7 days x 24h
daily_cycle = sin.(2π .* mod.(hours, 24) ./ 24 .- π / 2)  # peaks around midday
df = DataFrame(
    HOUR => collect(hours),
    P50 => 80.0 .+ 15.0 .* daily_cycle .+ randn(length(hours)) .* 4.0,
    P90 => 180.0 .+ 35.0 .* daily_cycle .+ randn(length(hours)) .* 8.0,
    P99 => 320.0 .+ 60.0 .* daily_cycle .+ randn(length(hours)) .* 15.0,
    P999 => 480.0 .+ 90.0 .* daily_cycle .+ randn(length(hours)) .* 25.0,
)

# Plot: reads only df and the constants above
series = names(df)[2:end]
styles = [:solid, :dash, :dot, :dashdot]
tail_ratio = round(Int, mean(skipmissing(df[!, series[end]])) / mean(skipmissing(df[!, series[1]])))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "API Latency Percentiles · line-styled · julia · makie · anyplot.ai",
    titlesize          = 28,
    titlecolor         = INK,
    subtitle           = "$(series[end]) tail latency runs ~$(tail_ratio)× the $(series[1]) baseline",
    subtitlesize       = 20,
    subtitlecolor      = INK_SOFT,
    xlabel             = HOUR,
    ylabel             = "Response Time (ms)",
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
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks             = 0:24:maximum(skipmissing(df[!, HOUR])),
)

# Shade the spread between the two most extreme percentiles
band!(ax, Float64.(df[!, HOUR]), Float64.(coalesce.(df[!, series[end-1]], NaN)), Float64.(coalesce.(df[!, series[end]], NaN));
      color = (IMPRINT_PALETTE[4], 0.12))

for (i, name) in enumerate(series)
    lines!(ax, df[!, HOUR], coalesce.(df[!, name], NaN);
           color = IMPRINT_PALETTE[i], linestyle = styles[i], linewidth = 3.5, label = name)
end

Legend(fig[1, 2], ax; labelcolor = INK_SOFT, labelsize = 18, framevisible = false,
       patchsize = (70, 20), valign = :top, backgroundcolor = PAGE_BG)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
