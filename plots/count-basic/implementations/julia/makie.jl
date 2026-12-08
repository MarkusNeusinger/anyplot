# anyplot.ai
# count-basic: Basic Count Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette, position 1 is the first (and here only) series
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DEVICE = "Device Type"  # role: category

# Data: replace this block with your own table, for example df = CSV.read("sessions.csv", DataFrame)
# One row per web session, so the plot counts raw observations instead of plotting totals.
Random.seed!(42)
device_types = ["Mobile", "Desktop", "Tablet", "Smart TV", "Wearable"]
device_share = [0.47, 0.335, 0.14, 0.04, 0.015]
n_sessions = 2450
drawn = min.(searchsortedfirst.(Ref(cumsum(device_share)), rand(n_sessions)), length(device_types))
df = DataFrame(DEVICE => device_types[drawn])

# Plot: reads only df and the constants above
tally = combine(groupby(df, DEVICE), nrow => :n)
sort!(tally, [:n, DEVICE]; rev = [true, false])
categories = tally[!, DEVICE]
counts = tally.n
shares = round.(100 .* counts ./ sum(counts); digits = 1)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "Device Type Sessions · count-basic · julia · makie · anyplot.ai",
    titlesize         = 22,
    titlecolor        = INK,
    xlabel            = DEVICE,
    ylabel            = "Sessions",
    xlabelsize        = 18,
    ylabelsize        = 18,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 16,
    yticklabelsize    = 16,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticks            = (1:length(categories), categories),
)
hidespines!(ax, :t, :r)

barplot!(
    ax, 1:length(categories), counts;
    color = IMPRINT_PALETTE[1], width = 0.62,
    strokewidth = 1.5, strokecolor = PAGE_BG,
    bar_labels = string.(counts),
    label_size = 17, label_color = INK, label_offset = 6,
)

# Share of all sessions, one tier above the count labels
text!(
    ax, 1:length(categories), counts;
    text = ["($(s)%)" for s in shares],
    align = (:center, :bottom),
    offset = (0, 30),
    fontsize = 14,
    color = INK_SOFT,
)

ylims!(ax, 0, maximum(counts) * 1.2)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
