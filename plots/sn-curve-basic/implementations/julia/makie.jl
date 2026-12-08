# anyplot.ai
# sn-curve-basic: S-N Curve (Wöhler Curve)
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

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

# Constants: structural-steel material properties (MPa) and the region split
const ULTIMATE_STRENGTH = 600.0
const YIELD_STRENGTH = 450.0
const ENDURANCE_LIMIT = 250.0
const LOW_CYCLE_BOUNDARY = 1.0e3   # conventional low-cycle / high-cycle split
const STRESS_TICKS = [200, 250, 300, 400, 500, 600, 700]

# Columns: set these to your table's column names
const CYCLES = "Cycles to Failure, N"       # role: cycles
const STRESS = "Stress Amplitude (MPa)"     # role: stress

# Data: replace this block with your own table, for example df = CSV.read("fatigue.csv", DataFrame)
Random.seed!(42)
stress_levels = [550.0, 500.0, 450.0, 400.0, 350.0, 300.0, 275.0, 260.0]
specimens_per_level = 4
sigma_f_prime = 900.0   # Basquin fatigue strength coefficient (MPa)
basquin_b = -0.09       # Basquin fatigue strength exponent
stress_col = Float64[]
cycles_col = Float64[]
for s in stress_levels
    mean_n = 0.5 * (s / sigma_f_prime)^(1 / basquin_b)
    for _ in 1:specimens_per_level
        push!(stress_col, s)
        push!(cycles_col, mean_n * 10^(0.09 * randn()))
    end
end
df = DataFrame(CYCLES => cycles_col, STRESS => stress_col)

# Plot: reads only df and the constants above
rows = dropmissing(df, [CYCLES, STRESS])
cycles = rows[!, CYCLES]
stress = rows[!, STRESS]

# Basquin power-law fit (least squares in log-log space)
log_n = log10.(cycles)
log_s = log10.(stress)
slope = sum((log_n .- mean(log_n)) .* (log_s .- mean(log_s))) / sum((log_n .- mean(log_n)) .^ 2)
intercept = mean(log_s) - slope * mean(log_n)

# Axis limits from the data and the reference lines
fit_crossing = exp10((log10(ENDURANCE_LIMIT) - intercept) / slope)
xlim_lo = minimum(cycles) / 2
xlim_hi = max(maximum(cycles), fit_crossing) * 1.9
ylim_lo = min(minimum(stress), ENDURANCE_LIMIT) * 0.8
ylim_hi = max(maximum(stress), ULTIMATE_STRENGTH) * 7 / 6

fit_cycles = exp10.(range(log10(xlim_lo), log10(xlim_hi); length = 200))
fit_stress = exp10.(intercept .+ slope .* log10.(fit_cycles))

# High-cycle / infinite-life split where the Basquin fit meets the endurance limit
infinite_life_boundary = clamp(fit_crossing, LOW_CYCLE_BOUNDARY * 1.5, xlim_hi * 0.98)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "sn-curve-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = CYCLES,
    ylabel            = STRESS,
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
    xscale            = log10,
    yscale            = log10,
    yticks            = STRESS_TICKS,
    ytickformat       = ys -> string.(round.(Int, ys)),
    backgroundcolor   = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

xlims!(ax, xlim_lo, xlim_hi)
ylims!(ax, ylim_lo, ylim_hi)

# Fatigue regions: dotted separators with a plain label per region
vlines!(ax, [LOW_CYCLE_BOUNDARY, infinite_life_boundary];
        color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.4),
        linestyle = :dot, linewidth = 1.5)

region_label_y = ylim_lo * 1.035
mid_low  = exp10(0.5 * (log10(xlim_lo) + log10(LOW_CYCLE_BOUNDARY)))
mid_high = exp10(0.5 * (log10(LOW_CYCLE_BOUNDARY) + log10(infinite_life_boundary)))
mid_inf  = exp10(0.5 * (log10(infinite_life_boundary) + log10(xlim_hi)))
text!(ax, mid_low, region_label_y; text = "Low-Cycle", fontsize = 13,
      color = INK_SOFT, align = (:center, :bottom))
text!(ax, mid_high, region_label_y; text = "High-Cycle", fontsize = 13,
      color = INK_SOFT, align = (:center, :bottom))
text!(ax, mid_inf, region_label_y; text = "Infinite Life", fontsize = 13,
      color = INK_SOFT, align = (:center, :bottom))

hlines!(ax, [ULTIMATE_STRENGTH]; color = IMPRINT_PALETTE[2], linestyle = :dash,
        linewidth = 3, label = "Ultimate Strength")
hlines!(ax, [YIELD_STRENGTH]; color = IMPRINT_PALETTE[3], linestyle = :dash,
        linewidth = 3, label = "Yield Strength")
hlines!(ax, [ENDURANCE_LIMIT]; color = IMPRINT_PALETTE[4], linestyle = :dash,
        linewidth = 3, label = "Endurance Limit")

lines!(ax, fit_cycles, fit_stress; color = INK_SOFT, linewidth = 3,
       label = "Basquin fit")

scatter!(ax, cycles, stress; color = IMPRINT_PALETTE[1], markersize = 16,
         strokewidth = 1.5, strokecolor = PAGE_BG, label = "Test specimens")

axislegend(ax; position = :rt, labelcolor = INK_SOFT, framevisible = false,
           labelsize = 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
