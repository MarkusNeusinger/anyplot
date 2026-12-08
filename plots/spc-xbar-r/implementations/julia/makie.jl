# anyplot.ai
# spc-xbar-r: Statistical Process Control Chart (X-bar/R)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73",   # 1 — brand green (first series)
    colorant"#C475FD",   # 2 — lavender
    colorant"#4467A3",   # 3 — blue
    colorant"#BD8233",   # 4 — ochre
    colorant"#AE3030",   # 5 — matte red (control limits / out-of-control)
    colorant"#2ABCCD",   # 6 — cyan
    colorant"#954477",   # 7 — rose
    colorant"#99B314",   # 8 — lime
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # warning / caution semantic anchor

# Constants: SPC control chart factors for subgroup size n = 5
const A2 = 0.577    # X-bar ±3σ factor
const D4 = 2.115    # R-chart UCL factor
const d2 = 2.326    # unbiasing constant (R-bar → σ estimate)
const D3 = 0.0      # R-chart LCL factor (0 for subgroups of 6 or fewer)

# Columns: set these to your table's column names
const SAMPLE_ID       = "Sample Number"            # role: sample_id
const SAMPLE_MEAN     = "Sample Mean (mm)"         # role: sample_mean
const SAMPLE_RANGE    = "Sample Range (mm)"        # role: sample_range
const UCL             = "X-bar UCL (mm)"           # role: ucl
const LCL             = "X-bar LCL (mm)"           # role: lcl
const CENTER_LINE     = "X-bar center line (mm)"   # role: center_line
const UPPER_WARNING   = "X-bar upper warning (mm)" # role: upper_warning
const LOWER_WARNING   = "X-bar lower warning (mm)" # role: lower_warning
const R_UCL           = "R UCL (mm)"               # role: extra
const R_LCL           = "R LCL (mm)"               # role: extra
const R_CENTER_LINE   = "R center line (mm)"       # role: extra
const R_UPPER_WARNING = "R upper warning (mm)"     # role: extra

# Data: replace this block with your own table, for example df = CSV.read("spc.csv", DataFrame)
# Shaft diameter measurements (mm) — CNC machining, 30 subgroups × 5 parts
Random.seed!(42)
measurements = 25.00 .+ 0.04 .* randn(30, 5)

# Inject known out-of-control signals at fixed positions
measurements[8, :]  = [25.22, 25.24, 25.21, 25.23, 25.25]    # X-bar above UCL
measurements[19, :] = [24.74, 24.76, 24.73, 24.78, 24.75]    # X-bar below LCL
measurements[25, :] = [24.92, 25.28, 24.90, 25.24, 24.94]    # Wide range → R above UCL

sample_means  = vec(mean(measurements; dims = 2))
sample_ranges = vec(maximum(measurements; dims = 2) .- minimum(measurements; dims = 2))
x_bar_bar     = mean(sample_means)
r_bar         = mean(sample_ranges)
sigma_xbar    = r_bar / (d2 * sqrt(size(measurements, 2)))

df = DataFrame(
    SAMPLE_ID       => 1:size(measurements, 1),
    SAMPLE_MEAN     => sample_means,
    SAMPLE_RANGE    => sample_ranges,
    UCL             => fill(x_bar_bar + A2 * r_bar, length(sample_means)),
    LCL             => fill(x_bar_bar - A2 * r_bar, length(sample_means)),
    CENTER_LINE     => fill(x_bar_bar, length(sample_means)),
    UPPER_WARNING   => fill(x_bar_bar + 2 * sigma_xbar, length(sample_means)),
    LOWER_WARNING   => fill(x_bar_bar - 2 * sigma_xbar, length(sample_means)),
    R_UCL           => fill(D4 * r_bar, length(sample_means)),
    R_LCL           => fill(D3 * r_bar, length(sample_means)),
    R_CENTER_LINE   => fill(r_bar, length(sample_means)),
    R_UPPER_WARNING => fill(r_bar + (2 / 3) * (D4 * r_bar - r_bar), length(sample_means)),
)

