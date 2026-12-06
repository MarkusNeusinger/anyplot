#' anyplot.ai
#' slope-basic: Basic Slope Chart (Slopegraph)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-25

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)

# --- Theme tokens (Imprint palette) -------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
ENTITY      <- "Product line"  # role: entity
START_VALUE <- "Q1 2024"       # role: value_start
END_VALUE   <- "Q4 2024"       # role: value_end

# Data: replace this block with your own table, for example df <- read.csv("sales.csv", check.names = FALSE)
# Quarterly sales ($ thousands) for an outdoor-gear product line, Q1 vs Q4.
set.seed(42)
df <- tibble::tibble(
  !!ENTITY      := c(
    "Alpine Tent", "Ridge Boots", "Trail Runner", "Peak Headlamp",
    "Glacier Jacket", "Summit Pack", "Canyon Hydration", "Basecamp Stove"
  ),
  !!START_VALUE := c(85, 135, 185, 230, 275, 325, 375, 430),
  !!END_VALUE   := c(240, 145, 330, 195, 425, 285, 380, 475)
)

# Plot: reads only df and the constants above
sales_long <- df %>%
  mutate(direction = factor(
    if_else(.data[[END_VALUE]] > .data[[START_VALUE]], "Increased", "Decreased"),
    levels = c("Increased", "Decreased")
  )) %>%
  pivot_longer(
    cols      = all_of(c(START_VALUE, END_VALUE)),
    names_to  = "period",
    values_to = "value"
  ) %>%
  mutate(
    x     = if_else(period == START_VALUE, 1, 2),
    label = if_else(
      x == 1,
      sprintf("%s   %s", .data[[ENTITY]], dollar(value, suffix = "K")),
      sprintf("%s   %s", dollar(value, suffix = "K"), .data[[ENTITY]])
    )
  )

p <- ggplot(sales_long, aes(x = x, y = value, group = .data[[ENTITY]], color = direction)) +
  geom_line(aes(linetype = direction), linewidth = 1.1) +
  geom_point(size = 3) +
  geom_text(
    data = filter(sales_long, x == 1), aes(label = label),
    hjust = 1, nudge_x = -0.06, size = 3, show.legend = FALSE
  ) +
  geom_text(
    data = filter(sales_long, x == 2), aes(label = label),
    hjust = 0, nudge_x = 0.06, size = 3, show.legend = FALSE
  ) +
  scale_x_continuous(
    breaks = c(1, 2),
    labels = c(START_VALUE, END_VALUE),
    limits = c(0.35, 2.65),
    expand = c(0, 0)
  ) +
  scale_color_manual(
    name   = "Change",
    values = c("Increased" = IMPRINT_PALETTE[1], "Decreased" = IMPRINT_PALETTE[5])
  ) +
  scale_linetype_manual(
    name   = "Change",
    values = c("Increased" = "solid", "Decreased" = "22")
  ) +
  labs(
    title = "slope-basic · r · ggplot2 · anyplot.ai",
    x     = NULL,
    y     = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_blank(),
    axis.text.y       = element_blank(),
    axis.ticks        = element_blank(),
    axis.text.x       = element_text(color = INK, size = 10, face = "bold"),
    plot.title        = element_text(color = INK, size = 12),
    legend.position   = "bottom",
    legend.key.width  = unit(1.6, "cm"),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    plot.margin       = margin(t = 10, r = 65, b = 10, l = 65)
  )

# --- Save ---------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
