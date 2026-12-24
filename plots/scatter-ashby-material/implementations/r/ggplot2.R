#' anyplot.ai
#' scatter-ashby-material: Ashby Material Selection Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette — canonical order, one color per material family
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Constants
STIFFNESS_RATIO <- 3e-5  # E/rho guide: modulus (GPa) = ratio * density (kg/m^3)

# Columns: set these to your table's column names
MATERIAL <- "Material"            # role: material
FAMILY   <- "Material family"     # role: family
DENSITY  <- "Density (kg/m³)"     # role: property_x
MODULUS  <- "Young's modulus (GPa)"  # role: property_y
LANDMARK <- "Landmark"            # role: landmark

# Data: density vs Young's modulus, the classic Ashby chart; replace with your own table
df <- tibble::tibble(
  !!MATERIAL := c(
    "Aluminum alloy", "Mild steel", "Stainless steel", "Titanium alloy",
    "Copper alloy", "Magnesium alloy", "Nickel alloy", "Tungsten",
    "Brass", "Zinc alloy", "Lead",
    "Soda glass", "Borosilicate glass", "Alumina", "Silicon carbide",
    "Silicon nitride", "Zirconia", "Silica glass", "Dense graphite",
    "HDPE", "Polypropylene", "PMMA", "Nylon 66", "Epoxy resin",
    "Polystyrene", "PVC", "Polycarbonate", "ABS", "PTFE",
    "CFRP (UD)", "CFRP (woven)", "GFRP", "Kevlar/epoxy", "Al/SiC composite",
    "Boron/epoxy", "Concrete", "Glass/polyester",
    "Oak (parallel grain)", "Bamboo", "Pine", "Balsa", "Cork",
    "Plywood", "Beech", "Spruce",
    "Natural rubber", "Silicone rubber", "Neoprene", "Polyurethane (soft)",
    "Butyl rubber", "EPDM rubber", "Nitrile rubber", "SBR rubber",
    "PS foam", "Rigid PU foam", "Aluminum foam", "PE foam",
    "PVC foam", "Phenolic foam", "Glass foam", "Polyimide foam"
  ),
  !!FAMILY := c(
    rep("Metals", 11),
    rep("Ceramics", 8),
    rep("Polymers", 10),
    rep("Composites", 8),
    rep("Natural Materials", 8),
    rep("Elastomers", 8),
    rep("Foams", 8)
  ),
  !!DENSITY := c(
    2700, 7850, 7900, 4500, 8900, 1770, 8900, 19300, 8500, 6600, 11340,
    2500, 2230, 3900, 3200, 3200, 5700, 2200, 1800,
    960, 900, 1200, 1140, 1250, 1050, 1400, 1200, 1050, 2200,
    1600, 1550, 2000, 1400, 2900, 2000, 2400, 1800,
    700, 700, 500, 150, 180, 600, 720, 450,
    920, 1200, 1230, 1100, 920, 860, 1000, 940,
    50, 100, 400, 35, 100, 60, 130, 40
  ),
  !!MODULUS := c(
    70, 210, 200, 116, 120, 45, 214, 411, 100, 83, 16,
    70, 64, 380, 420, 310, 200, 73, 27,
    0.9, 1.5, 3.2, 2.8, 3.5, 3.2, 3.0, 2.4, 2.3, 0.5,
    150, 60, 35, 80, 180, 200, 30, 20,
    12, 20, 9, 4, 0.03, 8, 14, 10,
    0.002, 0.007, 0.004, 0.02, 0.001, 0.005, 0.004, 0.003,
    0.007, 0.03, 0.5, 0.01, 0.08, 0.03, 0.25, 0.02
  ),
  !!LANDMARK := .data[[MATERIAL]] %in% c(
    "Tungsten", "Alumina", "Balsa", "Cork", "Natural rubber", "PTFE"
  )
)

# Plot
df <- df |> mutate(across(all_of(FAMILY), \(v) factor(v, levels = unique(v))))

# Regions: convex hull of each family's points, padded by a small margin (in decades) all around
PAD_X <- 0.07
PAD_Y <- 0.2
ring <- seq(0, 2 * pi, length.out = 17)[-17]
hull_data <- df |>
  filter(is.finite(.data[[DENSITY]]), is.finite(.data[[MODULUS]])) |>
  group_by(.data[[FAMILY]]) |>
  reframe(
    lx = rep(log10(.data[[DENSITY]]), each = length(ring)) + PAD_X * cos(ring),
    ly = rep(log10(.data[[MODULUS]]), each = length(ring)) + PAD_Y * sin(ring)
  ) |>
  group_by(.data[[FAMILY]]) |>
  slice(chull(lx, ly)) |>
  ungroup() |>
  mutate(!!DENSITY := 10^lx, !!MODULUS := 10^ly)

