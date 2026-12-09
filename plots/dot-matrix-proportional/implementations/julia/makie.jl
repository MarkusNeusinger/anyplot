# anyplot.ai
# dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const MUTED    = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: all eight positions, one per category in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Sentiment/polarity categories keep their semantic anchors (style guide "Semantic anchors");
# any other category takes its Imprint palette position.
const SEMANTIC = Dict(
    "Satisfied"    => colorant"#009E73",
    "Neutral"      => MUTED,
    "Dissatisfied" => colorant"#AE3030",
)
const REMAINDER = "Not listed"  # label of the neutral remainder

# Columns: set these to your table's column names
const RESPONSE = "Response"  # role: category
const COUNT    = "Count"     # role: count
const TOTAL    = "Total"     # role: total

# Data: replace this block with your own table, for example df = CSV.read("survey.csv", DataFrame)
df = DataFrame(
    RESPONSE => ["Satisfied", "Neutral", "Dissatisfied"],
    COUNT    => [168, 72, 60],
    TOTAL    => fill(300, 3),
)

# Plot: reads only df and the constants above
rows       = dropmissing(df, [RESPONSE, COUNT, TOTAL])
categories = String.(rows[!, RESPONSE])
counts     = Int.(rows[!, COUNT])
total      = max(sum(counts), maximum(rows[!, TOTAL]; init = 0))

# Dots that belong to no listed category stay in the grid as a neutral remainder
if total > sum(counts)
    push!(categories, REMAINDER)
    push!(counts, total - sum(counts))
end

# Grid near 4:3 (wider than tall) that holds every dot
n_cols = max(1, ceil(Int, sqrt(total * 3 / 4)))
n_rows = cld(total, n_cols)

# Dot i fills left to right, top to bottom; row 0 sits at the top
dot_idx = 0:(total - 1)
dot_x   = Float64.(dot_idx .% n_cols)
dot_y   = Float64.(n_rows - 1 .- dot_idx .÷ n_cols)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title            = "dot-matrix-proportional · julia · makie · anyplot.ai",
    titlesize        = 30,
    titlecolor       = INK,
    subtitle         = "$(total) survey respondents, one dot per person",
    subtitlesize     = 16,
    subtitlecolor    = INK_SOFT,
    backgroundcolor  = PAGE_BG,
    aspect           = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

start = 0
for (i, cat) in enumerate(categories)
    run = (start + 1):(start + counts[i])
    pct = round(100 * counts[i] / total; digits = 1)
    scatter!(
        ax, dot_x[run], dot_y[run];
        color       = i > nrow(rows) ? MUTED : get(SEMANTIC, cat, IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]),
        markersize  = 30,
        strokewidth = 0,
        label       = "$cat — $(counts[i]) ($(pct)%)",
    )
    global start += counts[i]
end

Legend(
    fig[1, 2], ax, RESPONSE;
    labelcolor      = INK,
    titlecolor      = INK,
    framevisible    = false,
    backgroundcolor = PAGE_BG,
    labelsize       = 16,
    titlesize       = 18,
)

colsize!(fig.layout, 1, Relative(0.78))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
