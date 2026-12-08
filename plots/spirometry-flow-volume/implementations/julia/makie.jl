# anyplot.ai
# spirometry-flow-volume: Spirometry Flow-Volume Loop
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-17

using CairoMakie
using Colors
using DataFrames
using Printf
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: position 1 is the measured loop
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND     = IMPRINT_PALETTE[1]  # measured loop
const REFERENCE = INK_MUTED           # Imprint muted anchor: predicted normal overlay

# --- Constants --------------------------------------------------------------
# A flow-volume loop has no time axis, so FEV1 cannot be read off it; it is
# taken as this share of FVC.
const FEV1_SHARE = 0.81

# Columns: set these to your table's column names
const VOLUME                    = "Volume (L)"                       # role: volume
const FLOW_EXPIRATORY           = "Expiratory flow (L/s)"            # role: flow_expiratory
const FLOW_INSPIRATORY          = "Inspiratory flow (L/s)"           # role: flow_inspiratory
const VOLUME_PREDICTED          = "Predicted volume (L)"             # role: volume_predicted
const FLOW_PREDICTED_EXPIRATORY = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
const FLOW_PREDICTED_INSPIRATORY = "Predicted inspiratory flow (L/s)" # role: flow_predicted_inspiratory

# Data: replace this block with your own table, for example df = CSV.read("spirometry.csv", DataFrame)
# Volume runs 0 (full inflation, TLC) -> FVC (full exhalation, RV). The
# expiratory limb rises sharply to PEF then declines toward zero at FVC; the
# inspiratory limb is a symmetric U below the zero-flow line.
Random.seed!(42)
n = 160

# Measured loop (mild obstructive pattern: slightly scooped expiratory decline)
fvc_meas, pef_meas, v_pef_meas, pif_meas = 4.8, 9.6, 0.45, 5.4
v_meas = collect(range(0, fvc_meas; length = n))
exp_meas = [v <= v_pef_meas ?
    pef_meas * sqrt(v / v_pef_meas) :
    pef_meas * ((fvc_meas - v) / (fvc_meas - v_pef_meas))^1.25
    for v in v_meas]
insp_meas = [-pif_meas * sqrt(max(0.0, 1 - ((v - fvc_meas / 2) / (fvc_meas / 2))^2)) for v in v_meas]

# Predicted normal loop (larger, near-linear decline)
fvc_pred, pef_pred, v_pef_pred, pif_pred = 5.3, 10.6, 0.5, 6.2
v_pred = collect(range(0, fvc_pred; length = n))
exp_pred = [v <= v_pef_pred ?
    pef_pred * sqrt(v / v_pef_pred) :
    pef_pred * ((fvc_pred - v) / (fvc_pred - v_pef_pred))
    for v in v_pred]
insp_pred = [-pif_pred * sqrt(max(0.0, 1 - ((v - fvc_pred / 2) / (fvc_pred / 2))^2)) for v in v_pred]

df = DataFrame(
    VOLUME => v_meas,
    FLOW_EXPIRATORY => exp_meas,
    FLOW_INSPIRATORY => insp_meas,
    VOLUME_PREDICTED => v_pred,
    FLOW_PREDICTED_EXPIRATORY => exp_pred,
    FLOW_PREDICTED_INSPIRATORY => insp_pred,
)

# Plot: reads only df and the constants above
# Each loop: expiratory limb out along the volume axis, inspiratory limb back,
# so the two limbs join into one closed loop.
loop_x(v)            = coalesce.(vcat(v, reverse(v)), NaN)
loop_y(f_exp, f_insp) = coalesce.(vcat(f_exp, reverse(f_insp)), NaN)

volume_meas = loop_x(df[!, VOLUME])
flow_meas   = loop_y(df[!, FLOW_EXPIRATORY], df[!, FLOW_INSPIRATORY])
volume_pred = loop_x(df[!, VOLUME_PREDICTED])
flow_pred   = loop_y(df[!, FLOW_PREDICTED_EXPIRATORY], df[!, FLOW_PREDICTED_INSPIRATORY])