# Family labels: placed by hand in open space beside their own region (density, modulus)
label_data <- tibble::tribble(
  ~family,             ~label_x, ~label_y,
  "Metals",              12000,   1500,
  "Ceramics",             3500,   2000,
  "Polymers",             5000,    1.5,
  "Composites",            450,    150,
  "Natural Materials",      45,     12,
  "Elastomers",            220,  0.0007,
  "Foams",                  25,   0.15
)
names(label_data)[1] <- FAMILY
label_data[[FAMILY]] <- factor(label_data[[FAMILY]], levels = levels(df[[FAMILY]]))

# Guide line: E/rho = constant (slope 1 on log-log), spanning the data's density range
guide_df <- data.frame(density = range(df[[DENSITY]]) * c(0.8, 1.15))
guide_df$modulus <- guide_df$density * STIFFNESS_RATIO

# Whole decades inside the axis range
decade_breaks <- function(lim) 10^seq(ceiling(log10(lim[1])), floor(log10(lim[2])))

family_colors <- rep_len(IMPRINT_PALETTE, nlevels(df[[FAMILY]]))

plot_title <- "scatter-ashby-material · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[DENSITY]], y = .data[[MODULUS]])) +
  # Guide line (drawn first, behind all data)
  geom_line(
    data        = guide_df,
    aes(x = density, y = modulus),
    color       = INK_MUTED,
    linewidth   = 0.45,
    linetype    = "dashed",
    alpha       = 0.55,
    inherit.aes = FALSE
  ) +
  # Note above the line's right end, clear of the stroke
  annotate(
    "text",
    x = max(guide_df$density), y = max(guide_df$modulus) * 1.5,
    label  = "E/ρ = const",
    color  = INK_MUTED,
    size   = 2.8,
    hjust  = 1,
    vjust  = 0
  ) +
  # Filled convex hull regions
  geom_polygon(
    data  = hull_data,
    aes(fill = .data[[FAMILY]], group = .data[[FAMILY]]),
    alpha = 0.22,
    color = NA
  ) +
  # Hull border outlines
  geom_polygon(
    data      = hull_data,
    aes(color = .data[[FAMILY]], group = .data[[FAMILY]]),
    fill      = NA,
    linewidth = 0.55,
    alpha     = 0.75
  ) +
  # Individual data points
  geom_point(
    aes(color = .data[[FAMILY]]),
    size  = 2.1,
    alpha = 0.88
  ) +
  # Landmark materials named beside their points, tick-label size
  geom_text(
    data  = filter(df, .data[[LANDMARK]]),
    aes(x = .data[[DENSITY]] * 1.12, label = .data[[MATERIAL]]),
    color = INK_SOFT,
    size  = 2.8,
    hjust = 0
  ) +
  # Family labels above their regions
  geom_label(
    data          = label_data,
    aes(x = label_x, y = label_y, label = .data[[FAMILY]], color = .data[[FAMILY]]),
    inherit.aes = FALSE,
    fill          = ELEVATED_BG,
    size          = 3.1,
    fontface      = "bold",
    vjust         = 0,
    linewidth     = 0.2,
    label.padding = unit(0.15, "lines"),
    show.legend   = FALSE
  ) +
  scale_x_log10(
    breaks = decade_breaks,
    labels = scales::label_comma(),
    expand = expansion(mult = c(0.08, 0.12))
  ) +
  scale_y_log10(
    breaks = decade_breaks,
    labels = scales::label_comma(accuracy = 0.001, drop0trailing = TRUE),
    expand = expansion(mult = c(0.08, 0.12))
  ) +
  scale_color_manual(values = family_colors) +
  scale_fill_manual(values  = family_colors) +
  labs(
    x     = "Density  (kg/m³)",
    y     = "Young's Modulus  (GPa)",
    title = plot_title
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.title       = element_text(color = INK,      size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    axis.line        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks       = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title       = element_text(color = INK, size = 12,
                                    margin = margin(b = 10, unit = "pt")),
    legend.position  = "none",
    plot.margin      = margin(t = 20, r = 35, b = 15, l = 20, unit = "pt")
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
