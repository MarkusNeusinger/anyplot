# anyplot.ai
# spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-03

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const PEAK_LABELS = [   # (ppm, label) of the signals to annotate
    (1.18, "1.18 ppm\nCH₃ (t)"),
    (2.61, "2.61 ppm\nOH (s)"),
    (3.69, "3.69 ppm\nCH₂ (q)"),
]
const TMS_PPM = 0.0

# Columns: set these to your table's column names
const CHEMICAL_SHIFT = "Chemical Shift (ppm)"   # role: chemical_shift
const INTENSITY      = "Intensity (a.u.)"       # role: intensity

# Data: synthetic 1H NMR spectrum of ethanol (CH3CH2OH) at 300 MHz; replace with your own table, for example df = CSV.read("spectrum.csv", DataFrame)
Random.seed!(42)
lorentz(x, x0, w, h) = h * (w / 2)^2 / ((x - x0)^2 + (w / 2)^2)

ppm_vals = collect(range(-0.5, 5.5, length = 5000))
J  = 7.0 / 300.0   # coupling constant in ppm at 300 MHz
pw = 0.008         # Lorentzian width of the sharp peaks (ppm)

signal = lorentz.(ppm_vals, TMS_PPM, 0.006, 0.25)                # TMS singlet
signal .+= lorentz.(ppm_vals, 1.18 - J, pw, 1.0)                 # CH3 triplet, 1:2:1
signal .+= lorentz.(ppm_vals, 1.18,     pw, 2.0)
signal .+= lorentz.(ppm_vals, 1.18 + J, pw, 1.0)
signal .+= lorentz.(ppm_vals, 2.61, 0.018, 1.5)                  # OH singlet, broadened by exchange
signal .+= lorentz.(ppm_vals, 3.69 - 1.5 * J, pw, 1.0)           # CH2 quartet, 1:3:3:1
signal .+= lorentz.(ppm_vals, 3.69 - 0.5 * J, pw, 3.0)
signal .+= lorentz.(ppm_vals, 3.69 + 0.5 * J, pw, 3.0)
signal .+= lorentz.(ppm_vals, 3.69 + 1.5 * J, pw, 1.0)
signal .+= 0.015 .* randn(length(ppm_vals))                      # baseline noise
signal .= max.(signal, 0.0)

df = DataFrame(CHEMICAL_SHIFT => ppm_vals, INTENSITY => signal)

# Plot: reads only df and the constants above
shift = coalesce.(df[!, CHEMICAL_SHIFT], NaN)
inten = coalesce.(df[!, INTENSITY], NaN)
top   = maximum(skipmissing(df[!, INTENSITY]))
lo, hi = extrema(skipmissing(df[!, CHEMICAL_SHIFT]))

# Highest point of the trace within 0.1 ppm of a position
peak_top(ppm) = maximum(filter(!isnan, inten[abs.(shift .- ppm) .< 0.1]); init = 0.0)

# Title
title_str      = "Ethanol ¹H NMR · spectrum-nmr · julia · makie · anyplot.ai"
n_chars        = length(title_str)
title_fontsize = n_chars > 67 ? max(14, round(Int, 20 * 67 / n_chars)) : 20

# Figure — landscape 3200x1800
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = Float32(title_fontsize),
    titlecolor         = INK,
    xlabel             = CHEMICAL_SHIFT,
    ylabel             = INTENSITY,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    xreversed          = true,
    limits             = (lo, hi, -0.03 * top, 1.2 * top),
)

# Shaded area under spectrum trace (filled before the line to stay behind it)
band!(ax, shift, zeros(length(shift)), inten; color = (IMPRINT_PALETTE[1], 0.15))

# NMR spectrum trace
lines!(ax, shift, inten; color = IMPRINT_PALETTE[1], linewidth = 1.5)

# Peak assignment labels
for (ppm, label) in PEAK_LABELS
    text!(ax, ppm, peak_top(ppm) + 0.04 * top;
        text     = label,
        align    = (:center, :bottom),
        color    = INK_SOFT,
        fontsize = 13,
    )
end
text!(ax, TMS_PPM, peak_top(TMS_PPM) + 0.04 * top;
    text     = "TMS",
    align    = (:center, :bottom),
    color    = INK_MUTED,
    fontsize = 11,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