# Clinical values read off the measured loop
rows       = dropmissing(df, [VOLUME, FLOW_EXPIRATORY])
i_pef      = argmax(rows[!, FLOW_EXPIRATORY])
pef        = rows[i_pef, FLOW_EXPIRATORY]
v_pef      = rows[i_pef, VOLUME]
fvc        = maximum(rows[!, VOLUME])
fev1       = FEV1_SHARE * fvc

# Axis extent: both loops, with room for the annotations
x_hi = max(maximum(volume_meas[.!isnan.(volume_meas)]), maximum(volume_pred[.!isnan.(volume_pred)]))
y_hi = max(maximum(flow_meas[.!isnan.(flow_meas)]), maximum(flow_pred[.!isnan.(flow_pred)]))
y_lo = min(minimum(flow_meas[.!isnan.(flow_meas)]), minimum(flow_pred[.!isnan.(flow_pred)]))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "spirometry-flow-volume · julia · makie · anyplot.ai",
    titlesize         = 22,
    titlecolor        = INK,
    xlabel            = VOLUME,
    ylabel            = "Flow (L/s)",
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

xlims!(ax, -0.066 * x_hi, 1.104 * x_hi)
ylims!(ax, y_lo * 1.258, y_hi * 1.151)

# Zero-flow reference line separating expiration (above) from inspiration (below)
hlines!(ax, 0; color = RGBAf(INK.r, INK.g, INK.b, 0.35), linewidth = 1.2)

# Predicted normal loop (dashed reference)
lines!(ax, volume_pred, flow_pred;
    color = REFERENCE, linewidth = 2.5, linestyle = :dash, label = "Predicted normal")

# Measured loop (solid brand green)
lines!(ax, volume_meas, flow_meas;
    color = BRAND, linewidth = 3.2, label = "Measured")

# Peak Expiratory Flow marker, labelled inline
scatter!(ax, [v_pef], [pef];
    color = BRAND, markersize = 15, strokecolor = PAGE_BG, strokewidth = 2)
text!(ax, v_pef + 0.034 * x_hi, pef;
    text = "PEF", color = INK, fontsize = 15, align = (:left, :center))

# Limb annotations
text!(ax, 0.64 * x_hi, 0.15 * y_hi; text = "Expiratory limb", color = INK_MUTED,
    fontsize = 14, font = :italic, align = (:center, :bottom))
text!(ax, 0.47 * x_hi, 0.9 * y_lo; text = "Inspiratory limb", color = INK_MUTED,
    fontsize = 14, font = :italic, align = (:center, :top))

# Clinical values box (upper-right empty region)
bx0, bx1, by0, by1 = 0.67 * x_hi, 1.076 * x_hi, 0.70 * y_hi, 1.094 * y_hi
poly!(ax, Point2f[(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)];
    color = ELEVATED_BG, strokecolor = INK_SOFT, strokewidth = 1)
text!(ax, bx0 + 0.032 * x_hi, 1.038 * y_hi; text = "Spirometry values", color = INK,
    fontsize = 16, font = :bold, align = (:left, :center))
text!(ax, bx0 + 0.032 * x_hi, 0.93 * y_hi; text = "FVC\nFEV1\nFEV1/FVC\nPEF",
    color = INK_SOFT, fontsize = 15, align = (:left, :top))
values = @sprintf("%.2f L\n%.2f L\n%.0f%%\n%.1f L/s", fvc, fev1, 100 * fev1 / fvc, pef)
text!(ax, bx1 - 0.015 * x_hi, 0.93 * y_hi; text = values,
    color = INK, fontsize = 15, align = (:right, :top))

axislegend(ax; position = :lt, framecolor = INK_SOFT, framevisible = true,
    backgroundcolor = ELEVATED_BG, labelcolor = INK, labelsize = 14,
    padding = (12, 12, 10, 10))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
