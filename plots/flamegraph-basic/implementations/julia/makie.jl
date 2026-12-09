# anyplot.ai
# flamegraph-basic: Flame Graph for Performance Profiling
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens ----------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint warm subset — semantic exception (the conventional flame-graph
# aesthetic is yellow → orange → red, so brand green sits out for this spec).
const FLAME_COLORS = [
    colorant"#DDCC77",  # amber (Imprint anchor — warning / heat)
    colorant"#BD8233",  # ochre (Imprint #4)
    colorant"#AE3030",  # matte red (Imprint #5)
]
# Label ink per fill: dark on amber and ochre, light on matte red.
const FLAME_LABEL_INK = [colorant"#1A1A17", colorant"#1A1A17", colorant"#FAF8F1"]

set_theme!(Theme(
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    Axis = (
        backgroundcolor    = PAGE_BG,
        titlecolor         = INK,
        xlabelcolor        = INK,
        ylabelcolor        = INK,
        xticklabelcolor    = INK_SOFT,
        bottomspinecolor   = INK_SOFT,
        xtickcolor         = INK_SOFT,
        topspinevisible    = false,
        rightspinevisible  = false,
        leftspinevisible   = false,
        yticksvisible      = false,
        yticklabelsvisible = false,
        xgridvisible       = false,
        ygridvisible       = false,
    ),
))

# Columns: set these to your table's column names
const FUNCTION = "function"  # role: function
const STACK = "stack"        # role: stack
const SAMPLES = "samples"    # role: value

# Data: replace this block with your own table, for example df = CSV.read("profile.csv", DataFrame)
Random.seed!(42)
base_profile = [
    ("main;server.handle_request;parse_request;read_headers", 18),
    ("main;server.handle_request;parse_request;parse_body", 12),
    ("main;server.handle_request;app.route;auth.verify;jwt.decode", 22),
    ("main;server.handle_request;app.route;auth.verify;cache.get", 9),
    ("main;server.handle_request;app.route;user_handler;db.query;db.connect", 14),
    ("main;server.handle_request;app.route;user_handler;db.query;db.execute;db.fetch_rows", 86),
    ("main;server.handle_request;app.route;user_handler;db.query;db.execute;db.parse_result", 32),
    ("main;server.handle_request;app.route;user_handler;serializer.to_json", 27),
    ("main;server.handle_request;app.route;user_handler;serializer.escape_html", 11),
    ("main;server.handle_request;app.route;product_handler;db.query;db.execute;db.fetch_rows", 41),
    ("main;server.handle_request;app.route;product_handler;serializer.to_json", 15),
    ("main;server.handle_request;app.route;product_handler;recommend;model.predict;matmul", 48),
    ("main;server.handle_request;app.route;product_handler;recommend;model.predict;softmax", 9),
    ("main;server.handle_request;app.route;product_handler;recommend;feature_lookup;cache.get", 7),
    ("main;server.handle_request;send_response;write_headers", 5),
    ("main;server.handle_request;send_response;write_body;gzip.compress", 19),
    ("main;server.handle_request;send_response;write_body;tcp.send", 8),
    ("main;server.poll_events;epoll_wait", 24),
    ("main;runtime.gc;mark_phase;walk_heap", 31),
    ("main;runtime.gc;sweep_phase", 12),
]
# Wide frames split into a few short-lived callees, as real profiles do.
callees = ["memcpy", "alloc", "hash", "lock", "syscall.read", "utf8.decode", "syscall.write"]
stacks = String[]
samples = Int[]
for (stack, n) in base_profile
    if n >= 14
        pieces = rand(2:3)
        for name in rand(callees, pieces)
            part = rand(3:max(3, n ÷ 4))
            push!(stacks, "$stack;$name")
            push!(samples, part)
            n -= part
        end
    end
    push!(stacks, stack)
    push!(samples, n)
end
df = DataFrame(
    FUNCTION => [String(last(split(s, ';'))) for s in stacks],
    STACK => stacks,
    SAMPLES => samples,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [STACK, SAMPLES])
total_samples = sum(rows[!, SAMPLES])

# Aggregate each (depth, prefix) into total samples; record children sets.
counts = Dict{Tuple{Int,String},Int}()
children = Dict{Tuple{Int,String},Set{String}}()
for (stack, n) in zip(rows[!, STACK], rows[!, SAMPLES])
    parts = String.(split(stack, ';'))
    for i in 1:length(parts)
        prefix = join(parts[1:i], ';')
        key = (i - 1, prefix)
        counts[key] = get(counts, key, 0) + n
        if i > 1
            pkey = (i - 2, join(parts[1:i-1], ';'))
            push!(get!(children, pkey, Set{String}()), prefix)
        end
    end
end

# Lay out rectangles from the roots up, siblings sorted alphabetically.
# Iterative DFS keeps the file a top-down script — no recursive function.
# Colour cycles with depth and sibling rank, so neighbours always differ.
NodeT = NamedTuple{
    (:depth, :x0, :w, :name, :color),
    Tuple{Int,Float64,Float64,String,Int},
}
nodes = NodeT[]
roots = sort!(unique(first.(split.(rows[!, STACK], ';'))))
root_w = [counts[(0, r)] / total_samples for r in roots]
root_x = cumsum(root_w) .- root_w
queue = [(r, 0, root_x[i], i) for (i, r) in enumerate(roots)]
reverse!(queue)
while !isempty(queue)
    prefix, depth, x0, rank = pop!(queue)
    width = counts[(depth, prefix)] / total_samples
    name = String(last(split(prefix, ';')))
    push!(nodes, (depth = depth, x0 = x0, w = width, name = name, color = mod(depth + rank, length(FLAME_COLORS)) + 1))

    kids = sort!(collect(get(children, (depth, prefix), Set{String}())))
    child_starts = Float64[]
    cursor = x0
    for c in kids
        push!(child_starts, cursor)
        cursor += counts[(depth + 1, c)] / total_samples
    end
    for i in length(kids):-1:1
        push!(queue, (kids[i], depth + 1, child_starts[i], i))
    end
end

max_depth = maximum(n.depth for n in nodes)

# Title scaled to fit when prefixed with a descriptive subtitle.
title_text = "CPU Profile of a Web Request Handler · flamegraph-basic · julia · makie · anyplot.ai"
title_size = min(20, max(round(Int, 20 * 67 / length(title_text)), 13))

fig = Figure(size = (1600, 900))

ax = Axis(
    fig[1, 1];
    title          = title_text,
    titlesize      = title_size,
    xlabel         = "Proportion of CPU samples",
    ylabel         = "Stack depth (caller → callee)",
    xlabelsize     = 14,
    ylabelsize     = 14,
    xticklabelsize = 12,
    limits         = ((0, 1), (0, max_depth + 1)),
    xticks         = (0:0.2:1.0, ["0%", "20%", "40%", "60%", "80%", "100%"]),
)

# One rectangle per frame; a hairline page-colour stroke keeps same-colour
# neighbours distinct.
bar_height = 0.95
poly!(ax, [Rect2f(n.x0, n.depth, n.w, bar_height) for n in nodes];
    color       = [FLAME_COLORS[n.color] for n in nodes],
    strokecolor = PAGE_BG,
    strokewidth = 1.5,
)

# Function-name labels, only where the bar is wide enough to fit the text.
for n in nodes
    if n.w >= length(n.name) * 0.0042 + 0.0075
        text!(ax, n.x0 + 0.005, n.depth + bar_height / 2;
            text     = n.name,
            align    = (:left, :center),
            color    = FLAME_LABEL_INK[n.color],
            fontsize = 12,
        )
    end
end

save("plot-$(THEME).png", fig; px_per_unit = 2)
