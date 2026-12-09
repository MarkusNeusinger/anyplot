# anyplot.ai
# spectrum-basic: Frequency Spectrum Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FREQUENCY = "Frequency (Hz)"   # role: frequency
const AMPLITUDE = "Amplitude (dB)"   # role: amplitude

# Data: replace this block with your own table, for example df = CSV.read("spectrum.csv", DataFrame)
# Synthetic vibration signal from a rotating machine: shaft rotation (42 Hz),
# a gear-mesh harmonic (126 Hz), a bearing-fault tone (310 Hz), plus noise.
Random.seed!(42)
sample_rate = 2048.0
n_samples = 2048
t = (0:(n_samples - 1)) ./ sample_rate
signal = 1.0 .* sin.(2π * 42.0 .* t) .+
         0.5 .* sin.(2π * 126.0 .* t) .+
         0.25 .* sin.(2π * 310.0 .* t) .+
         0.05 .* randn(n_samples)

# Discrete Fourier transform (positive-frequency half), as a matrix-vector
# product since FFTW is not available in this runtime.
bin_index = collect(0:(n_samples ÷ 2))
angle_matrix = (-2π / n_samples) .* (bin_index * collect(0:(n_samples - 1))')
spectrum = sqrt.((cos.(angle_matrix) * signal) .^ 2 .+ (sin.(angle_matrix) * signal) .^ 2) ./ n_samples

# Skip the DC bin so the frequency axis can be logarithmic
keep = bin_index .>= 1
df = DataFrame(
    FREQUENCY => bin_index[keep] .* (sample_rate / n_samples),
    AMPLITUDE => 20 .* log10.(spectrum[keep] .+ 1e-6),
)

# Plot: reads only df and the constants above
freq = df[!, FREQUENCY]
amp = coalesce.(df[!, AMPLITUDE], NaN)

# Dominant components: the strongest bins, each at least 20 % apart in frequency
ranked = sortperm(coalesce.(df[!, AMPLITUDE], -Inf); rev = true)
peak_indices = Int[]
for i in ranked
    length(peak_indices) == 3 && break
    if all(j -> abs(log(freq[i] / freq[j])) > log(1.2), peak_indices)
        push!(peak_indices, i)
    end
end
peak_freqs = freq[peak_indices]
peak_amps = amp[peak_indices]
peak_labels = ["$(round(Int, f)) Hz" for f in peak_freqs]

title_str = "spectrum-basic · julia · makie · anyplot.ai"

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = title_str,
    titlesize = 20,
    titlecolor = INK,
    xlabel = FREQUENCY,
    ylabel = AMPLITUDE,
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
    xscale = log10,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible = false,
    xminorgridvisible = false,
    yminorgridvisible = false,
)

lines!(ax, freq, amp; color = IMPRINT_PALETTE[1], linewidth = 2.5)

# Highlight the dominant components with markers and frequency labels
scatter!(
    ax, peak_freqs, peak_amps;
    color = IMPRINT_PALETTE[1], markersize = 14,
    strokewidth = 2, strokecolor = PAGE_BG,
)
text!(
    ax, peak_freqs, peak_amps;
    text = peak_labels, color = INK, fontsize = 13,
    align = (:center, :bottom), offset = (0, 10),
)

# Headroom above the highest peak keeps its label inside the axes
finite_amp = filter(isfinite, amp)
ylims!(ax, minimum(finite_amp) - 0.03 * (maximum(finite_amp) - minimum(finite_amp)),
       maximum(finite_amp) + 0.1 * (maximum(finite_amp) - minimum(finite_amp)))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
