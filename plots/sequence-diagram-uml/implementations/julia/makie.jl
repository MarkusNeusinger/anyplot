# anyplot.ai
# sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 85/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: every activation bar takes position 1 (brand green)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const CALL = "call"     # the sender waits for the answer
const ASYNC = "async"   # the sender carries on
const REPLY = "reply"   # answers the most recent open call
const BAR_W = 16.0      # activation bar width (figure units)
const HEAD_LEN = 14.0   # arrowhead length
const HEAD_HALF = 6.0   # arrowhead half width
const LOOP_W = 36.0     # how far a self-call loop reaches to the right
const FIG_W, FIG_H = 1600, 900

arrow_head(tip, dir) = [tip, tip + Point2f(-dir * HEAD_LEN, HEAD_HALF), tip + Point2f(-dir * HEAD_LEN, -HEAD_HALF)]

# Columns: set these to your table's column names
const STEP = "Step"              # role: step
const SENDER = "Sender"          # role: sender
const RECEIVER = "Receiver"      # role: receiver
const MESSAGE = "Message"        # role: message
const KIND = "Kind"              # role: kind
const REPLY_TO = "Reply to step" # role: reply_to

# Data: replace this block with your own table, for example df = CSV.read("messages.csv", DataFrame)
df = DataFrame(
    STEP => 1:12,
    SENDER => ["Checkout kiosk", "Basket service", "Price engine", "Price engine", "Basket service",
               "Loyalty program", "Basket service", "Card gateway", "Basket service", "Basket service",
               "Basket service", "Basket service"],
    RECEIVER => ["Basket service", "Price engine", "Price engine", "Basket service", "Loyalty program",
                 "Basket service", "Card gateway", "Basket service", "Basket service", "Receipt printer",
                 "Loyalty program", "Checkout kiosk"],
    MESSAGE => ["pay for basket", "price items", "apply promotions", "total 48.90", "look up member",
                "5% member discount", "charge 46.46", "approved", "close sale", "print receipt",
                "add 46 points", "sale complete"],
    KIND => [CALL, CALL, CALL, REPLY, CALL, REPLY, CALL, REPLY, CALL, ASYNC, ASYNC, REPLY],
    REPLY_TO => [missing, missing, missing, 2, missing, 5, missing, 7, missing, missing, missing, 1],
)

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [STEP, SENDER, RECEIVER, KIND]), STEP)
n_steps = nrow(rows)
participants = String[]
for r in eachrow(rows), p in (string(r[SENDER]), string(r[RECEIVER]))
    p in participants || push!(participants, p)
end
n_part = length(participants)

fig = Figure(size = (FIG_W, FIG_H), fontsize = 14, backgroundcolor = PAGE_BG)
scene = fig.scene

# Layout in figure units: lifelines on the left, the key in the right margin
x_left, x_right = 120.0, 1250.0
gap = n_part > 1 ? (x_right - x_left) / (n_part - 1) : 0.0
x_of = Dict(p => (n_part > 1 ? x_left + (i - 1) * gap : (x_left + x_right) / 2) for (i, p) in enumerate(participants))
box_w = n_part > 1 ? min(0.86 * gap, 210.0) : 210.0
box_h, box_y = 48.0, 790.0
y_top, y_bot = box_y - box_h / 2 - 42, 92.0
step_gap = min((y_top - y_bot) / max(n_steps - 1, 1), 90.0)
y_of(k) = y_top - (k - 1) * step_gap
lifeline_end = y_of(n_steps) - 0.9 * step_gap

# Walk the messages like a call stack: bars, arrows, loops and labels
bar_p, bar_depth, bar_y0, bar_y1 = String[], Int[], Float64[], Float64[]
open_bars = Dict(p => Int[] for p in participants)
call_stack = Tuple{Any, Int}[]   # (step of the call, bar index)
arrows = []                      # (start, end, kind)
loops = []                       # (polyline, arrow tip)
labels = []                      # (position, text, align)
bar_x(p, d) = x_of[p] + d * BAR_W / 2
edge(p, dir) = isempty(open_bars[p]) ? x_of[p] : bar_x(p, bar_depth[last(open_bars[p])]) + dir * BAR_W / 2

for (k, r) in enumerate(eachrow(rows))
    s, rc, kind = string(r[SENDER]), string(r[RECEIVER]), string(r[KIND])
    y = y_of(k)
    text = "$(r[STEP]): $(coalesce(r[MESSAGE], ""))"
    if s == rc
        x_out = edge(s, 1)
        depth = length(open_bars[s])
        push!(bar_p, s); push!(bar_depth, depth); push!(bar_y0, y - 0.38 * step_gap); push!(bar_y1, y - 0.8 * step_gap)
        x_in = bar_x(s, depth) + BAR_W / 2
        x_loop = max(x_out, x_in) + LOOP_W
        y_back = y - 0.55 * step_gap
        push!(loops, ([Point2f(x_out, y), Point2f(x_loop, y), Point2f(x_loop, y_back), Point2f(x_in + HEAD_LEN, y_back)],
                      Point2f(x_in, y_back)))
        push!(labels, (Point2f(x_loop + 10, y - 0.28 * step_gap), text, (:left, :center)))
        continue
    end
    dir = sign(x_of[rc] - x_of[s])
    x0 = edge(s, dir)
    if kind == REPLY
        target = coalesce(r[REPLY_TO], isempty(call_stack) ? -1 : first(last(call_stack)))
        hit = findlast(c -> c[1] == target, call_stack)
        hit = hit === nothing && !isempty(call_stack) ? length(call_stack) : hit
        if hit !== nothing
            bi = call_stack[hit][2]
            bar_y1[bi] = y
            filter!(!=(bi), open_bars[bar_p[bi]])
            deleteat!(call_stack, hit)
        end
        x1 = edge(rc, -dir)
    else
        depth = length(open_bars[rc])
        push!(bar_p, rc); push!(bar_depth, depth); push!(bar_y0, y)
        if kind == ASYNC
            push!(bar_y1, y - 0.6 * step_gap)
        else
            push!(bar_y1, NaN)
            push!(open_bars[rc], length(bar_p))
            push!(call_stack, (r[STEP], length(bar_p)))
        end
        x1 = bar_x(rc, depth) - dir * BAR_W / 2
    end
    push!(arrows, (Point2f(x0, y), Point2f(x1, y), kind))
    push!(labels, (Point2f((x0 + x1) / 2, y + 6), text, (:center, :bottom)))
