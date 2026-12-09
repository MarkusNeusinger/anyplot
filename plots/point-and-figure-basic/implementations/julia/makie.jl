# anyplot.ai
# point-and-figure-basic: Point and Figure Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Printf
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BULL_COLOR = IMPRINT_PALETTE[1]  # brand green, "gain" semantic anchor
const BEAR_COLOR = IMPRINT_PALETTE[5]  # matte red, "loss" semantic anchor

# Constants
const BOX_SIZE = 2.0       # price increment of one box
const REVERSAL_BOXES = 3   # boxes of counter-move that start a new column

# Columns: set these to your table's column names
const DATE = "Date"            # role: date
const HIGH = "High (\$)"        # role: high
const LOW = "Low (\$)"          # role: low
const CLOSE = "Close (\$)"      # role: close

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 260
day_idx = 0:(n_days - 1)
drift = ifelse.(mod.(day_idx, 84) .< 42, 0.16, -0.16)
steps = drift .+ randn(n_days) .* 1.3
steps[1] = 0.0
closes = 100.0 .+ cumsum(steps)
df = DataFrame(
    DATE => Date(2025, 1, 2) .+ Day.(day_idx),
    HIGH => closes .+ abs.(randn(n_days)) .* 0.6,
    LOW => closes .- abs.(randn(n_days)) .* 0.6,
    CLOSE => closes,
)

# Plot
prices = collect(skipmissing(df[!, CLOSE]))

# Point & Figure construction on closing prices
current_box = floor(Int, prices[1] / BOX_SIZE)
direction = 0  # 0 = undetermined, 1 = X column (rising), -1 = O column (falling)

col_dir = Int[]
col_low = Int[]
col_high = Int[]

for price in prices[2:end]
    box = floor(Int, price / BOX_SIZE)
    if direction == 0
        if box > current_box
            global direction = 1
            push!(col_dir, 1); push!(col_low, current_box); push!(col_high, box)
            global current_box = box
        elseif box < current_box
            global direction = -1
            push!(col_dir, -1); push!(col_low, box); push!(col_high, current_box)
            global current_box = box
        end
    elseif direction == 1
        if box > current_box
            col_high[end] = box
            global current_box = box
        elseif box <= current_box - REVERSAL_BOXES
            global direction = -1
            push!(col_dir, -1); push!(col_low, box); push!(col_high, current_box - 1)
            global current_box = box
        end
    else
        if box < current_box
            col_low[end] = box
            global current_box = box
        elseif box >= current_box + REVERSAL_BOXES
            global direction = 1
            push!(col_dir, 1); push!(col_low, current_box + 1); push!(col_high, box)
            global current_box = box
        end
    end
end

n_cols = length(col_dir)

x_up = Float64[]; y_up = Float64[]
x_down = Float64[]; y_down = Float64[]
for col in 1:n_cols
    boxes = col_low[col]:col_high[col]
    if col_dir[col] == 1
        append!(x_up, fill(Float64(col), length(boxes)))
        append!(y_up, boxes .* BOX_SIZE)
    else
        append!(x_down, fill(Float64(col), length(boxes)))
        append!(y_down, boxes .* BOX_SIZE)
    end
end

price_min = minimum(prices)
price_max = maximum(prices)

# 45-degree support line: rises one box per column from the swing low (an O column's
# bottom) that holds longest, and ends at the column whose low breaks below it
low_col, low_len = 1, 0
for start in findall(==(-1), col_dir)
    len = 1
    for col in (start + 1):n_cols
        col_low[col] < col_low[start] + (col - start) && break
        len += 1
    end
    if len > low_len
        global low_col, low_len = start, len
    end
end
support_x = collect(low_col:(low_col + low_len - 1))
support_y = [(col_low[low_col] + (col - low_col)) * BOX_SIZE for col in support_x]

# 45-degree resistance line: falls one box per column from the swing high (an X column's
# top) that holds longest, and ends at the column whose high breaks above it
high_col, high_len = 1, 0
for start in findall(==(1), col_dir)
    len = 1
    for col in (start + 1):n_cols
        col_high[col] > col_high[start] - (col - start) && break
        len += 1
    end
    if len > high_len
        global high_col, high_len = start, len
    end
end
resistance_x = collect(high_col:(high_col + high_len - 1))
resistance_y = [(col_high[high_col] - (col - high_col)) * BOX_SIZE for col in resistance_x]

title_text = "NovaTech Inc. — box \$$(@sprintf("%.2f", BOX_SIZE)), reversal $(REVERSAL_BOXES) · point-and-figure-basic · julia · makie · anyplot.ai"
title_ratio = length(title_text) > 67 ? 67 / length(title_text) : 1.0
title_size = max(18, round(Int, 20 * title_ratio))

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

y_min = floor(price_min / BOX_SIZE) * BOX_SIZE
y_max = ceil(price_max / BOX_SIZE) * BOX_SIZE
xtick_step = max(1, round(Int, n_cols / 10))

ax = Axis(
    fig[1, 1];
    title = title_text,
    titlesize = title_size,
    titlecolor = INK,
    xlabel = "Column (Price Reversal)",
    ylabel = "Price (\$)",
    xlabelcolor = INK,
    ylabelcolor = INK,
    xlabelsize = 16,
    ylabelsize = 16,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xticklabelsize = 13,
    yticklabelsize = 13,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridvisible = true,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks = 1:xtick_step:n_cols,
    yticks = y_min:BOX_SIZE:y_max,
)

scatter!(ax, x_up, y_up;
    marker = :xcross, markersize = 16, color = BULL_COLOR,
    label = "Bullish (X)")
scatter!(ax, x_down, y_down;
    marker = :circle, markersize = 15, color = :transparent,
    strokecolor = BEAR_COLOR, strokewidth = 2.5,
    label = "Bearish (O)")
lines!(ax, support_x, support_y;
    color = INK, linestyle = :dash, linewidth = 2.5, label = "Support")
lines!(ax, resistance_x, resistance_y;
    color = INK_SOFT, linestyle = :dot, linewidth = 2.5, label = "Resistance")

Legend(fig[1, 1], ax;
    tellwidth = false, tellheight = false,
    halign = :right, valign = :top,
    margin = (12, 12, 12, 12),
    padding = (10, 10, 8, 8),
    patchsize = (18, 18),
    rowgap = 4,
    labelsize = 14,
    backgroundcolor = ELEVATED_BG,
    labelcolor = INK,
    framevisible = false)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
