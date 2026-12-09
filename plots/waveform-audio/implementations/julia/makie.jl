# anyplot.ai
# waveform-audio: Audio Waveform Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
const TIME      = "Time (seconds)"        # role: time
const AMPLITUDE = "Normalized Amplitude"  # role: amplitude

# Data: replace this block with your own table, for example df = CSV.read("signal.csv", DataFrame)
# Synthetic seismogram: noise floor, P-wave arrival at 5 s, S-wave at 10 s
Random.seed!(42)
sample_rate = 1000
duration    = 30.0
n_samples   = Int(sample_rate * duration)
t           = collect(range(0.0, duration, length = n_samples))

noise = 0.015 .* randn(n_samples)

p_start = Int(5.0 * sample_rate) + 1
p_end   = min(Int(8.0 * sample_rate), n_samples)
t_p     = collect(range(0.0, 3.0, length = p_end - p_start + 1))
p_wave  = zeros(n_samples)
p_wave[p_start:p_end] .= 0.3 .* sin.(2π .* 3.0 .* t_p) .* exp.(-0.6 .* t_p)

s_start = Int(10.0 * sample_rate) + 1
s_end   = min(Int(22.0 * sample_rate), n_samples)
t_s     = collect(range(0.0, 12.0, length = s_end - s_start + 1))
s_wave  = zeros(n_samples)
s_wave[s_start:s_end] .= 0.85 .* sin.(2π .* 1.5 .* t_s) .* exp.(-0.25 .* t_s)

df = DataFrame(TIME => t, AMPLITUDE => noise .+ p_wave .+ s_wave)

# Plot: reads only df and the constants above
time      = coalesce.(df[!, TIME], NaN)
amplitude = coalesce.(df[!, AMPLITUDE], NaN)
t_end     = maximum(skipmissing(df[!, TIME]))
y_limit   = max(1.0, maximum(abs, filter(!isnan, amplitude))) * 1.1

# Min/max envelope (about 100 ms windows) avoids aliasing artifacts in a dense waveform
window_size = max(1, div(length(amplitude), 300))
n_windows   = div(length(amplitude), window_size)
windows     = [(i - 1) * window_size + 1 : i * window_size for i in 1:n_windows]
t_env   = [mean(time[w]) for w in windows]
amp_min = [minimum(amplitude[w]) for w in windows]
amp_max = [maximum(amplitude[w]) for w in windows]

# Arrivals: first window whose peak-to-peak range leaves the noise floor (P) or comes close to the largest swing (S)
span        = amp_max .- amp_min
p_window    = something(findfirst(span .> 3 .* median(span)), 1)
s_window    = something(findfirst(span .> 0.8 .* maximum(span)), 1)
p_arrival   = time[windows[p_window][1]]
s_arrival   = time[windows[s_window][1]]
noise_floor = 2.0 * std(filter(!isnan, amplitude[1:max(windows[p_window][1] - 1, 2)]))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Earthquake Seismogram · waveform-audio · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TIME,
    ylabel             = AMPLITUDE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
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
    ygridvisible       = true,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yticks             = [-1.0, -0.5, 0.0, 0.5, 1.0],
)

xlims!(ax, 0.0, t_end)
ylims!(ax, -y_limit, y_limit)

# Subtle noise-floor shading behind waveform (±2σ of background noise)
band!(ax, [0.0, t_end], [-noise_floor, -noise_floor], [noise_floor, noise_floor];
    color = RGBAf(BRAND.r, BRAND.g, BRAND.b, 0.08))

# Waveform envelope fill — semi-transparent Imprint brand green with stroke outline
band!(ax, t_env, amp_min, amp_max; color = (BRAND, 0.72))
lines!(ax, t_env, amp_max; color = (BRAND, 0.55), linewidth = 0.8)
lines!(ax, t_env, amp_min; color = (BRAND, 0.55), linewidth = 0.8)

# Zero-amplitude reference line
hlines!(ax, [0.0]; color = INK_SOFT, linewidth = 1.2)

# P-wave and S-wave arrival annotations
vlines!(ax, [p_arrival, s_arrival]; color = RGBAf(INK.r, INK.g, INK.b, 0.35), linewidth = 1.0, linestyle = :dash)
text!(ax, p_arrival + 0.3, 0.86 * y_limit; text = "P-wave", fontsize = 13, color = INK_SOFT, align = (:left, :top))
text!(ax, s_arrival + 0.3, 0.86 * y_limit; text = "S-wave", fontsize = 13, color = INK_SOFT, align = (:left, :top))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
