# anyplot.ai
# eye-diagram-basic: Signal Integrity Eye Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Printf
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const TIME    = "Time (UI)"      # role: time
const VOLTAGE = "Voltage (V)"    # role: voltage
const TRACE   = "Trace"          # role: trace_id

# Data: replace this block with your own table, for example df = CSV.read("eye.csv", DataFrame)
Random.seed!(42)
n_traces       = 500    # overlaid NRZ bit periods (spec: 200-500)
samples_per_ui = 150    # time samples per unit interval
t_base = collect(range(0.0, 2.0, length = 2 * samples_per_ui))
all_t = Float64[]
all_v = Float64[]
all_id = Int[]
for trace_idx in 1:n_traces
    # 4 random NRZ bits: [pre-window, bit0, bit1, post-window]
    bits = rand(Bool, 4)
    v = fill(Float64(bits[1]), length(t_base))
    # Bandwidth-limited sigmoid transitions at t = 0, 1, 2 UI with 3 % UI jitter
    for b in 2:4
        if bits[b] != bits[b - 1]
            delta = Float64(bits[b]) - Float64(bits[b - 1])
            t_trans = Float64(b - 2) + randn() * 0.03
            @. v += delta / (1.0 + exp(-25.0 * (t_base - t_trans)))
        end
    end
    v .+= randn(length(t_base)) .* 0.05   # additive Gaussian noise, 5 % of amplitude
    append!(all_t, t_base)
    append!(all_v, v)
    append!(all_id, fill(trace_idx, length(t_base)))
end
df = DataFrame(TIME => all_t, VOLTAGE => all_v, TRACE => all_id)

# Plot: reads only df and the constants above
rows = dropmissing(df, [TIME, VOLTAGE])
t = rows[!, TIME]
v = rows[!, VOLTAGE]

# 2D density histogram; empty cells become NaN and show the page
n_bins_t, n_bins_v = 300, 200
t_lo, t_hi = extrema(t)
v_span = maximum(v) - minimum(v)
v_lo = minimum(v) - 0.03 * v_span
v_hi = maximum(v) + 0.03 * v_span
t_step = (t_hi - t_lo) / n_bins_t
v_step = (v_hi - v_lo) / n_bins_v
density = zeros(Int, n_bins_t, n_bins_v)
for i in eachindex(t)
    ti = clamp(floor(Int, (t[i] - t_lo) / t_step) + 1, 1, n_bins_t)
    vi = clamp(floor(Int, (v[i] - v_lo) / v_step) + 1, 1, n_bins_v)
    density[ti, vi] += 1
end
density_log = [c > 0 ? log10(Float64(c)) : NaN for c in density]
max_count = maximum(density)
count_ticks = sort([m * 10 ^ k for k in 0:ceil(Int, log10(max_count)) for m in (1, 2, 5) if m * 10 ^ k <= max_count])
t_centers = range(t_lo + t_step / 2, t_hi - t_step / 2, length = n_bins_t)
v_centers = range(v_lo + v_step / 2, v_hi - v_step / 2, length = n_bins_v)

# Eye measurements from the traces: signal levels at the eye centers,
# and the time span between the crossings at mid-level
ui = (t_hi - t_lo) / 2
phase = mod.(t .- t_lo, ui) ./ ui
v_mid = (quantile(v, 0.05) + quantile(v, 0.95)) / 2
amp = quantile(v, 0.95) - quantile(v, 0.05)
level_hi = v[(v .> v_mid) .& (abs.(phase .- 0.5) .< 0.05)]
level_lo = v[(v .< v_mid) .& (abs.(phase .- 0.5) .< 0.05)]
eye_top = mean(level_hi) - 3 * std(level_hi)
eye_bottom = mean(level_lo) + 3 * std(level_lo)
near_mid = abs.(v .- v_mid) .< 0.15 * amp
eye_left = t_lo + ui * quantile(phase[near_mid .& (phase .< 0.5)], 0.99)
eye_right = t_lo + ui * quantile(phase[near_mid .& (phase .> 0.5)], 0.01)
eye_x = (t_lo + t_hi) / 4
eye_mid = (eye_top + eye_bottom) / 2

title_str  = "eye-diagram-basic · julia · makie · anyplot.ai"
title_size = max(16, round(Int, 20 * 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_size,
    titlecolor        = INK,
    xlabel            = TIME,
    ylabel            = VOLTAGE,
    xlabelsize        = 20,
    ylabelsize        = 20,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 17,
    yticklabelsize    = 17,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
    xticks            = 0.0:0.5:2.0,
    yticks            = 0.0:0.5:1.0,
)

hm = heatmap!(ax, t_centers, v_centers, density_log;
    colormap  = ANYPLOT_SEQ_FIELDS,
    nan_color = PAGE_BG,
)

# Eye height and eye width measurements, drawn as brackets inside the left eye
bracket = RGBAf(INK.r, INK.g, INK.b, 0.9)
lines!(ax, [eye_x, eye_x], [eye_bottom, eye_top]; color = bracket, linewidth = 2.5)
lines!(ax, [eye_x - 0.03, eye_x + 0.03], [eye_bottom, eye_bottom]; color = bracket, linewidth = 2.5)
lines!(ax, [eye_x - 0.03, eye_x + 0.03], [eye_top, eye_top]; color = bracket, linewidth = 2.5)
lines!(ax, [eye_left, eye_right], [eye_mid, eye_mid]; color = bracket, linewidth = 2.5)
lines!(ax, [eye_left, eye_left], [eye_mid - 0.03 * amp, eye_mid + 0.03 * amp]; color = bracket, linewidth = 2.5)
lines!(ax, [eye_right, eye_right], [eye_mid - 0.03 * amp, eye_mid + 0.03 * amp]; color = bracket, linewidth = 2.5)
text!(ax, eye_x + 0.04, eye_mid + 0.12;
    text = "Eye height: $(@sprintf("%.2f", eye_top - eye_bottom)) V",
    color = INK, fontsize = 18, align = (:left, :bottom))
text!(ax, eye_x + 0.04, eye_mid - 0.05;
    text = "Eye width: $(@sprintf("%.2f", (eye_right - eye_left) / ui)) UI",
    color = INK, fontsize = 18, align = (:left, :top))

Colorbar(fig[1, 2], hm;
    label          = "Samples per bin (log scale)",
    ticks          = (log10.(count_ticks), string.(count_ticks)),
    labelsize      = 20,
    ticklabelsize  = 17,
    labelcolor     = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    width          = 22,
)

xlims!(ax, t_lo, t_hi)
ylims!(ax, v_lo, v_hi)
colsize!(fig.layout, 1, Relative(0.90))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
