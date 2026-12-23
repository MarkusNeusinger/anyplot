#' anyplot.ai
#' bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-23

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SEASON   <- "Field season"         # role: category
TRENCH   <- "Trench"               # role: group
MATERIAL <- "Material"             # role: component
FINDS    <- "Registered finds"     # role: value

# Data: replace this block with your own table, for example df <- read.csv("finds.csv", check.names = FALSE)
seasons   <- c("2021", "2022", "2023", "2024")
trenches  <- c("North", "Central", "South")
materials <- c("Pottery sherds", "Lithics", "Animal bone", "Metal", "Glass")
df <- tidyr::expand_grid(
  !!SEASON   := seasons,
  !!TRENCH   := trenches,
  !!MATERIAL := materials
) |>
  mutate(!!FINDS := c(
    # 2021: North, Central, South (pottery, lithics, bone, metal, glass)
    412, 96, 188, 20, 0,
    538, 71, 240, 24, 22,
    295, 133, 152, 18, 18,
    # 2022
    466, 104, 205, 21, 19,
    612, 82, 271, 31, 24,
    318, 147, 160, 19, 0,
    # 2023
    389, 88, 176, 27, 23,
    701, 95, 308, 44, 26,
    352, 161, 171, 20, 20,
    # 2024
    344, 79, 158, 23, 21,
    655, 90, 289, 39, 25,
    401, 182, 194, 20, 22
  ))

# Plot: reads only df and the constants above
df <- df |>
  mutate(across(all_of(c(SEASON, TRENCH, MATERIAL)), \(v) factor(v, levels = unique(v))))

segments <- df |> filter(!is.na(.data[[FINDS]]), .data[[FINDS]] > 0)

totals <- df |>
  group_by(.data[[SEASON]], .data[[TRENCH]]) |>
  summarise(total = sum(.data[[FINDS]], na.rm = TRUE), .groups = "drop")

y_top <- max(totals$total, na.rm = TRUE) * 1.08

p <- ggplot(segments, aes(x = .data[[TRENCH]], y = .data[[FINDS]], fill = .data[[MATERIAL]])) +
  geom_col(position = position_stack(reverse = TRUE), width = 0.94,
           color = PAGE_BG, linewidth = 0.1) +
  geom_text(data = totals, aes(x = .data[[TRENCH]], y = total, label = scales::comma(total)),
            inherit.aes = FALSE, vjust = -0.5, size = 2.6, color = INK_SOFT) +
  facet_wrap(vars(.data[[SEASON]]), nrow = 1, strip.position = "bottom") +
  scale_fill_manual(values = IMPRINT_PALETTE, drop = FALSE) +
  scale_y_continuous(limits = c(0, y_top), labels = scales::comma,
                     breaks = scales::breaks_pretty(n = 6),
                     expand = expansion(mult = c(0, 0))) +
  guides(fill = guide_legend(nrow = 1)) +
  labs(title = "Excavation Finds · bar-stacked-grouped · r · ggplot2 · anyplot.ai",
       x = paste(TRENCH, "within", tolower(SEASON)), y = FINDS, fill = MATERIAL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.spacing.x    = unit(0.9, "cm"),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title         = element_text(color = INK, size = 10),
    axis.title.x       = element_text(margin = margin(t = 6)),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    strip.placement    = "outside",
    strip.text         = element_text(color = INK, size = 10, face = "bold",
                                      margin = margin(t = 4, b = 2)),
    plot.title         = element_text(color = INK, size = 12, face = "bold",
                                      margin = margin(b = 10)),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.key.size    = unit(0.45, "cm"),
    legend.position    = "top",
    legend.justification = "left",
    legend.margin      = margin(4, 8, 4, 8),
    plot.margin        = margin(12, 14, 10, 12)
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
