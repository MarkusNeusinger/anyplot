# anyplot.ai
# campbell-basic: Campbell Diagram
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-05-28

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
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const CRITICAL_COLOR = colorant"#AE3030"   # semantic: danger / resonance

# Columns: set these to your table's column names
const SPEED = "Rotational Speed (RPM)"                                      # role: speed
const MODES = ["1st Bending", "2nd Bending", "1st Torsional", "Axial"]      # role: frequency_mode_
const ENGINE_ORDER = "Engine order"                                         # role: engine_order

# Data: turbine rotor, 0–6000 RPM; replace this block with your own table (speed, one frequency column per mode in Hz, the engine order multipliers in one column)
Random.seed!(42)
speeds = collect(range(0.0, 6000.0; length = 100))
df = DataFrame(
    [SPEED => speeds;
     [MODES[i] => [50.0, 120.0, 200.0, 310.0][i] .+ [25.0, 25.0, -15.0, 8.0][i] .* (speeds ./ 6000.0) for i in eachindex(MODES)];
     ENGINE_ORDER => [1; 2; 3; fill(missing, length(speeds) - 3)]]
)

# Plot: reads only df and the constants above
speed = df[!, SPEED]
speed_max = maximum(skipmissing(speed))
orders = collect(skipmissing(df[!, ENGINE_ORDER]))
freq_max = maximum(skipmissing(reduce(vcat, [df[!, m] for m in MODES])))

# Critical speeds: every point where an engine order line crosses a mode curve
crit_spd = Float64[]
crit_frq = Float64[]
for m in MODES, n in orders
    ok = .!ismissing.(df[!, m]) .& .!ismissing.(speed)
    s, f = Float64.(speed[ok]), Float64.(df[ok, m])
    gap = f .- n .* s ./ 60
    for i in 1:(length(s) - 1)
        if gap[i] * gap[i + 1] < 0 || (gap[i] == 0 && s[i] > 0)
            t = gap[i] / (gap[i] - gap[i + 1])
            push!(crit_spd, s[i] + t * (s[i + 1] - s[i]))
            push!(crit_frq, f[i] + t * (f[i + 1] - f[i]))
        end
    end
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "campbell-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = SPEED,
    ylabel             = "Frequency (Hz)",
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yminorgridvisible  = false,
    xminorgridvisible  = false,
)

# Engine order excitation lines (dashed reference lines from the origin)
eo_lines = [lines!(ax, [0.0, speed_max], n .* [0.0, speed_max] ./ 60; color = INK_MUTED, linestyle = :dash, linewidth = 1.5) for n in orders]

# Natural frequency curves
mode_lines = [lines!(ax, speed, coalesce.(df[!, m], NaN); color = IMPRINT_PALETTE[i], linewidth = 2.5) for (i, m) in enumerate(MODES)]

# Critical speed intersection markers
sc_crit = scatter!(ax, crit_spd, crit_frq;
    color       = CRITICAL_COLOR,
    marker      = :diamond,
    markersize  = 14,
    strokewidth = 0,
)

xlims!(ax, 0.0, speed_max * 1.017)
ylims!(ax, 0.0, freq_max * 1.13)

# Engine order labels (placed mid-plot to avoid overlap with mode curves)
label_x = speed_max * 0.35
for n in orders
    text!(ax, label_x, n * label_x / 60 + 3.0; text = "$(n)×", color = INK_MUTED, fontsize = 13, align = (:left, :bottom))
end

# Legend
Legend(
    fig[1, 2],
    [mode_lines; eo_lines[1]; sc_crit],
    [MODES; "Engine Orders"; "Critical Speed"],
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    framewidth      = 0.5,
    labelcolor      = INK,
)

colsize!(fig.layout, 1, Relative(0.82))

save("plot-$(THEME).png", fig; px_per_unit = 2)
