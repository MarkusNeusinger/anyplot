# anyplot.ai
# bode-basic: Bode Plot for Frequency Response
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-17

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

# Columns: set these to your table's column names
const FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
const MAGNITUDE = "Magnitude (dB)"  # role: magnitude_db
const PHASE     = "Phase (°)"       # role: phase_deg

# Data: replace this block with your own table, for example df = CSV.read("bode.csv", DataFrame)
# Open-loop transfer function H(s) = K / (s(τ₁s+1)(τ₂s+1)), a type-1 third-order system
K_gain = 10.0
τ₁     = 0.1    # primary lag, s
τ₂     = 0.01   # secondary lag, s

freq_hz = 10.0 .^ range(-2.0, 4.0; length = 600)
ω = 2π .* freq_hz  # rad/s
df = DataFrame(
    FREQUENCY => freq_hz,
    MAGNITUDE => 20.0 .* log10.(K_gain ./ (ω .* sqrt.(1.0 .+ (τ₁ .* ω) .^ 2) .* sqrt.(1.0 .+ (τ₂ .* ω) .^ 2))),
    PHASE     => -90.0 .- rad2deg.(atan.(τ₁ .* ω)) .- rad2deg.(atan.(τ₂ .* ω)),
)

# Plot: reads only df and the constants above
freq      = df[!, FREQUENCY]
magnitude = coalesce.(df[!, MAGNITUDE], NaN)
phase     = coalesce.(df[!, PHASE], NaN)

# Stability margins
pc_idx     = findfirst(phase .<= -180.0)
gc_idx     = findfirst(magnitude .<= 0.0)
gm_db      = isnothing(pc_idx) ? Inf : -magnitude[pc_idx]
pm_deg_val = isnothing(gc_idx) ? Inf : 180.0 + phase[gc_idx]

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
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xscale             = log10,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    xgridvisible       = true,
    ygridvisible       = true,
    xminorgridvisible  = true,
    yminorgridvisible  = false,
    xminorgridcolor    = RGBAf(INK.r, INK.g, INK.b, 0.07f0),
)

ax_mag = Axis(fig[2, 1]; axis_style...,
    ylabel             = MAGNITUDE,
    xticklabelsvisible = false,
)

ax_phase = Axis(fig[3, 1]; axis_style...,
    xlabel = FREQUENCY,
    ylabel = PHASE,
)

linkxaxes!(ax_mag, ax_phase)

# Magnitude panel
lines!(ax_mag, freq, magnitude; color = IMPRINT_PALETTE[1], linewidth = 2.5)
hlines!(ax_mag, [0.0]; color = INK_SOFT, linewidth = 1.2, linestyle = :dash)

# Phase panel
lines!(ax_phase, freq, phase; color = IMPRINT_PALETTE[1], linewidth = 2.5)
hlines!(ax_phase, [-180.0]; color = INK_SOFT, linewidth = 1.2, linestyle = :dash)

# Gain margin — phase crossover frequency (blue)
if !isnothing(pc_idx)
    vlines!(ax_mag,   [freq[pc_idx]]; color = IMPRINT_PALETTE[3], linewidth = 1.5, linestyle = :dot)
    vlines!(ax_phase, [freq[pc_idx]]; color = IMPRINT_PALETTE[3], linewidth = 1.5, linestyle = :dot)
    text!(ax_mag, freq[pc_idx] * 2.0, -magnitude[pc_idx] / 2.0;
        text     = "GM ≈ $(round(gm_db; digits = 1)) dB",
        color    = IMPRINT_PALETTE[3],
        fontsize = 16,
    )
end

# Phase margin — gain crossover frequency (matte red)
if !isnothing(gc_idx)
    vlines!(ax_mag,   [freq[gc_idx]]; color = IMPRINT_PALETTE[5], linewidth = 1.5, linestyle = :dot)
    vlines!(ax_phase, [freq[gc_idx]]; color = IMPRINT_PALETTE[5], linewidth = 1.5, linestyle = :dot)
    text!(ax_phase, freq[gc_idx] * 2.0, phase[gc_idx] + 20.0;
        text     = "PM ≈ $(round(pm_deg_val; digits = 1))°",
        color    = IMPRINT_PALETTE[5],
        fontsize = 16,
    )
end

save(joinpath(@__DIR__, "plot-$(THEME).png"), fig; px_per_unit = 2)