# Plot: reads only df and the constants above
xs            = Float64.(df[!, SAMPLE_ID])
means         = coalesce.(df[!, SAMPLE_MEAN], NaN)
ranges        = coalesce.(df[!, SAMPLE_RANGE], NaN)
x_first, x_last = extrema(xs)
x_right       = x_last + 0.7    # x-position for right-edge limit labels

# Limits are constant per column; read each once
ucl_xbar, lcl_xbar, cl_xbar = df[1, UCL], df[1, LCL], df[1, CENTER_LINE]
uwl_xbar, lwl_xbar          = df[1, UPPER_WARNING], df[1, LOWER_WARNING]
ucl_r, lcl_r, cl_r, uwl_r   = df[1, R_UCL], df[1, R_LCL], df[1, R_CENTER_LINE], df[1, R_UPPER_WARNING]

# Out-of-control point indices
ooc_xbar     = findall(m -> m > ucl_xbar || m < lcl_xbar, means)
in_ctrl_xbar = setdiff(eachindex(means), ooc_xbar)
ooc_r        = findall(r -> r > ucl_r, ranges)
in_ctrl_r    = setdiff(eachindex(ranges), ooc_r)

# Title (length scaling: only shrink if > 67 chars)
title_str = "Shaft Diameter QC · spc-xbar-r · julia · makie · anyplot.ai"
n_chars   = length(title_str)
ratio     = n_chars > 67 ? 67.0 / n_chars : 1.0
title_fs  = max(14, round(Int, 20.0 * ratio))

grid_c = RGBAf(INK.r, INK.g, INK.b, 0.12f0)

# Figure — landscape 3200 × 1800 (resolution × px_per_unit = 2)
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(fig[1, 1],
    title_str;
    fontsize  = title_fs,
    color     = INK,
    font      = :bold,
    halign    = :center,
    tellwidth = false,
)

# X-bar Axis (top panel — x tick labels hidden; shared via linkxaxes!)
ax_xbar = Axis(fig[2, 1];
    backgroundcolor    = PAGE_BG,
    ylabel             = SAMPLE_MEAN,
    ylabelcolor        = INK,
    ylabelsize         = 14,
    xticklabelsvisible = false,
    xticksize          = 0,
    yticklabelcolor    = INK_SOFT,
    yticklabelsize     = 12,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = grid_c,
    ygridcolor         = grid_c,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = collect(5:5:Int(x_last)),
)

# R Axis (bottom panel — carries x-axis labels)
ax_r = Axis(fig[3, 1];
    backgroundcolor   = PAGE_BG,
    xlabel            = SAMPLE_ID,
    xlabelcolor       = INK,
    xlabelsize        = 14,
    ylabel            = SAMPLE_RANGE,
    ylabelcolor       = INK,
    ylabelsize        = 14,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = grid_c,
    ygridcolor        = grid_c,
    xminorgridvisible = false,
    yminorgridvisible = false,
    xticks            = collect(5:5:Int(x_last)),
)

linkxaxes!(ax_xbar, ax_r)
# R axis: the LCL sits at its floor, with a little room so the dashed line stays visible
r_top = maximum(filter(isfinite, ranges))
ylims!(ax_r, lcl_r - 0.05 * (r_top - lcl_r), r_top * 1.08)
xlims!(ax_xbar, x_first - 0.5, x_last + 4.0)
xlims!(ax_r, x_first - 0.5, x_last + 4.0)

# --- X-bar chart ---
# Warning limits (±2σ) — amber dashed
lines!(ax_xbar, [x_first, x_last], [uwl_xbar, uwl_xbar];
    color=ANYPLOT_AMBER, linewidth=1.4, linestyle=:dash)
lines!(ax_xbar, [x_first, x_last], [lwl_xbar, lwl_xbar];
    color=ANYPLOT_AMBER, linewidth=1.4, linestyle=:dash)
