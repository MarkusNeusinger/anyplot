# anyplot.ai
# ecg-twelve-lead: ECG/EKG 12-Lead Waveform Display
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette position 1 (brand green) is the ECG trace — the first series.
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const TRACE = IMPRINT_PALETTE[1]
# Imprint matte red (#AE3030) renders the classic ECG paper grid; the theme
# background stays #FAF8F1 / #1A1A17 per the style guide.
const GRID_RED   = IMPRINT_PALETTE[5]
const MINOR_A    = THEME == "light" ? 0.18 : 0.24
const MAJOR_A    = THEME == "light" ? 0.42 : 0.50
const GRID_MINOR = RGBAf(GRID_RED.r, GRID_RED.g, GRID_RED.b, MINOR_A)
const GRID_MAJOR = RGBAf(GRID_RED.r, GRID_RED.g, GRID_RED.b, MAJOR_A)

# Constants
# Display geometry in millimetres: 25 mm/s horizontal, 10 mm/mV vertical.
const MM_PER_S  = 25.0
const MM_PER_MV = 10.0
const STRIP_S   = 2.5     # seconds shown per column of the 3x4 grid

# Columns: set these to your table's column names
const TIME     = "time"                                          # role: time
const LEAD_I   = "I"                                             # role: lead_I
const LEAD_II  = "II"                                            # role: lead_II
const LEAD_III = "III"                                           # role: lead_III
const LEAD_AVR = "aVR"                                           # role: lead_aVR
const LEAD_AVL = "aVL"                                           # role: lead_aVL
const LEAD_AVF = "aVF"                                           # role: lead_aVF
const LEADS_V  = ["V1", "V2", "V3", "V4", "V5", "V6"]            # role: lead_V

# Data: replace this block with your own table, for example df = CSV.read("ecg.csv", DataFrame)
Random.seed!(42)
# One P-QRS-T complex as a sum of Gaussians, in mV, centred on the R peak.
gauss(t, a, mu, sig) = a * exp(-((t - mu)^2) / (2 * sig^2))
# Timing relative to the R peak: P onset to QRS onset (PR) 0.18 s, QRS 0.10 s,
# QRS onset to T end (QT) 0.36 s.
beat(t, p) =
    gauss(t, p.P, -0.160, 0.025) +
    gauss(t, p.Q, -0.020, 0.010) +
    gauss(t, p.R,  0.000, 0.012) +
    gauss(t, p.S,  0.025, 0.013) +
    gauss(t, p.T,  0.210, 0.040)
# Per-lead morphology — normal sinus rhythm with standard polarities and the
# precordial R/S progression (deep S in V1/V2 → tall R in V4–V6). Only I and II
# are free; the other limb leads follow from them at every sample (below).
lead_params = Dict(
    "I"   => (P =  0.15, Q = -0.05, R =  0.82, S = -0.12, T =  0.20),
    "II"  => (P =  0.20, Q = -0.05, R =  1.12, S = -0.15, T =  0.30),
    "V1"  => (P =  0.08, Q =  0.00, R =  0.25, S = -0.80, T =  0.12),
    "V2"  => (P =  0.10, Q =  0.00, R =  0.45, S = -1.00, T =  0.28),
    "V3"  => (P =  0.10, Q = -0.05, R =  0.75, S = -0.70, T =  0.32),
    "V4"  => (P =  0.12, Q = -0.08, R =  1.25, S = -0.35, T =  0.36),
    "V5"  => (P =  0.12, Q = -0.08, R =  1.10, S = -0.20, T =  0.30),
    "V6"  => (P =  0.10, Q = -0.06, R =  0.85, S = -0.12, T =  0.25),
)
# 1000 Hz sampling for 10 s, ~75 bpm (RR = 0.80 s), faint measurement noise.
sample_t = collect(0:0.001:10.0)
beat_r = collect(0.35:0.80:10.0)
ecg(lead) = sum(beat.(sample_t .- r0, Ref(lead_params[lead])) for r0 in beat_r) .+ 0.006 .* randn(length(sample_t))
lead_i  = ecg(LEAD_I)
lead_ii = ecg(LEAD_II)
# Einthoven / Goldberger relations between the limb leads, exact at every sample.
limb = Dict(
    LEAD_I   => lead_i,
    LEAD_II  => lead_ii,
    LEAD_III => lead_ii .- lead_i,
    LEAD_AVR => -(lead_i .+ lead_ii) ./ 2,
    LEAD_AVL => lead_i .- lead_ii ./ 2,
    LEAD_AVF => lead_ii .- lead_i ./ 2,
)
limb_names = [LEAD_I, LEAD_II, LEAD_III, LEAD_AVR, LEAD_AVL, LEAD_AVF]
df = DataFrame([TIME => sample_t; [lead => limb[lead] for lead in limb_names]; [lead => ecg(lead) for lead in LEADS_V]])

