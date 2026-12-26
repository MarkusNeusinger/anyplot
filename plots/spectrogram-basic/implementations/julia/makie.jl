# anyplot.ai
# spectrogram-basic: Spectrogram Time-Frequency Heatmap
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const TIME   = "Time (s)"         # role: sample_rate
const SIGNAL = "Vibration (g)"    # role: signal

# Data: replace this block with your own table, for example df = CSV.read("vibration.csv", DataFrame)
# Simulated gearbox vibration: shaft speed-up (chirp) plus a brief bearing-fault burst.
Random.seed!(42)
sample_rate = 2000.0
duration = 5.0
n_samples = round(Int, sample_rate * duration)
t = (0:(n_samples - 1)) ./ sample_rate
shaft_phase = 2π .* (60.0 .* t .+ (340.0 - 60.0) / (2 * duration) .* t .^ 2)
fault_envelope = exp.(-((t .- 3.0) .^ 2) ./ (2 * 0.15^2))
df = DataFrame(
    TIME => t,
    SIGNAL => sin.(shaft_phase) .+ 1.2 .* fault_envelope .* sin.(2π .* 620.0 .* t) .+ 0.05 .* randn(n_samples),
)

# Plot: reads only df and the constants above
signal = coalesce.(df[!, SIGNAL], 0.0)
fs = 1 / (df[2, TIME] - df[1, TIME])
n_samples = length(signal)

# Short-time Fourier transform (manual DFT: no FFT package in this environment)
nfft = 256
hopsize = 32
half = nfft ÷ 2
hann_window = 0.5 .* (1 .- cos.(2π .* (0:(nfft - 1)) ./ (nfft - 1)))
n_frames = (n_samples - nfft) ÷ hopsize + 1
sample_idx = 0:(nfft - 1)

freqs = (0:half) .* (fs / nfft)
times = ((0:(n_frames - 1)) .* hopsize .+ nfft / 2) ./ fs
power = zeros(half + 1, n_frames)

for frame in 1:n_frames
    frame_start = (frame - 1) * hopsize + 1
    windowed = signal[frame_start:(frame_start + nfft - 1)] .* hann_window
    for k in 0:half
        angle = -2π .* k .* sample_idx ./ nfft
        re = sum(windowed .* cos.(angle))
        im = sum(windowed .* sin.(angle))
        power[k + 1, frame] = re^2 + im^2
    end
end

power_db = 10 .* log10.(power .+ 1e-12)
power_db .-= maximum(power_db)
power_db = clamp.(power_db, -50.0, 0.0)

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "spectrogram-basic · julia · makie · anyplot.ai",
    titlesize = 24,
    titlecolor = INK,
    subtitle = "Simulated gearbox vibration: the shaft speeds up, with a brief fault burst",
    subtitlesize = 18,
    subtitlecolor = INK_SOFT,
    xlabel = TIME,
    xticks = LinearTicks(10),
    yticks = LinearTicks(11),
    ylabel = "Frequency (Hz)",
    xlabelsize = 18,
    ylabelsize = 18,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 15,
    yticklabelsize = 15,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridvisible = false,
)

hm = heatmap!(ax, times, freqs, power_db'; colormap = ANYPLOT_SEQ_FIELDS, colorrange = (-50.0, 0.0))

Colorbar(
    fig[1, 2],
    hm;
    label = "Power (dB re peak)",
    labelcolor = INK,
    labelsize = 18,
    ticks = -50:10:0,
    ticklabelsize = 15,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
