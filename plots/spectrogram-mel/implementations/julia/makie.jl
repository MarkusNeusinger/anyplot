# anyplot.ai
# spectrogram-mel: Mel-Spectrogram for Audio Analysis
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-03

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette (kept whole; this plot colors cells with the continuous ramp below)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Imprint sequential ramp for fields (colored cells that fill the plot)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants: properties of a mel-spectrogram, true for any audio
const N_FFT    = 2048    # analysis window length in samples
const HOP      = 512     # samples between frames
const MEL_FMIN = 20.0    # lowest mel band edge in Hz
const DB_RANGE = 80.0    # dynamic range shown below the peak, in dB
const HZ_TICKS = [50, 100, 200, 500, 1000, 2000, 4000, 8000]

hz_to_mel(hz) = 2595.0 * log10(1.0 + hz / 700.0)
mel_to_hz(mel) = 700.0 * (10.0^(mel / 2595.0) - 1.0)

# Columns: set these to your table's column names
const AUDIO_SIGNAL = "Audio signal (amplitude)"  # role: audio_signal
const SAMPLE_RATE  = "Sample rate (Hz)"          # role: sample_rate
const N_MELS       = "Mel bands"                 # role: n_mels

# Data: replace this block with your own table, for example df = CSV.read("audio.csv", DataFrame)
Random.seed!(42)
sr_sample    = 22050
duration     = 4.0
n_samples    = round(Int, duration * sr_sample)
t_audio      = (0:n_samples-1) ./ sr_sample
wave         = zeros(n_samples)
# C major scale up and back down: C4 D4 E4 G4 A4 G4 E4 C4
note_freqs   = [261.63, 293.66, 329.63, 392.00, 440.00, 392.00, 329.63, 261.63]
note_dur     = duration / length(note_freqs)
for (ni, f0) in enumerate(note_freqs)
    t_start = (ni - 1) * note_dur
    for h in 1:14                      # overtone series
        f = f0 * h
        f >= sr_sample / 2 && break
        for i in findall(t -> t_start <= t < t_start + note_dur, t_audio)
            rel = (t_audio[i] - t_start) / note_dur
            # ADSR envelope: fast attack, slight decay, sustain, release
            env = rel < 0.06 ? rel / 0.06 :
                  rel < 0.18 ? 1.0 - 0.2 * (rel - 0.06) / 0.12 :
                  rel < 0.85 ? 0.8 :
                  0.8 * (1.0 - (rel - 0.85) / 0.15)
            wave[i] += env * sin(2pi * f * t_audio[i]) / h^2
        end
    end
end
wave .+= 0.0005 .* randn(n_samples)    # faint noise floor
df = DataFrame(
    AUDIO_SIGNAL => wave,
    SAMPLE_RATE  => fill(sr_sample, n_samples),
    N_MELS       => fill(128, n_samples),
)

# Plot: reads only df and the constants above
signal = Float64.(coalesce.(df[!, AUDIO_SIGNAL], 0.0))
sr     = Float64(first(skipmissing(df[!, SAMPLE_RATE])))
n_mels = Int(first(skipmissing(df[!, N_MELS])))

# Short-time Fourier transform: Hann window, DFT as a matrix product
n_frames = 1 + (length(signal) - N_FFT) ÷ HOP
window   = [0.5 - 0.5 * cos(2pi * (k - 1) / N_FFT) for k in 1:N_FFT]
frames   = [signal[(j - 1) * HOP + k] * window[k] for j in 1:n_frames, k in 1:N_FFT]
n_bins   = N_FFT ÷ 2 + 1
phase    = [2pi * (k - 1) * (b - 1) / N_FFT for k in 1:N_FFT, b in 1:n_bins]
power    = (frames * cos.(phase)) .^ 2 .+ (frames * sin.(phase)) .^ 2   # (n_frames, n_bins)

# Triangular mel filterbank, edges evenly spaced on the mel scale
mel_min   = hz_to_mel(MEL_FMIN)
mel_max   = hz_to_mel(sr / 2)
edges_hz  = mel_to_hz.(range(mel_min, mel_max, length = n_mels + 2))
bin_hz    = [(b - 1) * sr / N_FFT for b in 1:n_bins]
mel_freqs = edges_hz[2:end-1]
fbank     = zeros(n_bins, n_mels)
for m in 1:n_mels
    lo, mid, hi = edges_hz[m], edges_hz[m + 1], edges_hz[m + 2]
    for b in 1:n_bins
        w = bin_hz[b] <= mid ? (bin_hz[b] - lo) / (mid - lo) : (hi - bin_hz[b]) / (hi - mid)
        fbank[b, m] = max(w, 0.0)
    end
end
mel_power = power * fbank                                       # (n_frames, n_mels)

# Decibel scale, peak at 0 dB, floor at -DB_RANGE
mel_db = 10 .* log10.(mel_power .+ 1e-12)
mel_db = clamp.(mel_db .- maximum(mel_db), -DB_RANGE, 0.0)
frame_times = [((j - 1) * HOP + N_FFT / 2) / sr for j in 1:n_frames]

fig = Figure(
    size            = (1600, 900),
    figure_padding  = (10, 10, 10, 25),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "C Major Scale · spectrogram-mel · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = "Time (s)",
    xlabelsize        = 14,
    xlabelcolor       = INK,
    ylabel            = "Frequency (Hz, mel scale)",
    ylabelsize        = 14,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
)

hm = heatmap!(ax, frame_times, 1:n_mels, mel_db;
    colormap   = ANYPLOT_SEQ_FIELDS,
    colorrange = (-DB_RANGE, 0.0),
)

# Hz labels at landmarks that lie inside the mel range
shown    = [hz for hz in HZ_TICKS if mel_freqs[1] <= hz <= mel_freqs[end]]
tick_idx = Float64[argmin(abs.(mel_freqs .- hz)) for hz in shown]
tick_lbl = [hz >= 1000 ? "$(hz ÷ 1000)k" : "$hz" for hz in shown]
ax.yticks = (tick_idx, tick_lbl)

Colorbar(fig[1, 2], hm;
    label          = "Power (dB)",
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    width          = 28,
    ticks          = WilkinsonTicks(6),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
