# anyplot.ai
# funnel-basic: Basic Funnel Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# Theme tokens (Imprint palette)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const STAGE = "Stage"            # role: stage
const VISITORS = "Visitors"      # role: value

# Data: replace this block with your own table, for example df = CSV.read("funnel.csv", DataFrame)
df = DataFrame(
    STAGE => [
        "Site Visitors", "Product Page Views", "Added to Cart",
        "Started Checkout", "Entered Payment", "Completed Purchase",
    ],
    VISITORS => [48000, 29500, 15200, 8900, 6100, 4750],
)

# Plot: reads only df and the constants above
stages = df[!, STAGE]
values = df[!, VISITORS]
n = length(values)
percentages = round.(Int, values ./ values[1] .* 100)
value_display = [replace(string(v), r"(?<=\d)(?=(\d{3})+$)" => ",") for v in values]

# Each trapezoid tapers from the boundary above it to the boundary below it,
# so adjacent stages share an edge; the width at each stage's centre is its
# value as a linear share of the first stage.
max_half_width = 5.0
normalized = values ./ values[1]
boundaries = Vector{Float64}(undef, n + 1)
boundaries[1] = normalized[1]
for i in 2:n
    boundaries[i] = (normalized[i - 1] + normalized[i]) / 2
end
boundaries[n + 1] = normalized[n]
half_widths = boundaries .* max_half_width

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "funnel-basic · julia · makie · anyplot.ai",
    titlesize       = 28,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

for i in 1:n
    y_top = n - (i - 1)
    y_bottom = n - i
    points = Point2f[
        (-half_widths[i], y_top), (half_widths[i], y_top),
        (half_widths[i + 1], y_bottom), (-half_widths[i + 1], y_bottom),
    ]
    poly!(ax, points; color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor = PAGE_BG, strokewidth = 3)

    y_center = (y_top + y_bottom) / 2
    text!(
        ax, max_half_width + 0.8, y_center + 0.15;
        text = stages[i], color = INK, fontsize = 26,
        align = (:left, :center), font = :bold,
    )
    text!(
        ax, max_half_width + 0.8, y_center - 0.2;
        text = "$(value_display[i]) · $(percentages[i])%",
        color = INK_SOFT, fontsize = 22, align = (:left, :center),
    )
end

xlims!(ax, -max_half_width - 0.3, max_half_width + 5.5)
ylims!(ax, -0.1, n + 0.1)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
