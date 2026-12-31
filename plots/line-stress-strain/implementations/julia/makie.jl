# anyplot.ai
# line-stress-strain: Engineering Stress-Strain Curve
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

Random.seed!(42)

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint categorical palette — first series always brand green
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]
const ANYPLOT_AMBER = colorant"#DDCC77"

# Columns: set these to your table's column names
const STRAIN = "Engineering Strain"        # role: strain
const STRESS = "Engineering Stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = CSV.read("tensile_test.csv", DataFrame)
df = let
    Random.seed!(42)
    elastic_modulus = 200_000.0  # MPa (Young's modulus, mild steel)
    yield_stress = 250.0         # MPa (upper yield point)
    yield_strain = yield_stress / elastic_modulus
    luders_end_strain = 0.02     # end of the Luders (yield) plateau
    uts_strain = 0.18
    uts_stress = 420.0           # MPa
    fracture_strain = 0.28
    fracture_stress = 330.0      # MPa

    elastic_strain = collect(range(0.0, yield_strain; length=20))
    elastic_stress = elastic_modulus .* elastic_strain

    n_luders = 40
    luders_strain = collect(range(yield_strain, luders_end_strain; length=n_luders))
    luders_stress = fill(yield_stress, n_luders) .+ (rand(n_luders) .- 0.5) .* 6.0
    luders_stress[1] = yield_stress
    luders_stress[end] = yield_stress

    hardening_strain = collect(range(luders_end_strain, uts_strain; length=100))
    hardening_progress = (hardening_strain .- luders_end_strain) ./ (uts_strain - luders_end_strain)
    # steep rise after the plateau, zero slope at the UTS (about 390 MPa at strain 0.10)
    hardening_stress = yield_stress .+ (uts_stress - yield_stress) .* (1 .- (1 .- hardening_progress) .^ 2.5)

    necking_strain = collect(range(uts_strain, fracture_strain; length=50))
    necking_progress = (necking_strain .- uts_strain) ./ (fracture_strain - uts_strain)
    necking_stress = uts_stress .- (uts_stress - fracture_stress) .* necking_progress .^ 1.4

    DataFrame(
        STRAIN => vcat(elastic_strain, luders_strain[2:end], hardening_strain[2:end], necking_strain[2:end]),
        STRESS => vcat(elastic_stress, luders_stress[2:end], hardening_stress[2:end], necking_stress[2:end]),
    )
end

# Plot: reads only df and the constants above
rows = dropmissing(df, [STRAIN, STRESS])
strain = rows[!, STRAIN]
stress = rows[!, STRESS]

# Key points found from the curve itself
elastic_modulus = (stress[3] - stress[2]) / (strain[3] - strain[2])  # slope of the first elastic step
uts_index = argmax(stress)
uts_strain = strain[uts_index]
uts_stress = stress[uts_index]
fracture_strain = strain[end]
fracture_stress = stress[end]

# 0.2% offset construction line: parallel to the elastic slope, shifted by 0.002 strain.
# Yield is where the curve first falls below it, interpolated between the two samples.
offset = 0.002
gap = stress .- elastic_modulus .* (strain .- offset)
first_below = findfirst(g -> g <= 0, gap[2:end])
cross = max(something(first_below, length(gap) - 1), 1)
frac = clamp(gap[cross] / (gap[cross] - gap[cross + 1]), 0.0, 1.0)
yield_point_strain = strain[cross] + frac * (strain[cross + 1] - strain[cross])
yield_point_stress = stress[cross] + frac * (stress[cross + 1] - stress[cross])
offset_strain_end = offset + (yield_point_stress * 1.15) / elastic_modulus
offset_line_strain = [offset, offset_strain_end]
offset_line_stress = elastic_modulus .* (offset_line_strain .- offset)

# Bounds of the elastic-region inset (zoomed view of the near-vertical rise)
zoom_x_max = offset_strain_end * 1.3
zoom_y_max = yield_point_stress * 1.2

# --- Title (scale fontsize to length; 67-char baseline) -----------------------
title_str = "Mild Steel Tensile Test · line-stress-strain · julia · makie · anyplot.ai"
title_ratio = length(title_str) > 67 ? 67 / length(title_str) : 1.0
title_fontsize = round(Int, 20 * title_ratio)

# --- Plot ----------------------------------------------------------------------
fig = Figure(size=(1600, 900), fontsize=14, backgroundcolor=PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = title_str,
    titlesize = title_fontsize,
    titlecolor = INK,
    xlabel = STRAIN,
    ylabel = STRESS,
    xlabelsize = 16,
    ylabelsize = 16,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 13,
    yticklabelsize = 13,
    yticks = 0:100:500,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
)

xlims!(ax, -0.036 * fracture_strain, fracture_strain * 1.1)
ylims!(ax, minimum(stress), uts_stress * 1.28)

# Region bands — loading (elastic + strain hardening, brand tint) vs.
# necking (semantic red tint, foreshadowing fracture). The elastic segment
# is too narrow in strain to shade on its own (it is a near-vertical rise),
# so it is called out with the "Elastic" text label below instead.
vspan!(ax, 0.0, uts_strain; color=(IMPRINT_PALETTE[1], 0.05))
vspan!(ax, uts_strain, fracture_strain; color=(IMPRINT_PALETTE[5], 0.06))

