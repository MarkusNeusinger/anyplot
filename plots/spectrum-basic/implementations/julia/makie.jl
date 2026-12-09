# anyplot.ai
# spectrum-basic: Frequency Spectrum Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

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
const FREQUENCY = "Frequency (Hz)"      # role: frequency
const AMPLITUDE = "Amplitude (dB)"      # role: amplitude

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

# Discrete Fourier transform (positive-frequency half), vectorized as a
# matrix-vector product since FFTW is not available in this runtime.
bin_index = collect(0:(n_samples ÷ 2))
sample_index = collect(0:(n_samples - 1))
angle_matrix = (-2π / n_samples) .* (bin_index * sample_index')
spectrum = sqrt.((cos.(angle_matrix) * signal) .^ 2 .+ (sin.(angle_matrix) * signal) .^ 2) ./ n_samples

df = DataFrame(
    FREQUENCY => bin_index .* (sample_rate / n_samples),
    AMPLITUDE => 20 .* log10.(spectrum .+ 1e-6),
)
# Skip the DC bin, which has no place on a log axis
df = df[df[!, FREQUENCY] .>= 1.0, :]

# Plot: reads only df and the constants above
freq = df[!, FREQUENCY]
amp_db = df[!, AMPLITUDE]

# The three dominant peaks: highest bins that are not skirts of a higher one
# (at least ~17 % apart in frequency), so each annotation sits on the curve.
ranked = sortperm(coalesce.(amp_db, -Inf); rev = true)
peak_indices = Int[]
for i in ranked
    length(peak_indices) == 3 && break
    all(j -> abs(log10(freq[i] / freq[j])) > 0.07, peak_indices) && push!(peak_indices, i)
end
sort!(peak_indices)
peak_names = ["shaft", "gear mesh", "bearing fault"]
peak_freqs = freq[peak_indices]
peak_amps = amp_db[peak_indices]
peak_labels = ["$(round(Int, f)) Hz · $name" for (f, name) in zip(peak_freqs, peak_names)]

# Round 20 dB ticks across the whole data range, with headroom for the top label
db_low = floor(minimum(skipmissing(amp_db)) / 20) * 20
db_high = ceil(maximum(skipmissing(amp_db)) / 20) * 20
db_span = db_high - db_low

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
    yticks = db_low:20:db_high,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible = false,
    yminorgridvisible = false,
)

ylims!(ax, db_low, db_high + 0.1 * db_span)

lines!(ax, freq, coalesce.(amp_db, NaN); color = IMPRINT_PALETTE[1], linewidth = 2.5)

# Highlight the three dominant harmonics with markers + labels, giving the
# viewer a guided read of the shaft/gear-mesh/bearing-fault components.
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

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