end
bar_y1[isnan.(bar_y1)] .= y_of(n_steps) - 0.5 * step_gap   # calls left open run past the last step

# Name boxes and dashed lifelines
for p in participants
    poly!(scene, Rect2f(x_of[p] - box_w / 2, box_y - box_h / 2, box_w, box_h);
          color = ELEVATED_BG, strokecolor = INK, strokewidth = 1.6)
    text!(scene, x_of[p], box_y; text = p, align = (:center, :center), fontsize = 16, font = :bold, color = INK)
    lines!(scene, [Point2f(x_of[p], box_y - box_h / 2), Point2f(x_of[p], lifeline_end)];
           color = INK_SOFT, linewidth = 1.3, linestyle = :dash)
end

# Message texts, each over a page-colored patch that interrupts the lifelines behind it
for (pos, txt, al) in labels
    t = text!(scene, pos; text = txt, align = al, fontsize = 15, color = INK)
    bb = Makie.boundingbox(t, :pixel)
    o, w = Makie.origin(bb), Makie.widths(bb)
    poly!(scene, Rect2f(o[1] - 4, o[2] - 1, w[1] + 8, w[2] + 2); color = PAGE_BG)
    translate!(t, 0, 0, 1)
end

# Activation bars, outer levels first so nested bars sit on top
for i in sortperm(bar_depth)
    poly!(scene, Rect2f(bar_x(bar_p[i], bar_depth[i]) - BAR_W / 2, bar_y1[i], BAR_W, bar_y0[i] - bar_y1[i]);
          color = IMPRINT_PALETTE[1], strokecolor = PAGE_BG, strokewidth = bar_depth[i] > 0 ? 1.8 : 0.8)
end

# Arrows: call = solid + filled head, async = solid + open head, reply = dashed + open head
for (a, b, kind) in arrows
    dir = sign(b[1] - a[1])
    head = arrow_head(b, dir)
    filled = kind != REPLY && kind != ASYNC
    shaft_end = filled ? b - Point2f(dir * HEAD_LEN * 0.8, 0) : b
    lines!(scene, [a, shaft_end]; color = INK, linewidth = 1.8, linestyle = kind == REPLY ? :dash : :solid)
    if filled
        poly!(scene, head; color = INK)
    else
        lines!(scene, [head[2], head[1], head[3]]; color = INK, linewidth = 1.8)
    end
end
for (path, tip) in loops
    lines!(scene, path; color = INK, linewidth = 1.8)
    poly!(scene, arrow_head(tip, -1); color = INK)
end

# Key in the right margin, beside the last participant
key_x, key_y = 1355.0, 330.0
poly!(scene, Rect2f(key_x - 20, key_y - 168, 240, 222); color = ELEVATED_BG, strokecolor = INK_SOFT, strokewidth = 1.0)
text!(scene, key_x, key_y + 26; text = "Message kind", fontsize = 15, font = :bold, color = INK, align = (:left, :center))
for (j, (kind, name)) in enumerate([(CALL, "call (waits)"), (ASYNC, "asynchronous"), (REPLY, "reply")])
    yk = key_y - (j - 1) * 38
    a, b = Point2f(key_x, yk), Point2f(key_x + 62, yk)
    head = arrow_head(b, 1)
    lines!(scene, [a, kind == CALL ? b - Point2f(HEAD_LEN * 0.8, 0) : b];
           color = INK, linewidth = 1.8, linestyle = kind == REPLY ? :dash : :solid)
    kind == CALL ? poly!(scene, head; color = INK) : lines!(scene, [head[2], head[1], head[3]]; color = INK, linewidth = 1.8)
    text!(scene, key_x + 78, yk; text = name, fontsize = 15, color = INK, align = (:left, :center))
end
poly!(scene, Rect2f(key_x + 23, key_y - 3 * 38 - 16, BAR_W, 32); color = IMPRINT_PALETTE[1])
text!(scene, key_x + 78, key_y - 3 * 38; text = "activation (busy)", fontsize = 15, color = INK, align = (:left, :center))

# Title
title = "Self-checkout Sale · sequence-diagram-uml · julia · makie · anyplot.ai"
text!(scene, FIG_W / 2, FIG_H - 32; text = title, fontsize = round(20 * min(1.0, 67 / length(title))), font = :bold,
      color = INK, align = (:center, :center))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
