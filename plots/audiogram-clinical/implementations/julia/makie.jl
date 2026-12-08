# anyplot.ai
# audiogram-clinical: Clinical Audiogram
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-15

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

# Imprint palette. Audiograms follow the clinical convention (semantic exception):
# right ear → red (position 5), left ear → blue (position 3)
const RIGHT_EAR_COLOR = colorant"#AE3030"
const LEFT_EAR_COLOR  = colorant"#4467A3"

# Constants
const Y_MIN = -10  # audiometric chart range, dB HL
const Y_MAX = 120

# Columns: set these to your table's column names
const FREQUENCY = "Frequency (Hz)"        # role: frequency
const RIGHT_EAR = "Right ear (dB HL)"     # role: threshold_right
const LEFT_EAR  = "Left ear (dB HL)"      # role: threshold_left

# Data: replace this block with your own table, for example df = CSV.read("audiogram.csv", DataFrame)
# Pure-tone audiometry — noise-induced high-frequency sensorineural notch
Random.seed!(42)
df = DataFrame(
    FREQUENCY => [125, 250, 500, 1000, 2000, 4000, 8000],
    RIGHT_EAR => [10, 10, 15, 20, 35, 65, 50],
    LEFT_EAR  => [15, 15, 20, 25, 40, 70, 55],
)

# Plot: reads only df and the constants above
# Clinical severity bands: (from dB HL, to dB HL, label, Imprint colour)
const BAND_ALPHA = 0.16f0
bands = [
    (Y_MIN,  25.0, "Normal",      colorant"#009E73"),
    ( 25.0,  40.0, "Mild",        colorant"#99B314"),
    ( 40.0,  55.0, "Moderate",    colorant"#BD8233"),
    ( 55.0,  70.0, "Mod. Severe", colorant"#954477"),
    ( 70.0,  90.0, "Severe",      colorant"#AE3030"),
    ( 90.0, Y_MAX, "Profound",    colorant"#C475FD"),
]

freqs = Float64.(coalesce.(df[!, FREQUENCY], NaN))
right = Float64.(coalesce.(df[!, RIGHT_EAR], NaN))
left  = Float64.(coalesce.(df[!, LEFT_EAR], NaN))
freq_min, freq_max = extrema(filter(!isnan, freqs))
freq_labels = [f >= 1000 ? string(round(Int, f / 1000)) * "k" : string(round(Int, f)) for f in freqs]
notch_i = argmax(replace(right, NaN => -Inf))

# Square canvas (audiograms are conventionally square)
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "audiogram-clinical · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = FREQUENCY,
    ylabel            = "Hearing Level (dB HL)",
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
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xscale            = log10,
    yreversed         = true,
    xticks            = (freqs, freq_labels),
    yticks            = collect(Y_MIN:10:Y_MAX),
    limits            = (freq_min * 0.72, freq_max * 1.25, Y_MIN, Y_MAX),
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

# Severity bands drawn below data; labels centred in each band
for (y1, y2, label, band_color) in bands
    hspan!(ax, y1, y2; color = RGBAf(band_color.r, band_color.g, band_color.b, BAND_ALPHA))
    text!(ax, 1000.0, (y1 + y2) / 2;
          text     = label,
          color    = INK_SOFT,
          fontsize = 13,
          align    = (:center, :center))
end
hlines!(ax, [b[1] for b in bands[2:end]]; color = RGBAf(INK.r, INK.g, INK.b, 0.25f0), linewidth = 1)

# Focal-point emphasis on the sensorineural notch at the highest right-ear threshold
text!(ax, freqs[notch_i] * 1.175, right[notch_i] - 9;
      text     = "$(round(Int, freqs[notch_i] / 1000)) kHz notch",
      color    = INK_SOFT,
      fontsize = 13,
      align    = (:left, :center))

# Connecting lines (drawn first so markers sit on top)
lines!(ax, freqs, right; color = RIGHT_EAR_COLOR, linewidth = 2.5)
lines!(ax, freqs, left;  color = LEFT_EAR_COLOR,  linewidth = 2.5, linestyle = :dash)

# Markers — right ear: filled circle (O), left ear: × cross (X)
scatter!(ax, freqs, right;
         color       = RIGHT_EAR_COLOR,
         marker      = :circle,
         markersize  = 16,
         strokewidth = 1.5,
         strokecolor = PAGE_BG)
scatter!(ax, freqs, left;
         color       = LEFT_EAR_COLOR,
         marker      = :xcross,
         markersize  = 18,
         strokewidth = 0)

# Inset legend
leg_entries = [
    [MarkerElement(marker = :circle, color = RIGHT_EAR_COLOR, markersize = 14,
                   strokewidth = 1.5, strokecolor = PAGE_BG),
     LineElement(color = RIGHT_EAR_COLOR, linewidth = 2.5)],
    [MarkerElement(marker = :xcross, color = LEFT_EAR_COLOR, markersize = 14),
     LineElement(color = LEFT_EAR_COLOR, linewidth = 2.5, linestyle = :dash)],
]
leg_labels = ["Right Ear (O)", "Left Ear (X)"]

Legend(fig[1, 1], leg_entries, leg_labels;
       tellwidth       = false,
       tellheight      = false,
       halign          = :right,
       valign          = :bottom,
       margin          = (20, 20, 20, 20),
       framevisible    = true,
       framecolor      = INK_SOFT,
       backgroundcolor = ELEVATED_BG,
       labelcolor      = INK,
       fontsize        = 12,
       patchsize       = (22, 12),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
