#' anyplot.ai
#' pictogram-basic: Pictogram Chart (Isotype Visualization)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-03

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
FRUIT      <- "Fruit"                       # role: category
PRODUCTION <- "Production (thousand tons)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("fruit.csv", check.names = FALSE)
df <- tibble::tibble(
  !!FRUIT      := c("Apples", "Grapes", "Oranges", "Mangoes", "Strawberries"),
  !!PRODUCTION := c(38, 31, 24, 19, 12)
)

# Plot: reads only df and the constants above
# A row without a value has no icons to draw
df <- df[!is.na(df[[PRODUCTION]]), ]
n_rows <- nrow(df)
unit_raw <- max(df[[PRODUCTION]], na.rm = TRUE) / 8
unit_mag <- 10^floor(log10(unit_raw))
steps    <- c(1, 2, 5, 10) * unit_mag
ICON_UNIT <- steps[which(steps >= unit_raw - 1e-9)[1]]  # 1 icon = a round number of units, at most 8 icons per row
n_max <- ceiling(max(df[[PRODUCTION]], na.rm = TRUE) / ICON_UNIT)

# Imprint colors in descending value order (highest -> brand green)
rank_order <- order(df[[PRODUCTION]], decreasing = TRUE)
color_map <- setNames(IMPRINT_PALETTE[seq_len(n_rows)], df[[FRUIT]][rank_order])

# Factor levels: ascending value -> bottom-to-top y-axis order
cat_levels <- df[[FRUIT]][order(df[[PRODUCTION]])]

# Icon grid: one row per (category x icon slot)
icons <- do.call(rbind, lapply(seq_len(n_rows), function(i) {
  v    <- df[[PRODUCTION]][i]
  nf   <- floor(v / ICON_UNIT)
  frac <- (v / ICON_UNIT) - nf
  hp   <- frac > 0.05
  n_empty <- n_max - nf - as.integer(hp)

  data.frame(
    category   = df[[FRUIT]][i],
    icon_col   = seq_len(n_max),
    icon_type  = c(rep("full", nf), if (hp) "partial", rep("empty", n_empty)),
    fill_alpha = c(rep(1.0, nf), if (hp) frac, rep(0.0, n_empty)),
    stringsAsFactors = FALSE
  )
}))
icons$category <- factor(icons$category, levels = cat_levels)
icon_parts <- split(icons, icons$icon_type)

# Focal emphasis: the top category
top_cat   <- df[[FRUIT]][rank_order[1]]
ratio_str <- sprintf("%.1f", max(df[[PRODUCTION]], na.rm = TRUE) / min(df[[PRODUCTION]], na.rm = TRUE))
subtitle  <- paste0(top_cat, " leads at ", max(df[[PRODUCTION]], na.rm = TRUE), " kt — ",
                    ratio_str, "× the smallest category")

# Value labels: exact totals right of the last icon column
label_df <- data.frame(
  category = factor(df[[FRUIT]], levels = cat_levels),
  x_pos    = n_max + 0.75,
  label    = paste0(df[[PRODUCTION]], " kt"),
  fontface = ifelse(df[[FRUIT]] == top_cat, "bold", "plain"),
  stringsAsFactors = FALSE
)

p <- ggplot() +
  # Background rings for all icon slots
  geom_point(
    data  = icons,
    aes(x = icon_col, y = category),
    shape = 1, size = 5, color = INK_MUTED, stroke = 0.6
  ) +
  # Full icons
  geom_point(
    data  = icon_parts$full,
    aes(x = icon_col, y = category, color = category),
    shape = 19, size = 5
  ) +
  # Partial icons: alpha-faded to indicate fractional unit
  geom_point(
    data  = icon_parts$partial,
    aes(x = icon_col, y = category, color = category, alpha = fill_alpha),
    shape = 19, size = 5
  ) +
  # Exact value labels at row end; top category bolded for focal emphasis
  geom_text(
    data  = label_df,
    aes(x = x_pos, y = category, label = label, fontface = fontface),
    hjust = 0, color = INK_SOFT, size = 3.5
  ) +
  scale_alpha_identity() +
  scale_color_manual(values = color_map) +
  scale_x_continuous(
    limits = c(0.3, n_max + 2.1),
    expand = expansion(mult = 0)
  ) +
  labs(
    title    = "pictogram-basic · r · ggplot2 · anyplot.ai",
    subtitle = subtitle,
    caption  = paste0("Each ● represents ", ICON_UNIT,
                      " thousand tons  |  faded icon = partial unit")
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid       = element_blank(),
    axis.title       = element_blank(),
    axis.text.x      = element_blank(),
    axis.text.y      = element_text(color = INK, size = 10, hjust = 1,
                                    margin = margin(r = 6)),
    axis.ticks       = element_blank(),
    plot.title       = element_text(color = INK, size = 12, hjust = 0, face = "bold",
                                    margin = margin(b = 4)),
    plot.subtitle    = element_text(color = INK_SOFT, size = 9, hjust = 0,
                                    margin = margin(b = 14)),
    plot.caption     = element_text(color = INK_MUTED, size = 9, hjust = 0,
                                    margin = margin(t = 12)),
    legend.position  = "none",
    plot.margin      = margin(22, 20, 16, 22, "pt")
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
