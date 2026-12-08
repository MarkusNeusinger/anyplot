# anyplot.ai
# parliament-basic: Parliament Seat Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette, canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const PARTY = "Party"    # role: party
const SEATS = "Seats"    # role: seats

# Data: replace this block with your own table, for example df = CSV.read("seats.csv", DataFrame)
df = DataFrame(
    PARTY => ["Harbor Alliance", "Meadow Union", "Granite Coalition",
              "Lantern Party", "Cedar Bloc", "Willow Forum", "Independents"],
    SEATS => [68, 84, 52, 45, 71, 20, 10],
)

# Plot: reads only df and the constants above
rows        = dropmissing(df, [PARTY, SEATS])
parties     = rows[!, PARTY]
seats       = round.(Int, rows[!, SEATS])
total_seats = sum(seats)
party_colors = IMPRINT_PALETTE[mod1.(eachindex(parties), length(IMPRINT_PALETTE))]

# Seats are laid out in concentric semicircular arcs; seats per row are
# proportional to the row's radius so the arc length per seat stays constant.
n_rows       = clamp(round(Int, sqrt(total_seats) / 2), 3, 12)
inner_radius = 4.0
row_radii    = inner_radius .+ (0:(n_rows - 1))
outer_radius = row_radii[end]

row_counts = round.(Int, row_radii ./ sum(row_radii) .* total_seats)
while sum(row_counts) != total_seats
    delta = total_seats - sum(row_counts)
    idx = delta > 0 ? argmax(row_radii) : argmin(row_radii)
    row_counts[idx] += delta
end

seat_angles = Float64[]
seat_radii  = Float64[]
for (r, cnt) in zip(row_radii, row_counts)
    cnt == 0 && continue
    θs = cnt == 1 ? [π / 2] : collect(range(π, 0, length = cnt))
    append!(seat_angles, θs)
    append!(seat_radii, fill(r, cnt))
end

# Sort left (θ≈π) to right (θ≈0) so each party forms one contiguous block.
order       = sortperm(seat_angles, rev = true)
seat_angles = seat_angles[order]
seat_radii  = seat_radii[order]

seat_x      = seat_radii .* cos.(seat_angles)
seat_y      = seat_radii .* sin.(seat_angles)
seat_colors = reduce(vcat, [fill(c, n) for (n, c) in zip(seats, party_colors)])

# Majority threshold: the ray through the (50% + 1)-th seat in left-to-right order.
majority_seats  = div(total_seats, 2) + 1
threshold_angle = seat_angles[majority_seats]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "parliament-basic · julia · makie · anyplot.ai",
    titlesize       = 20,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -outer_radius - 1, outer_radius + 1)
ylims!(ax, -0.5, outer_radius + 2.4)

scatter!(
    ax, seat_x, seat_y;
    color = seat_colors, markersize = 22,
    strokewidth = 1.0, strokecolor = INK,
)

# Majority-threshold indicator: dashed radial line + label
tick_start = outer_radius + 0.8
line_len   = outer_radius + 1.6
lines!(
    ax, [tick_start * cos(threshold_angle), line_len * cos(threshold_angle)],
    [tick_start * sin(threshold_angle), line_len * sin(threshold_angle)];
    color = INK_SOFT, linewidth = 2.0,
)
text!(
    ax, line_len * cos(threshold_angle), line_len * sin(threshold_angle);
    text = "Majority ($majority_seats)", color = INK_SOFT, fontsize = 12,
    align = (threshold_angle < π / 2 ? :left : :right, :bottom),
)

legend_labels  = ["$p ($s)" for (p, s) in zip(parties, seats)]
legend_markers = [MarkerElement(color = c, marker = :circle, markersize = 18,
                                strokewidth = 1.0, strokecolor = INK) for c in party_colors]
Legend(
    fig[1, 2], legend_markers, legend_labels;
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 14,
    patchsize    = (18, 18),
)

colsize!(fig.layout, 1, Relative(0.87))

save("plot-$(THEME).png", fig; px_per_unit = 2)