# Control limits (±3σ) — red dashed
lines!(ax_xbar, [x_first, x_last], [ucl_xbar, ucl_xbar];
    color=IMPRINT_PALETTE[5], linewidth=2.2, linestyle=:dash)
lines!(ax_xbar, [x_first, x_last], [lcl_xbar, lcl_xbar];
    color=IMPRINT_PALETTE[5], linewidth=2.2, linestyle=:dash)
# Center line (X̄-bar) — solid ink
lines!(ax_xbar, [x_first, x_last], [cl_xbar, cl_xbar];
    color=INK, linewidth=1.8)
# Data line and markers
lines!(ax_xbar, xs, means; color=IMPRINT_PALETTE[1], linewidth=2.2)
scatter!(ax_xbar, in_ctrl_xbar, means[in_ctrl_xbar];
    color=IMPRINT_PALETTE[1], markersize=10, strokewidth=0)
if !isempty(ooc_xbar)
    scatter!(ax_xbar, ooc_xbar, means[ooc_xbar];
        color=IMPRINT_PALETTE[5], markersize=14, marker=:diamond,
        strokewidth=1, strokecolor=PAGE_BG)
end
# Right-edge limit labels
text!(ax_xbar, x_right, ucl_xbar;
    text="UCL", fontsize=13, color=IMPRINT_PALETTE[5], align=(:left, :center))
text!(ax_xbar, x_right, cl_xbar;
    text="X̄", fontsize=13, color=INK, align=(:left, :center))
text!(ax_xbar, x_right, lcl_xbar;
    text="LCL", fontsize=13, color=IMPRINT_PALETTE[5], align=(:left, :center))
text!(ax_xbar, x_right, uwl_xbar;
    text="UWL", fontsize=13, color=INK_SOFT, align=(:left, :center))
text!(ax_xbar, x_right, lwl_xbar;
    text="LWL", fontsize=13, color=INK_SOFT, align=(:left, :center))

# --- R chart ---
# Warning limit — amber dashed
lines!(ax_r, [x_first, x_last], [uwl_r, uwl_r];
    color=ANYPLOT_AMBER, linewidth=1.4, linestyle=:dash)
# UCL — red dashed
lines!(ax_r, [x_first, x_last], [ucl_r, ucl_r];
    color=IMPRINT_PALETTE[5], linewidth=2.2, linestyle=:dash)
# LCL — red dashed (sits at 0 for n = 5)
lines!(ax_r, [x_first, x_last], [lcl_r, lcl_r];
    color=IMPRINT_PALETTE[5], linewidth=2.2, linestyle=:dash)
# Center line (R̄) — solid ink
lines!(ax_r, [x_first, x_last], [cl_r, cl_r];
    color=INK, linewidth=1.8)
# Data line and markers
lines!(ax_r, xs, ranges; color=IMPRINT_PALETTE[1], linewidth=2.2)
scatter!(ax_r, in_ctrl_r, ranges[in_ctrl_r];
    color=IMPRINT_PALETTE[1], markersize=10, strokewidth=0)
if !isempty(ooc_r)
    scatter!(ax_r, ooc_r, ranges[ooc_r];
        color=IMPRINT_PALETTE[5], markersize=14, marker=:diamond,
        strokewidth=1, strokecolor=PAGE_BG)
end
# Right-edge limit labels
text!(ax_r, x_right, ucl_r;
    text="UCL", fontsize=13, color=IMPRINT_PALETTE[5], align=(:left, :center))
text!(ax_r, x_right, uwl_r;
    text="UWL", fontsize=13, color=INK_SOFT, align=(:left, :center))
text!(ax_r, x_right, cl_r;
    text="R̄", fontsize=13, color=INK, align=(:left, :center))
text!(ax_r, x_right, lcl_r;
    text="LCL", fontsize=13, color=IMPRINT_PALETTE[5], align=(:left, :center))

rowgap!(fig.layout, 2, 16)

save("plot-$(THEME).png", fig; px_per_unit=2)
