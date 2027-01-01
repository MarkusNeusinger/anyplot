# anyplot.ai
# bode-basic: Bode Plot for Frequency Response
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
const PHASE_REF = -180.0  # phase reference line, degrees

# Columns: set these to your table's column names
const FREQ  = "Frequency (Hz)"  # role: frequency_hz
const MAG   = "Magnitude (dB)"  # role: magnitude_db
const PHASE = "Phase (°)"       # role: phase_deg

# Data: open-loop transfer function H(s) = K / (s(τ₁s+1)(τ₂s+1)), replace with your own table
const K_GAIN = 10.0
const TAU1   = 0.1    # primary lag, s
const TAU2   = 0.01   # secondary lag, s

freq_hz = 10.0 .^ range(-2.0, 4.0; length = 600)
ω = 2π .* freq_hz
df = DataFrame(
    FREQ => freq_hz,
    MAG => 20.0 .* log10.(K_GAIN ./ (ω .* sqrt.(1.0 .+ (TAU1 .* ω) .^ 2) .* sqrt.(1.0 .+ (TAU2 .* ω) .^ 2))),
    PHASE => -90.0 .- rad2deg.(atan.(TAU1 .* ω)) .- rad2deg.(atan.(TAU2 .* ω)),
)

# Plot: reads only df and the constants above
freq  = df[!, FREQ]
mag   = coalesce.(df[!, MAG], NaN)
phase = coalesce.(df[!, PHASE], NaN)

# Stability margins: each crossing is interpolated (in log-frequency) between the two samples around it
log_f  = log10.(freq)
pc_idx = findfirst(phase .<= PHASE_REF)
gc_idx = findfirst(mag .<= 0.0)
has_pc = !isnothing(pc_idx) && pc_idx > 1 && isfinite(phase[pc_idx - 1])
has_gc = !isnothing(gc_idx) && gc_idx > 1 && isfinite(mag[gc_idx - 1])
if has_pc
    t_pc   = (PHASE_REF - phase[pc_idx - 1]) / (phase[pc_idx] - phase[pc_idx - 1])
    f_pc   = 10.0^(log_f[pc_idx - 1] + t_pc * (log_f[pc_idx] - log_f[pc_idx - 1]))
    mag_pc = mag[pc_idx - 1] + t_pc * (mag[pc_idx] - mag[pc_idx - 1])
end
if has_gc
    t_gc     = (0.0 - mag[gc_idx - 1]) / (mag[gc_idx] - mag[gc_idx - 1])
    f_gc     = 10.0^(log_f[gc_idx - 1] + t_gc * (log_f[gc_idx] - log_f[gc_idx - 1]))
    phase_gc = phase[gc_idx - 1] + t_gc * (phase[gc_idx] - phase[gc_idx - 1])
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(fig[1, 1], "bode-basic · julia · makie · anyplot.ai";
    fontsize  = 20,
    color     = INK,
    tellwidth = false,
)

axis_style = (
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xscale            = log10,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    xminorgridvisible = true,
    yminorgridvisible = false,
    xminorgridcolor   = RGBAf(INK.r, INK.g, INK.b, 0.07f0),
)

# Tick positions derived from the data range
mag_ticks   = (floor(minimum(filter(isfinite, mag)) / 50) * 50):50:(ceil(maximum(filter(isfinite, mag)) / 50) * 50)
phase_ticks = (floor(minimum(filter(isfinite, phase)) / 45) * 45):45:(ceil(maximum(filter(isfinite, phase)) / 45) * 45)

ax_mag = Axis(fig[2, 1]; axis_style...,
    ylabel             = MAG,
    yticks             = mag_ticks,
    xticklabelsvisible = false,
)

ax_phase = Axis(fig[3, 1]; axis_style...,
    xlabel = FREQ,
    ylabel = PHASE,
    yticks = phase_ticks,
)

linkxaxes!(ax_mag, ax_phase)

# Response curves and reference lines
lines!(ax_mag, freq, mag; color = IMPRINT_PALETTE[1], linewidth = 2.5)
hlines!(ax_mag, [0.0]; color = INK_SOFT, linewidth = 1.2, linestyle = :dash)
lines!(ax_phase, freq, phase; color = IMPRINT_PALETTE[1], linewidth = 2.5)
hlines!(ax_phase, [PHASE_REF]; color = INK_SOFT, linewidth = 1.2, linestyle = :dash)

# Gain margin: at the phase crossover, from the magnitude curve up to 0 dB (blue)
if has_pc
    vlines!(ax_mag,   [f_pc]; color = IMPRINT_PALETTE[3], linewidth = 1.5, linestyle = :dot)
    vlines!(ax_phase, [f_pc]; color = IMPRINT_PALETTE[3], linewidth = 1.5, linestyle = :dot)
    lines!(ax_mag, [f_pc, f_pc], [mag_pc, 0.0]; color = IMPRINT_PALETTE[3], linewidth = 4)
    text!(ax_mag, f_pc * 1.25, mag_pc / 2;
        text     = "GM = $(round(-mag_pc; digits = 1)) dB",
        color    = INK,
        font     = :bold,
        fontsize = 18,
        align    = (:left, :center),
    )
end

# Phase margin: at the gain crossover, from the phase curve down to -180° (red)
if has_gc
    vlines!(ax_mag,   [f_gc]; color = IMPRINT_PALETTE[5], linewidth = 1.5, linestyle = :dot)
    vlines!(ax_phase, [f_gc]; color = IMPRINT_PALETTE[5], linewidth = 1.5, linestyle = :dot)
    lines!(ax_phase, [f_gc, f_gc], [phase_gc, PHASE_REF]; color = IMPRINT_PALETTE[5], linewidth = 4)
    text!(ax_phase, f_gc / 1.25, (phase_gc + PHASE_REF) / 2;
        text     = "PM = $(round(phase_gc - PHASE_REF; digits = 1))°",
        color    = INK,
        font     = :bold,
        fontsize = 18,
        align    = (:right, :center),
    )
end

rowgap!(fig.layout, 1, 10)

save(joinpath(@__DIR__, "plot-$(THEME).png"), fig; px_per_unit = 2)
