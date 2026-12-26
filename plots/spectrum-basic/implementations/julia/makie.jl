# anyplot.ai
# spectrum-basic: Frequency Spectrum Plot
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 83/100 | Updated: 2026-12-26

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FREQUENCY = "Frequency (mHz)"                      # role: frequency
const POWER = "Velocity power density ((m/s)²/Hz)"       # role: amplitude

# Data: replace this block with your own table, for example df = CSV.read("spectrum.csv", DataFrame)
# Invented record of the Sun's five-minute oscillation: a comb of sharp
# p-mode lines spaced 0.068 mHz apart under a hump centered at 3.1 mHz,
# over a low noise floor.
Random.seed!(42)
n_bins = 1751
freq_mhz = 1.5 .+ 0.002 .* (0:(n_bins - 1))
line_spacing = 0.068
hump_center = 3.1
hump_width = 0.45
line_width = 0.003

envelope = 5050.0 .* exp.(-0.5 .* ((freq_mhz .- hump_center) ./ hump_width) .^ 2)
offset_from_line = mod.(freq_mhz .- hump_center .+ line_spacing / 2, line_spacing) .- line_spacing / 2
comb = envelope .* exp.(-0.5 .* (offset_from_line ./ line_width) .^ 2)
floor_level = min.(-10.0 .* log.(rand(n_bins)) .+ 3.0, 45.0)

df = DataFrame(
    FREQUENCY => collect(freq_mhz),
    POWER => comb .+ floor_level,
)

# Plot: reads only df and the constants above
freq = df[!, FREQUENCY]
power = df[!, POWER]

# The highest line carries the only marker and label
top = argmax(coalesce.(power, -Inf))
top_label = "$(rpad(round(freq[top]; digits = 2), 4, '0')) mHz"
p_max = maximum(skipmissing(power))

title_str = "Five-Minute Oscillation of the Sun · spectrum-basic · julia · makie · anyplot.ai"

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = title_str,
    titlesize = 17,
    titlecolor = INK,
    xlabel = FREQUENCY,
    ylabel = POWER,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    xticks = LinearTicks(8),
    yticks = LinearTicks(6),
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible = false,
    yminorgridvisible = false,
)

xlims!(ax, minimum(skipmissing(freq)), maximum(skipmissing(freq)))
ylims!(ax, 0, p_max * 1.1)

lines!(ax, freq, coalesce.(power, NaN); color = IMPRINT_PALETTE[1], linewidth = 1.5)

scatter!(
    ax, [freq[top]], [power[top]];
    color = IMPRINT_PALETTE[1], markersize = 14,
    strokewidth = 2, strokecolor = PAGE_BG,
)
text!(
    ax, [freq[top]], [power[top]];
    text = [top_label], color = INK, fontsize = 13,
    align = (:center, :bottom), offset = (0, 10),
)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