label_y = uts_stress * 1.2
text!(ax, yield_point_strain + 0.0065, label_y; text="Elastic",
      color=INK_MUTED, fontsize=15, align=(:left, :center))
text!(ax, (yield_point_strain + uts_strain) / 2, label_y; text="Plastic (strain hardening)",
      color=INK_MUTED, fontsize=15, align=(:center, :center))
text!(ax, (uts_strain + fracture_strain) / 2, label_y; text="Necking",
      color=INK_MUTED, fontsize=15, align=(:center, :center))

# 0.2% offset construction line
lines!(ax, offset_line_strain, offset_line_stress; color=INK_SOFT, linewidth=2, linestyle=:dash)

# Stress-strain curve — first (and only) series, always Imprint position 1
lines!(ax, strain, stress; color=BRAND, linewidth=3.5)

# Dotted marker box around the elastic region, linking it to the zoomed inset below
lines!(ax, [0.0, zoom_x_max, zoom_x_max, 0.0, 0.0], [0.0, 0.0, zoom_y_max, zoom_y_max, 0.0];
       color=INK_SOFT, linewidth=1, linestyle=:dot)

# Critical points — labels pulled well clear of the crowded origin cluster.
# Each leader drops straight down from its marker (staying at constant strain,
# so it never cuts diagonally across the near-flat Luders plateau) before
# stepping right into open space below the curve for the label text.
scatter!(ax, [yield_point_strain], [yield_point_stress];
         color=ANYPLOT_AMBER, markersize=22, strokewidth=2, strokecolor=PAGE_BG)
label_x = yield_point_strain + 0.012
pointer_gap = 0.0015
yield_leader_y = uts_stress * 0.31
lines!(ax, [yield_point_strain, label_x - pointer_gap], [yield_point_stress, yield_leader_y];
       color=INK_SOFT, linewidth=1)
text!(ax, label_x, yield_leader_y; text="Yield point\n(0.2% offset)",
      color=INK, fontsize=15, align=(:left, :center))

# The pointer starts on the dashed line and runs right, away from it
offset_leader_y = uts_stress * 0.14
offset_leader_x = offset + offset_leader_y / elastic_modulus
lines!(ax, [offset_leader_x, label_x - pointer_gap], [offset_leader_y, offset_leader_y];
       color=INK_SOFT, linewidth=1)
text!(ax, label_x, offset_leader_y; text="0.2% offset\nconstruction line",
      color=INK_SOFT, fontsize=15, align=(:left, :center))

scatter!(ax, [uts_strain], [uts_stress];
         color=IMPRINT_PALETTE[3], markersize=22, strokewidth=2, strokecolor=PAGE_BG)
text!(ax, uts_strain, uts_stress * 1.038; text="UTS",
      color=INK, fontsize=15, align=(:center, :bottom))

scatter!(ax, [fracture_strain], [fracture_stress];
         color=IMPRINT_PALETTE[5], markersize=24, marker=:xcross, strokewidth=3)
text!(ax, fracture_strain, fracture_stress - uts_stress * 0.062; text="Fracture",
      color=INK, fontsize=15, align=(:right, :top))

# --- Elastic-region inset: makes the near-vertical modulus slope genuinely
# visible instead of just annotated in text (addresses DE-03 review feedback).
# Occupies the bottom-right of the main axis, where the curve never reaches.
inset_ax = Axis(
    fig[1, 1];
    width = Relative(0.30),
    height = Relative(0.34),
    halign = 0.97,
    valign = 0.16,
    backgroundcolor = PAGE_BG,
    title = "Elastic region (zoomed)",
    titlesize = 12,
    titlecolor = INK_SOFT,
    xlabel = "Strain",
    ylabel = "Stress (MPa)",
    xlabelsize = 12,
    ylabelsize = 12,
    xlabelcolor = INK_SOFT,
    ylabelcolor = INK_SOFT,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    topspinevisible = true,
    rightspinevisible = true,
    topspinecolor = INK_SOFT,
    rightspinecolor = INK_SOFT,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridvisible = false,
)

# Lift the whole inset above the main axis so its page-colored ground hides the bands and gridlines
translate!(inset_ax.blockscene, 0, 0, 200)
translate!(inset_ax.scene, 0, 0, 200)

zoom_mask = strain .<= zoom_x_max
lines!(inset_ax, strain[zoom_mask], stress[zoom_mask]; color=BRAND, linewidth=2.5)
lines!(inset_ax, offset_line_strain, offset_line_stress; color=INK_SOFT, linewidth=1.5, linestyle=:dash)
scatter!(inset_ax, [yield_point_strain], [yield_point_stress];
         color=ANYPLOT_AMBER, markersize=14, strokewidth=1.5, strokecolor=PAGE_BG)
text!(inset_ax, zoom_x_max * 0.6, zoom_y_max * 0.3; text="E ≈ $(round(Int, elastic_modulus / 1000)) GPa",
      color=INK, fontsize=12, align=(:left, :center))

xlims!(inset_ax, 0, zoom_x_max)
ylims!(inset_ax, 0, zoom_y_max)

# --- Save ------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit=2)
