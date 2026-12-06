#' anyplot.ai
#' scatter-ashby-material: Ashby Material Selection Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-03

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
  "#009E73",  # 1 — brand green   (Metals)
  "#C475FD",  # 2 — lavender      (Ceramics)
  "#4467A3",  # 3 — blue          (Polymers)
  "#BD8233",  # 4 — ochre         (Composites)
  "#AE3030",  # 5 — matte red     (Elastomers)
  "#2ABCCD",  # 6 — cyan          (Foams)
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
MATERIAL <- "Material"            # role: material
FAMILY   <- "Family"              # role: family
DENSITY  <- "Density (kg/m³)"     # role: property_x
MODULUS  <- "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df <- read.csv("materials.csv", check.names = FALSE)
df <- tibble::tibble(
  !!MATERIAL := c(
    "Aluminum alloy", "Mild steel", "Stainless steel", "Titanium alloy",
    "Copper alloy", "Magnesium alloy", "Nickel alloy", "Tungsten",
    "Brass", "Zinc alloy",
    "Soda glass", "Borosilicate glass", "Alumina", "Silicon carbide",
    "Silicon nitride", "Zirconia", "Silica glass", "Dense graphite",
    "HDPE", "Polypropylene", "PMMA", "Nylon 66", "Epoxy resin",
    "Polystyrene", "PVC", "Polycarbonate",
    "CFRP (UD)", "GFRP", "Kevlar/epoxy", "Al/SiC composite",
    "Oak (parallel grain)", "Bamboo",
    "Natural rubber", "Silicone rubber", "Neoprene", "Polyurethane (soft)",
    "PS foam", "Rigid PU foam", "Aluminum foam", "Cork"
  ),
  !!FAMILY := c(
    rep("Metals", 10),
    rep("Ceramics", 8),
    rep("Polymers", 8),
    rep("Composites", 6),
    rep("Elastomers", 4),
    rep("Foams", 4)
  ),
  !!DENSITY := c(
    2700, 7850, 7900, 4500, 8900, 1770, 8900, 19300, 8500, 6600,
    2500, 2230, 3900, 3200, 3200, 5700, 2200, 1800,
    960, 900, 1200, 1140, 1250, 1050, 1400, 1200,
    1600, 2000, 1400, 2900, 600, 800,
    920, 1200, 1230, 1100,
    50, 100, 400, 120
  ),
  !!MODULUS := c(
    70, 210, 200, 116, 120, 45, 214, 411, 100, 83,
    70, 64, 380, 420, 310, 200, 73, 27,
    0.9, 1.5, 3.2, 2.8, 3.5, 3.2, 3.0, 2.4,
    150, 35, 80, 180, 12, 20,
    0.05, 0.007, 0.004, 0.02,
    0.007, 0.003, 0.5, 0.02
  )
)

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(FAMILY), \(v) factor(v, levels = unique(v))))

# Convex hulls computed on log-scale for accurate enclosure
hull_data <- df |>
  filter(is.finite(.data[[DENSITY]]), is.finite(.data[[MODULUS]])) |>
  group_by(.data[[FAMILY]]) |>
  slice(chull(log10(.data[[DENSITY]]), log10(.data[[MODULUS]]))) |>
  ungroup()

# Label positions — geometric mean per family
label_data <- df |>
  group_by(.data[[FAMILY]]) |>
  summarise(
    label_x = 10^mean(log10(.data[[DENSITY]])),
    label_y = 10^mean(log10(.data[[MODULUS]])),
    .groups = "drop"
  )

# Guide line: E/rho = constant (slope 1 on log-log) — lightweight stiffness direction,
# spanning the density range of the data and passing through the E/rho = 3e-5 GPa per kg/m^3 level
guide_x  <- range(df[[DENSITY]]) * c(1.4, 1.14)
guide_df <- tibble::tibble(x = guide_x, y = guide_x * 3e-5)

p <- ggplot(df, aes(x = .data[[DENSITY]], y = .data[[MODULUS]])) +
  # Guide line (drawn first, behind all data)
  geom_line(
    data        = guide_df,
    aes(x = x, y = y),
    color       = INK_MUTED,
    linewidth   = 0.45,
    linetype    = "dashed",
    alpha       = 0.55,
    inherit.aes = FALSE
  ) +
  annotate(
    "text",
    x = guide_x[2] * 0.68, y = guide_x[2] * 3e-5 * 0.02,
    label  = "E/ρ = const",
    color  = INK_MUTED,
    size   = 3.3,
    hjust  = 0,
    angle  = 0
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
  # Family labels inside regions
  geom_label(
    data          = label_data,
    aes(x = label_x, y = label_y, label = .data[[FAMILY]], color = .data[[FAMILY]]),
    fill          = ELEVATED_BG,
    size          = 3.3,
    fontface      = "bold",
    linewidth     = 0.2,
    label.padding = unit(0.15, "lines"),
    show.legend   = FALSE
  ) +
  scale_x_log10(
    labels = scales::label_comma(),
    expand = expansion(mult = c(0.08, 0.12))
  ) +
  scale_y_log10(
    labels = scales::label_comma(drop0trailing = TRUE),
    expand = expansion(mult = c(0.08, 0.12))
  ) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[FAMILY]]))) +
  scale_fill_manual(values  = rep_len(IMPRINT_PALETTE, nlevels(df[[FAMILY]]))) +
  labs(
    x     = DENSITY,
    y     = MODULUS,
    title = "scatter-ashby-material · r · ggplot2 · anyplot.ai"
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
