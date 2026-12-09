# anyplot.ai
# scatter-constellation-diagram: Digital Modulation Constellation Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Printf
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (received symbols)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red (semantic: reference target)
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const RECV_I  = "In-Phase (I)"                # role: i
const RECV_Q  = "Quadrature (Q)"              # role: q
const IDEAL_I = "Ideal in-phase (I)"          # role: ideal_i
const IDEAL_Q = "Ideal quadrature (Q)"        # role: ideal_q

# Data: replace this block with your own table, for example df = CSV.read("symbols.csv", DataFrame)
Random.seed!(42)
levels = [-3.0, -1.0, 1.0, 3.0]  # 16-QAM grid
grid_i = [ii for qi in levels for ii in levels]
grid_q = [qi for qi in levels for ii in levels]
n_symbols = 1200
noise_std = 0.18                 # ~20 dB SNR
symbol_idx = rand(1:16, n_symbols)
df = DataFrame(
    RECV_I  => grid_i[symbol_idx] .+ noise_std .* randn(n_symbols),
    RECV_Q  => grid_q[symbol_idx] .+ noise_std .* randn(n_symbols),
    IDEAL_I => grid_i[symbol_idx],
    IDEAL_Q => grid_q[symbol_idx],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [RECV_I, RECV_Q, IDEAL_I, IDEAL_Q])
recv_i, recv_q = rows[!, RECV_I], rows[!, RECV_Q]
ideal_pts = unique(zip(rows[!, IDEAL_I], rows[!, IDEAL_Q]))
ideal_i = [p[1] for p in ideal_pts]
ideal_q = [p[2] for p in ideal_pts]

# EVM: sqrt(mean squared error) / RMS ideal amplitude × 100%
err_sq = (recv_i .- rows[!, IDEAL_I]).^2 .+ (recv_q .- rows[!, IDEAL_Q]).^2
rms_signal = sqrt(mean(ideal_i.^2 .+ ideal_q.^2))
evm_pct = sqrt(mean(err_sq)) / rms_signal * 100.0

# Symmetric limits from the data, decision boundaries midway between neighbouring ideal levels
lim = maximum(abs, vcat(recv_i, recv_q)) * 1.2
levels_i = sort(unique(ideal_i))
levels_q = sort(unique(ideal_q))
bound_i = (levels_i[1:end-1] .+ levels_i[2:end]) ./ 2
bound_q = (levels_q[1:end-1] .+ levels_q[2:end]) ./ 2

# Figure — square canvas (equal aspect ratio required for constellation geometry)
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_str = "scatter-constellation-diagram · julia · makie · anyplot.ai"
ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 28,
    titlecolor         = INK,
    xlabel             = RECV_I,
    ylabel             = RECV_Q,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = levels_i,
    yticks             = levels_q,
    aspect             = DataAspect(),
    limits             = (-lim, lim, -lim, lim),
)

# Dashed decision boundary lines separating the 16 symbol regions
boundary_color = RGBAf(INK.r, INK.g, INK.b, 0.3f0)
for b in bound_q
    hlines!(ax, b; color = boundary_color, linewidth = 1.5, linestyle = :dash)
end
for b in bound_i
    vlines!(ax, b; color = boundary_color, linewidth = 1.5, linestyle = :dash)
end

# Received symbols — Imprint brand green (first series), semi-transparent
recv_plt = scatter!(ax, recv_i, recv_q;
    color       = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, 0.5f0),
    markersize  = 7,
    strokewidth = 0,
)

# Ideal 16-QAM reference points — matte red cross markers
ideal_plt = scatter!(ax, ideal_i, ideal_q;
    color       = IMPRINT_PALETTE[5],
    marker      = :xcross,
    markersize  = 20,
    strokewidth = 2.5,
)

# EVM annotation (top-left, clear of constellation data)
text!(ax, -0.95 * lim, 0.93 * lim;
    text     = @sprintf("EVM = %.1f%%", evm_pct),
    fontsize = 18,
    color    = INK_SOFT,
)

# Legend
Legend(
    fig[2, 1],
    [recv_plt, ideal_plt],
    ["Received symbols (n = $(nrow(rows)))", "Ideal 16-QAM points"],
    orientation     = :horizontal,
    framecolor      = INK_SOFT,
    framewidth      = 0.5,
    labelcolor      = INK_SOFT,
    fontsize        = 14,
    backgroundcolor = ELEVATED_BG,
    tellheight      = true,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
