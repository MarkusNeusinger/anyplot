#' anyplot.ai
#' map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-28

library(ggplot2)
library(dplyr)
library(ragg)

set.seed(42)

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ----
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# --- Imprint continuous ramp (fields: coloured cells fill the plot) ----------
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
REGION <- "State"                    # role: category
VALUE  <- "Per-capita income ($k)"   # role: value
ROW    <- "Grid row"                 # role: y (0-indexed from top)
COL    <- "Grid column"              # role: x (0-indexed from left)

# Data: US state tile grid + approximate per-capita income by state (illustrative values). Replace this block with
# your own table, for example df <- read.csv("tiles.csv", check.names = FALSE)
set.seed(42)
state_grid <- tibble::tribble(
  ~region, ~value, ~row, ~col,
  "AK", 45, 0, 0,   "ME", 44, 0, 10,
  "WA", 55, 1, 0,   "MT", 43, 1, 2,   "ND", 49, 1, 3,   "MN", 52, 1, 4,   "WI", 47, 1, 5,
  "MI", 44, 1, 7,   "NY", 62, 1, 8,   "VT", 48, 1, 9,   "NH", 58, 1, 10,
  "OR", 49, 2, 0,   "ID", 41, 2, 1,   "WY", 53, 2, 2,   "SD", 49, 2, 3,   "IA", 47, 2, 4,
  "IL", 55, 2, 5,   "IN", 44, 2, 6,   "OH", 45, 2, 7,   "PA", 52, 2, 8,   "NJ", 66, 2, 9,
  "MA", 74, 2, 10,
  "CA", 60, 3, 0,   "NV", 46, 3, 1,   "UT", 48, 3, 2,   "CO", 59, 3, 3,   "NE", 52, 3, 4,
  "MO", 46, 3, 5,   "KY", 41, 3, 6,   "WV", 39, 3, 7,   "VA", 56, 3, 8,   "MD", 61, 3, 9,
  "CT", 72, 3, 10,
  "AZ", 45, 4, 1,   "NM", 40, 4, 2,   "KS", 49, 4, 3,   "AR", 40, 4, 5,   "TN", 46, 4, 6,
  "NC", 46, 4, 8,   "DE", 53, 4, 9,   "RI", 54, 4, 10,
  "TX", 52, 5, 2,   "OK", 43, 5, 3,   "LA", 42, 5, 4,   "MS", 38, 5, 5,   "AL", 41, 5, 6,
  "SC", 43, 5, 8,   "DC", 85, 5, 9,
  "HI", 52, 6, 0,   "GA", 47, 6, 7,
  "FL", 55, 7, 7
)
df <- tibble::tibble(
  !!REGION := state_grid$region,
  !!VALUE  := state_grid$value,
  !!ROW    := state_grid$row,
  !!COL    := state_grid$col
)

# --- Derived: subtitle extremes (national average + highest / lowest) ----------
vals       <- df[[VALUE]]
avg_value  <- round(mean(vals, na.rm = TRUE), 1)
top_idx    <- which.max(vals)
bottom_idx <- which.min(vals)

# Label colour follows the tile's darkness, using the same ramp as the fill
vmin <- min(vals, na.rm = TRUE)
vmax <- max(vals, na.rm = TRUE)
ramp <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)
tile_hex <- ramp((vals - vmin) / (vmax - vmin))
rgb_m <- grDevices::col2rgb(tile_hex) / 255
rgb_m <- ifelse(rgb_m <= 0.04045, rgb_m / 12.92, ((rgb_m + 0.055) / 1.055)^2.4)
luma  <- 0.2126 * rgb_m[1, ] + 0.7152 * rgb_m[2, ] + 0.0722 * rgb_m[3, ]

df <- df %>%
  mutate(
    label_color = if_else((luma + 0.05) / (0.011 + 0.05) > 1.05 / (luma + 0.05), "#1A1A17", "#FFFFFF")
  )

# --- Title (fontsize scales with title length, see plot-generator.md) -------
title_text <- "US Per-Capita Income by State · map-tilegrid · r · ggplot2 · anyplot.ai"
title_n <- nchar(title_text, type = "chars")
title_size <- max(8, round(12 * min(1, 67 / title_n)))

subtitle_text <- sprintf(
  "National average $%.0fk  ·  Highest: %s ($%.0fk)  ·  Lowest: %s ($%.0fk)",
  avg_value, df[[REGION]][top_idx], vals[top_idx],
  df[[REGION]][bottom_idx], vals[bottom_idx]
)

# --- Plot ---------------------------------------------------------------------
p <- ggplot(df, aes(x = .data[[COL]], y = -.data[[ROW]])) +
  geom_tile(aes(fill = .data[[VALUE]]), color = PAGE_BG, linewidth = 1.2,
            width = 0.88, height = 0.88) +
  geom_text(aes(label = .data[[REGION]], color = label_color), size = 3.4,
            fontface = "bold") +
  scale_fill_gradientn(colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
                       name = VALUE,
                       guide = guide_colorbar(title.position = "top",
                                              barwidth  = grid::unit(0.35, "cm"),
                                              barheight = grid::unit(3.2, "cm"),
                                              frame.colour  = INK_SOFT,
                                              frame.linewidth = 0.3,
                                              ticks.colour  = INK_SOFT)) +
  scale_color_identity() +
  coord_fixed(ratio = 1, clip = "off") +
  labs(title = title_text, subtitle = subtitle_text) +
  theme_void(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    plot.title          = element_text(color = INK, size = title_size,
                                        hjust = 0.5,
                                        margin = margin(b = 6)),
    plot.subtitle       = element_text(color = INK_SOFT, size = 9,
                                        hjust = 0.5,
                                        margin = margin(b = 16)),
    legend.position     = "right",
    legend.background   = element_rect(fill = ELEVATED_BG, color = NA, linewidth = 0),
    legend.title        = element_text(color = INK, size = 10),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.key.height   = grid::unit(1.1, "cm"),
    plot.margin         = margin(t = 20, r = 30, b = 20, l = 30)
  )

# --- Save (both themes, ragg device, see prompts/library/ggplot2.md) --------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
