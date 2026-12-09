# anyplot.ai
# line-load-duration: Load Duration Curve for Energy Systems
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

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

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const HOUR = "Duration (hours per year)"  # role: hour
const LOAD = "Load (MW)"                  # role: load_mw

# Data: replace this block with your own table, for example df = CSV.read("load.csv", DataFrame)
Random.seed!(42)
n_hours = 8760
base_load = 420.0
daily_variation = 150.0 * (0.5 .+ 0.5 .* sin.(range(0, 2π * 365, length = n_hours)))
intraday_variation = 80.0 .* (0.5 .+ 0.5 .* sin.(range(0, 2π * n_hours, length = n_hours)))
noise = 40.0 .* randn(n_hours)
raw_loads = clamp.(base_load .+ daily_variation .+ intraday_variation .+ noise, 380.0, 1250.0)
df = DataFrame(HOUR => 0:(n_hours - 1), LOAD => sort(raw_loads, rev = true))

# Plot: reads only df and the constants above
hours = Float64.(coalesce.(df[!, HOUR], NaN))
load_mw = Float64.(coalesce.(df[!, LOAD], NaN))
valid_load = filter(!isnan, load_mw)
n = length(load_mw)
load_max = maximum(valid_load)

# Capacity tiers: top 10 % of hours are peak, top 50 % are peak plus intermediate
peak_end         = round(Int, 0.1 * n)
intermediate_end = n ÷ 2
peak_capacity_mw         = valid_load[round(Int, 0.1 * length(valid_load)) + 1]
intermediate_capacity_mw = valid_load[length(valid_load) ÷ 2 + 1]
base_capacity_mw         = minimum(valid_load) + 20.0

# Total energy (area under the curve) in GWh
total_energy_gwh = sum(valid_load) / 1000.0

const TITLE = "line-load-duration · julia · makie · anyplot.ai"
n_title = length(TITLE)
title_fontsize = n_title > 67 ? round(Int, 20 * 67 / n_title) : 20

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = TITLE,
    titlesize          = title_fontsize,
    titlecolor         = INK,
    xlabel             = HOUR,
    ylabel             = LOAD,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yminorgridvisible  = false,
    xminorgridvisible  = false,
    limits             = (0, n, 0, load_max * 1.08),
)

# Fill the three load regions under the curve (peak, intermediate, base)
peak_idx  = 1:(peak_end + 1)
inter_idx = (peak_end + 1):(intermediate_end + 1)
base_idx  = (intermediate_end + 1):n

band!(ax, hours[peak_idx], zeros(length(peak_idx)), load_mw[peak_idx];
    color = RGBAf(IMPRINT_PALETTE[5].r, IMPRINT_PALETTE[5].g, IMPRINT_PALETTE[5].b, 0.30))
band!(ax, hours[inter_idx], zeros(length(inter_idx)), load_mw[inter_idx];
    color = RGBAf(IMPRINT_PALETTE[4].r, IMPRINT_PALETTE[4].g, IMPRINT_PALETTE[4].b, 0.38))
band!(ax, hours[base_idx], zeros(length(base_idx)), load_mw[base_idx];
    color = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, 0.26))

# Main load duration curve
lines!(ax, hours, load_mw; color = IMPRINT_PALETTE[1], linewidth = 2.5)

# Horizontal dashed capacity tier lines
hlines!(ax, [peak_capacity_mw, intermediate_capacity_mw, base_capacity_mw];
    color     = [IMPRINT_PALETTE[5], IMPRINT_PALETTE[4], IMPRINT_PALETTE[1]],
    linestyle = :dash,
    linewidth = 1.5,
)

# Vertical boundary lines between regions
vlines!(ax, [peak_end, intermediate_end];
    color     = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.5),
    linestyle = :dot,
    linewidth = 1.2,
)

# Region labels
text!(ax, peak_end / 2, load_max * 0.92;
    text = "Peak\nLoad", align = (:center, :top), fontsize = 13,
    color = IMPRINT_PALETTE[5], font = :bold)
text!(ax, (peak_end + intermediate_end) / 2, load_max * 0.92;
    text = "Intermediate\nLoad", align = (:center, :top), fontsize = 13,
    color = IMPRINT_PALETTE[4], font = :bold)
text!(ax, (intermediate_end + n) / 2, load_max * 0.92;
    text = "Base\nLoad", align = (:center, :top), fontsize = 13,
    color = IMPRINT_PALETTE[1], font = :bold)

# Capacity tier labels near the right edge
label_x = n * 0.94
text!(ax, label_x, peak_capacity_mw + 12;
    text = "Peak cap. $(round(Int, peak_capacity_mw)) MW",
    align = (:right, :bottom), fontsize = 12, color = IMPRINT_PALETTE[5])
text!(ax, label_x, intermediate_capacity_mw + 12;
    text = "Interm. cap. $(round(Int, intermediate_capacity_mw)) MW",
    align = (:right, :bottom), fontsize = 12, color = IMPRINT_PALETTE[4])
text!(ax, label_x, base_capacity_mw - 12;
    text = "Base cap. $(round(Int, base_capacity_mw)) MW",
    align = (:right, :top), fontsize = 12, color = IMPRINT_PALETTE[1])

# Total energy annotation (area under curve)
text!(ax, (intermediate_end + n) / 2, load_max * 0.36;
    text = "Total annual energy: $(round(Int, total_energy_gwh)) GWh",
    align = (:center, :center), fontsize = 13, color = INK_SOFT)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