# Plot: reads only df and the constants above
# Standard clinical layout: one row per tuple, left to right.
GRID_LAYOUT = [
    (LEAD_I, LEAD_AVR, LEADS_V[1], LEADS_V[4]),
    (LEAD_II, LEAD_AVL, LEADS_V[2], LEADS_V[5]),
    (LEAD_III, LEAD_AVF, LEADS_V[3], LEADS_V[6]),
]
total_s = maximum(skipmissing(df[!, TIME]))
left_mm = 14.0                                  # trace origin, leaves room for the calibration pulse
col_w = STRIP_S * MM_PER_S
col_starts = [left_mm + (ci - 1) * col_w for ci in 1:length(GRID_LAYOUT[1])]
row_gap = 28.0
rhythm_y = 28.0
row_centers = [rhythm_y + row_gap * (length(GRID_LAYOUT) - ri + 1) for ri in eachindex(GRID_LAYOUT)]
x_max = left_mm + total_s * MM_PER_S + 1.0
y_max = row_centers[1] + 26.0
in_strip = coalesce.(df[!, TIME], Inf) .<= STRIP_S

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title           = "ecg-twelve-lead · julia · makie · anyplot.ai",
    titlesize       = 26,
    titlecolor      = INK,
    titlegap        = 14,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -1, x_max, -2, y_max)

# ECG paper grid: light lines every 1 mm, bold lines every 5 mm.
vlines!(ax, collect(0:1:x_max);  color = GRID_MINOR, linewidth = 0.4)
hlines!(ax, collect(0:1:y_max);  color = GRID_MINOR, linewidth = 0.4)
vlines!(ax, collect(0:5:x_max);  color = GRID_MAJOR, linewidth = 0.9)
hlines!(ax, collect(0:5:y_max);  color = GRID_MAJOR, linewidth = 0.9)

# 1 mV calibration pulse (5 mm wide step, 10 mm tall) at the start of a row.
cal_x = [2.0, 4.0, 4.0, 9.0, 9.0, 11.0]
cal_dy = [0.0, 0.0, MM_PER_MV, MM_PER_MV, 0.0, 0.0]

# 12 leads in the standard 3×4 clinical grid, each row with a calibration pulse.
for (ri, leads) in enumerate(GRID_LAYOUT)
    yc = row_centers[ri]
    lines!(ax, cal_x, yc .+ cal_dy; color = TRACE, linewidth = 1.4)
    for (ci, lead) in enumerate(leads)
        cs = col_starts[ci]
        lines!(ax, cs .+ coalesce.(df[in_strip, TIME], NaN) .* MM_PER_S, yc .+ coalesce.(df[in_strip, lead], NaN) .* MM_PER_MV;
            color = TRACE, linewidth = 1.2)
        text!(ax, cs + 1.5, yc + 13; text = lead, color = INK,
            fontsize = 21, font = :bold, align = (:left, :bottom))
    end
end

# Full-length rhythm strip across the bottom, Lead II (10 s = 250 mm).
rhythm_lead = LEAD_II
lines!(ax, cal_x, rhythm_y .+ cal_dy; color = TRACE, linewidth = 1.4)
lines!(ax, left_mm .+ coalesce.(df[!, TIME], NaN) .* MM_PER_S, rhythm_y .+ coalesce.(df[!, rhythm_lead], NaN) .* MM_PER_MV;
    color = TRACE, linewidth = 1.2)
text!(ax, left_mm + 1.5, rhythm_y + 13; text = rhythm_lead, color = INK,
    fontsize = 21, font = :bold, align = (:left, :bottom))

# Scale reference.
text!(ax, x_max - 1.0, 2; text = "$(Int(MM_PER_S)) mm/s    ·    $(Int(MM_PER_MV)) mm/mV    ·    1 mV calibration",
    color = INK_SOFT, fontsize = 15, align = (:right, :bottom))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
