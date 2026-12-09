# anyplot.ai
# sunburst-basic: Basic Sunburst Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const LEVEL_1 = "level_1"   # role: level_1
const LEVEL_2 = "level_2"   # role: level_2
const LEVEL_3 = "level_3"   # role: level_3
const VALUE   = "value"     # role: value

# Data: repository storage breakdown by directory (MB). Replace this block with
# your own table, for example df = CSV.read("storage.csv", DataFrame)
df = DataFrame(
    LEVEL_1 => [
        "Source Code", "Source Code", "Source Code",
        "Source Code", "Source Code",
        "Source Code", "Source Code", "Source Code",
        "Source Code", "Source Code",
        "Test Suite", "Test Suite", "Test Suite",
        "Assets", "Assets", "Assets",
        "Documentation", "Documentation", "Documentation",
    ],
    LEVEL_2 => [
        "Core Engine", "Core Engine", "Core Engine",
        "API Layer", "API Layer",
        "UI Components", "UI Components", "UI Components",
        "Utilities", "Utilities",
        "Unit Tests", "Integration Tests", "Fixtures",
        "Images", "Fonts", "Icons",
        "User Guides", "API Reference", "Tutorials",
    ],
    LEVEL_3 => [
        "Parser", "Renderer", "Optimizer",
        "REST", "GraphQL",
        "Components", "Hooks", "Styles",
        "Helpers", "Validators",
        missing, missing, missing,
        missing, missing, missing,
        missing, missing, missing,
    ],
    VALUE => [
        180.0, 150.0, 90.0,
        100.0, 80.0,
        140.0, 70.0, 50.0,
        50.0, 40.0,
        150.0, 95.0, 40.0,
        320.0, 15.0, 60.0,
        45.0, 70.0, 25.0,
    ],
)

# Plot: reads only df and the constants above
# Short helpers: ring-sector polygon and a label ink that contrasts with its fill
sector(r_in, r_out, a0, a1; n = 48) = vcat(
    [Point2f(r_out * cos(t), r_out * sin(t)) for t in range(a0, a1; length = n)],
    [Point2f(r_in * cos(t), r_in * sin(t)) for t in range(a1, a0; length = n)],
)
lin(v) = v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055)^2.4
lum(c) = 0.2126 * lin(red(c)) + 0.7152 * lin(green(c)) + 0.0722 * lin(blue(c))
contrast(a, b) = (max(lum(a), lum(b)) + 0.05) / (min(lum(a), lum(b)) + 0.05)
ink_on(c) = contrast(c, colorant"#1A1A17") >= contrast(c, colorant"#FAF8F1") ? colorant"#1A1A17" : colorant"#FAF8F1"

rows = dropmissing(df, [LEVEL_1, LEVEL_2, VALUE])
branches = unique(rows[!, LEVEL_1])
grand_total = sum(rows[!, VALUE])
has_l3 = any(!ismissing, rows[!, LEVEL_3])

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "sunburst-basic · julia · makie · anyplot.ai",
    titlesize       = 20,
    titlecolor      = INK,
    aspect          = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

r_hole  = 0.24
r1      = 0.52                 # branch ring outer / child ring inner
r2      = has_l3 ? 0.78 : 1.0  # child ring outer / grandchild ring inner
r_outer = 1.00                 # grandchild ring outer
stroke_w = 1.5

branch_totals = [sum(rows[rows[!, LEVEL_1] .== b, VALUE]) for b in branches]
branch_starts = 2π .* (cumsum(branch_totals) .- branch_totals) ./ grand_total

legend_elems  = PolyElement[]
legend_labels = String[]

for (i, b) in enumerate(branches)
    branch_color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
    span = 2π * branch_totals[i] / grand_total
    theta = branch_starts[i]
    sub = rows[rows[!, LEVEL_1] .== b, :]

    poly!(ax, sector(r_hole, r1, theta, theta + span); color = branch_color, strokecolor = PAGE_BG, strokewidth = stroke_w)
    push!(legend_elems, PolyElement(color = branch_color))
    push!(legend_labels, "$(b) · $(round(Int, branch_totals[i])) MB")

    if span > deg2rad(14)
        mid = theta + span / 2
        r_label = (r_hole + r1) / 2
        text!(ax, r_label * cos(mid), r_label * sin(mid);
              text = b, rotation = (mid > π / 2 && mid < 3π / 2) ? mid + π : mid,
              align = (:center, :center), color = ink_on(branch_color), fontsize = 15)
    end

    child_theta = theta
    for (j, c) in enumerate(unique(sub[!, LEVEL_2]))
        csub = sub[sub[!, LEVEL_2] .== c, :]
        cval = sum(csub[!, VALUE])
        cspan = span * cval / branch_totals[i]

        child_hsl = HSL(branch_color)
        child_color = RGB(HSL(child_hsl.h, child_hsl.s, clamp(child_hsl.l + 0.14 * j, 0.0, 0.92)))
        poly!(ax, sector(r1, r2, child_theta, child_theta + cspan); color = child_color, strokecolor = PAGE_BG, strokewidth = stroke_w)

        if cspan > deg2rad(10)
            cmid = child_theta + cspan / 2
            r_label = (r1 + r2) / 2
            text!(ax, r_label * cos(cmid), r_label * sin(cmid);
                  text = c, rotation = (cmid > π / 2 && cmid < 3π / 2) ? cmid + π : cmid,
                  align = (:center, :center), color = ink_on(child_color), fontsize = 12)
        end

        gc_theta = child_theta
        for (k, grow) in enumerate(eachrow(csub))
            ismissing(grow[LEVEL_3]) && continue
            gspan = cspan * grow[VALUE] / cval
            gc_color = RGB(HSL(child_hsl.h, child_hsl.s * 0.9, clamp(child_hsl.l + 0.12 * k + 0.06, 0.0, 0.95)))
            poly!(ax, sector(r2, r_outer, gc_theta, gc_theta + gspan); color = gc_color, strokecolor = PAGE_BG, strokewidth = stroke_w)

            if gspan > deg2rad(8)
                gmid = gc_theta + gspan / 2
                r_label = (r2 + r_outer) / 2
                text!(ax, r_label * cos(gmid), r_label * sin(gmid);
                      text = grow[LEVEL_3], rotation = (gmid > π / 2 && gmid < 3π / 2) ? gmid + π : gmid,
                      align = (:center, :center), color = ink_on(gc_color), fontsize = 11)
            end
            gc_theta += gspan
        end

        child_theta += cspan
    end
end

Legend(
    fig[1, 1], legend_elems, legend_labels;
    tellwidth = false, tellheight = false,
    halign = :right, valign = :top,
    margin = (10, 10, 10, 10),
    framevisible = false, backgroundcolor = :transparent,
    labelcolor = INK_SOFT, labelsize = 12, patchsize = (12, 12), rowgap = 2,
)

xlims!(ax, -1.15, 1.15)
ylims!(ax, -1.15, 1.15)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
