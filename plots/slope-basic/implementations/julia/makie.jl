# anyplot.ai
# slope-basic: Basic Slope Chart (Slopegraph)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: direction colors follow the semantic exception (gain / loss)
IMPRINT_INCREASE = colorant"#009E73"  # brand green, positive change
IMPRINT_DECREASE = colorant"#AE3030"  # matte red, negative change

# Columns: set these to your table's column names
const ENTITY = "Product line"           # role: entity
const VALUE_START = "2023 survey score" # role: value_start
const VALUE_END = "2024 survey score"   # role: value_end

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
Random.seed!(42)
products = [
    "Cloud Storage", "Mobile App", "Analytics Suite", "Payment Gateway",
    "Support Chat", "API Platform", "Video Conferencing", "Data Backup",
    "Email Client", "Customer Portal",
]
n = length(products)
score_2023 = round.(rand(n) .* 35 .+ 48, digits=1)
change = round.(randn(n) .* 8, digits=1)
score_2024 = round.(clamp.(score_2023 .+ change, 0, 100), digits=1)
df = DataFrame(ENTITY => products, VALUE_START => score_2023, VALUE_END => score_2024)
df = sort(df, VALUE_START; rev=true)

# Plot: reads only df and the constants above
entities = df[!, ENTITY]
v_start = coalesce.(df[!, VALUE_START], NaN)
v_end = coalesce.(df[!, VALUE_END], NaN)
n_rows = length(entities)

all_values = collect(skipmissing(vcat(df[!, VALUE_START], df[!, VALUE_END])))
y_min, y_max = minimum(all_values), maximum(all_values)
y_pad = (y_max - y_min) * 0.12
ylim_lo, ylim_hi = y_min - y_pad, y_max + y_pad * 1.8
header_y = y_max + y_pad * 0.9

# Nudge label y-positions apart (independent of the true marker/line position)
# so entity names don't overlap when two scores land close together.
min_gap = (ylim_hi - ylim_lo) * 0.052
label_y_left, label_y_right = copy(v_start), copy(v_end)
for label_y in (label_y_left, label_y_right)
    label_order = sortperm(label_y)
    for _ in 1:200
        moved = false
        for k in 1:(n_rows - 1)
            i, j = label_order[k], label_order[k + 1]
            if label_y[j] - label_y[i] < min_gap
                center = (label_y[i] + label_y[j]) / 2
                label_y[i] = center - min_gap / 2
                label_y[j] = center + min_gap / 2
                moved = true
            end
        end
        moved || break
    end
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_text = "slope-basic · julia · makie · anyplot.ai"

ax = Axis(
    fig[1, 1];
    title           = title_text,
    titlesize       = 20,
    titlecolor      = INK,
    subtitle        = "Customer Satisfaction Score (0–100)",
    subtitlesize    = 14,
    subtitlecolor   = INK_SOFT,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -0.85, 1.85)
ylims!(ax, ylim_lo, ylim_hi)

# The two vertical reference axes, one per survey year
for x_axis in (0, 1)
    lines!(ax, [x_axis, x_axis], [ylim_lo, header_y - y_pad * 0.2]; color=INK_SOFT, linewidth=1.5)
end

for i in 1:n_rows
    rising = v_end[i] >= v_start[i]
    color = rising ? IMPRINT_INCREASE : IMPRINT_DECREASE
    label = rising ? "Increase" : "Decrease"
    arrow = rising ? "▲" : "▼"

    lines!(ax, [0, 1], [v_start[i], v_end[i]];
           color=color, linewidth=2.8, label=label)
    scatter!(ax, [0, 1], [v_start[i], v_end[i]];
             color=color, markersize=13, strokewidth=1.5, strokecolor=PAGE_BG)

    # Leader stubs: connect a nudged label back to its true marker position
    # whenever the anti-collision loop moved it, so the label-to-line link
    # stays traceable even when several labels cluster in a dense band.
    if abs(label_y_left[i] - v_start[i]) > 1e-6
        lines!(ax, [-0.05, 0], [label_y_left[i], v_start[i]];
               color=INK_SOFT, linewidth=0.75, linestyle=:dot)
    end
    if abs(label_y_right[i] - v_end[i]) > 1e-6
        lines!(ax, [1, 1.05], [v_end[i], label_y_right[i]];
               color=INK_SOFT, linewidth=0.75, linestyle=:dot)
    end

    text!(ax, -0.05, label_y_left[i]; text="$(entities[i])  $(v_start[i])",
          align=(:right, :center), color=INK, fontsize=15)
    text!(ax, 1.05, label_y_right[i]; text="$(arrow) $(v_end[i])  $(entities[i])",
          align=(:left, :center), color=INK, fontsize=15)
end

# Survey-year headers atop each vertical axis
text!(ax, 0, header_y; text="2023 Survey", align=(:center, :bottom),
      color=INK_SOFT, fontsize=15, font=:bold)
text!(ax, 1, header_y; text="2024 Survey", align=(:center, :bottom),
      color=INK_SOFT, fontsize=15, font=:bold)

Legend(fig[2, 1], ax; merge=true, unique=true, framevisible=false, orientation=:horizontal,
       labelcolor=INK, labelsize=14, patchsize=(26, 3), tellwidth=false)

# --- Save --------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit=2)
