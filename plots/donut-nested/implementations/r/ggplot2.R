#' anyplot.ai
#' donut-nested: Nested Donut Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(scales)
library(ragg)

# --- Theme tokens -------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: parents take positions in order of their total
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LABEL_THRESHOLD <- 0.06  # children below this share of the total are named in the legend only

# Columns: set these to your table's column names
LEVEL_1 <- "Business unit"                  # role: level_1
LEVEL_2 <- "Region"                         # role: level_2
VALUE   <- "Quarterly revenue ($M)"         # role: value

# Data: replace this block with your own table, for example df <- read.csv("revenue.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!LEVEL_1 := c(rep("Enterprise", 3), rep("Consumer", 4), rep("Public Sector", 2), rep("SMB", 2)),
  !!LEVEL_2 := c("North America", "Europe", "Asia-Pacific",
                 "North America", "Europe", "Asia-Pacific", "Latin America",
                 "Federal", "State/Local",
                 "North America", "Europe"),
  !!VALUE   := c(420, 310, 190, 380, 240, 175, 95, 300, 180, 260, 150)
)

# Plot: reads only df and the constants above
parent_totals <- df %>%
  group_by(.data[[LEVEL_1]]) %>%
  summarise(total = sum(.data[[VALUE]]), .groups = "drop") %>%
  arrange(desc(total))
parent_levels <- parent_totals[[LEVEL_1]]
parent_colors <- setNames(IMPRINT_PALETTE[seq_along(parent_levels)], parent_levels)

df <- df %>%
  mutate(parent = factor(.data[[LEVEL_1]], levels = parent_levels)) %>%
  arrange(parent)

# Consistent color family per parent: same hue, lighter tint for each child
tint_family <- function(base_hex, n) {
  ramp <- colour_ramp(c(base_hex, "#FFFFFF"))
  ramp(seq(0, 0.55, length.out = n))
}

total_value <- sum(df[[VALUE]])

# Ring geometry (radial extents as x, cumulative value as y)
HOLE           <- 1.3
INNER_XMAX     <- HOLE + 0.8
OUTER_XMIN     <- INNER_XMAX + 0.1
OUTER_XMAX     <- OUTER_XMIN + 0.9
CHILD_LABEL_X  <- OUTER_XMAX + 0.25
PARENT_LABEL_X <- CHILD_LABEL_X + 0.65

# Text anchored outside the ring grows away from it: hjust/vjust follow the segment angle
away_hjust <- function(ymid) 0.5 - 0.5 * sin(2 * pi * ymid / total_value)
away_vjust <- function(ymid) 0.5 - 0.5 * cos(2 * pi * ymid / total_value)

parent_df <- parent_totals %>%
  mutate(
    color = parent_colors[.data[[LEVEL_1]]],
    ymax  = cumsum(total),
    ymin  = lag(ymax, default = 0),
    ymid  = (ymin + ymax) / 2,
    label = sprintf("%s\n%.0f%%", .data[[LEVEL_1]], 100 * total / total_value)
  )

child_df <- df %>%
  group_by(parent) %>%
  mutate(color = tint_family(parent_colors[[as.character(parent[1])]], n())) %>%
  ungroup() %>%
  mutate(
    ymax  = cumsum(.data[[VALUE]]),
    ymin  = lag(ymax, default = 0),
    ymid  = (ymin + ymax) / 2,
    share = .data[[VALUE]] / total_value,
    label = ifelse(share >= LABEL_THRESHOLD, .data[[LEVEL_2]], NA_character_),
    legend_label = paste(.data[[LEVEL_1]], .data[[LEVEL_2]], sep = " · ")
  )

legend_df <- child_df %>% filter(is.na(label))
legend_colors <- setNames(legend_df$color, legend_df$legend_label)

p <- ggplot() +
  geom_rect(
    data = parent_df,
    aes(xmin = HOLE, xmax = INNER_XMAX, ymin = ymin, ymax = ymax, fill = color),
    color = PAGE_BG, linewidth = 0.35
  ) +
  geom_rect(
    data = child_df,
    aes(xmin = OUTER_XMIN, xmax = OUTER_XMAX, ymin = ymin, ymax = ymax, fill = color),
    color = PAGE_BG, linewidth = 0.35
  ) +
  scale_fill_identity() +
  geom_point(
    data = legend_df, aes(x = CHILD_LABEL_X, y = ymid, color = legend_label),
    size = 0, stroke = 0, alpha = 0, na.rm = TRUE
  ) +
  scale_color_manual(name = "Smaller segments", values = legend_colors) +
  guides(color = guide_legend(override.aes = list(size = 6, shape = 15, alpha = 1))) +
  geom_text(
    data = parent_df, aes(x = PARENT_LABEL_X, y = ymid, label = label),
    color = INK, size = 3.4, lineheight = 0.95, fontface = "bold", na.rm = TRUE
  ) +
  geom_text(
    data = child_df,
    aes(x = CHILD_LABEL_X, y = ymid, label = label, hjust = away_hjust(ymid), vjust = away_vjust(ymid)),
    color = INK_SOFT, size = 2.7, na.rm = TRUE
  ) +
  coord_polar(theta = "y", clip = "off") +
  scale_x_continuous(limits = c(0, PARENT_LABEL_X - 0.35), oob = scales::oob_keep) +
  labs(title = "Revenue by Business Unit · donut-nested · r · ggplot2 · anyplot.ai") +
  theme_void(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    plot.title         = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 4)),
    plot.margin        = margin(8, 8, 8, 8),
    legend.position    = "bottom",
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.margin      = margin(6, 10, 6, 10),
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8)
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
