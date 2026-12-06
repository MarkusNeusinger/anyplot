#' anyplot.ai
#' bar-spine: Spine Plot for Two-Variable Proportions
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-09-27

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
SEGMENT_TEXT <- "#FFFDF6" # warm near-white, legible on both fills

# --- Constants ----------------------------------------------------------
# Semantic exception of the style guide: retained is good (green, position 1),
# churned is bad (red, position 5); other outcomes fall back to palette order.
SEMANTIC <- c(Retained = IMPRINT_PALETTE[1], Churned = IMPRINT_PALETTE[5])
MIN_LABEL_SHARE <- 0.06 # segments thinner than this stay unlabeled

# Columns: set these to your table's column names
TIER   <- "Subscription tier" # role: x_category
STATUS <- "Status"            # role: fill_category
COUNT  <- "Customers"         # role: count

# Data: replace this block with your own table, for example df <- read.csv("churn.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!TIER   := rep(c("Basic", "Standard", "Premium", "Enterprise"), each = 2),
  !!STATUS := rep(c("Retained", "Churned"), times = 4),
  !!COUNT  := c(816, 384, 738, 162, 460, 40, 288, 12)
)

# Plot: reads only df and the constants above
df <- df |> mutate(across(all_of(c(TIER, STATUS)), \(v) factor(v, levels = unique(v))))
status_levels <- levels(df[[STATUS]])
fill_colors <- setNames(
  ifelse(status_levels %in% names(SEMANTIC), SEMANTIC[status_levels], IMPRINT_PALETTE[seq_along(status_levels)]),
  status_levels
)

# Bar width = share of all customers in the tier; segment height = share of the tier
tier_totals <- df |>
  group_by(.data[[TIER]]) |>
  summarise(total = sum(.data[[COUNT]]), .groups = "drop") |>
  mutate(
    width = total / sum(total),
    xmax  = cumsum(width),
    xmin  = xmax - width,
    xmid  = (xmin + xmax) / 2
  )

spine_df <- df |>
  left_join(tier_totals, by = TIER) |>
  group_by(.data[[TIER]]) |>
  arrange(.data[[TIER]], .data[[STATUS]]) |>
  mutate(
    prop = .data[[COUNT]] / total,
    ymax = cumsum(prop),
    ymin = ymax - prop,
    ymid = (ymin + ymax) / 2
  ) |>
  ungroup()

# Boundary between the first and second status in each tier, connected across
# tiers as a structural reference line (not a data series).
retention_trend <- spine_df |>
  filter(.data[[STATUS]] == status_levels[1]) |>
  arrange(xmid)

# The subtitle states a trend only when the data shows it
rising <- isTRUE(all(diff(retention_trend$prop) > 0))
plot_subtitle <- if (rising) {
  sprintf(
    "%s share climbs steadily from %s to %s",
    status_levels[1], retention_trend[[TIER]][1], retention_trend[[TIER]][nrow(retention_trend)]
  )
} else {
  sprintf("%s share by %s", status_levels[1], tolower(TIER))
}

plot_title <- "Customer Retention by Subscription Tier · bar-spine · r · ggplot2 · anyplot.ai"
title_fontsize <- max(8, round(12 * 58 / nchar(plot_title)))

# Push each segment's percentage label away from the boundary marker instead
# of dead center, so the label never crowds the marker in thin segments.
label_df <- spine_df |>
  filter(prop > MIN_LABEL_SHARE) |>
  mutate(y_label = ifelse(.data[[STATUS]] == status_levels[1], ymin + prop * 0.35, ymin + prop * 0.65))

p <- ggplot(spine_df) +
  geom_rect(
    aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = .data[[STATUS]]),
    color = NA
  ) +
  geom_line(
    data = retention_trend,
    aes(x = xmid, y = ymax, group = 1),
    color = INK, linewidth = 0.5, linetype = "22", alpha = 0.85
  ) +
  geom_point(
    data = retention_trend,
    aes(x = xmid, y = ymax),
    shape = 21, size = 2.2, stroke = 0.8, color = INK, fill = PAGE_BG
  ) +
  geom_text(
    data = label_df,
    aes(x = xmid, y = y_label, label = percent(prop, accuracy = 1)),
    color = SEGMENT_TEXT, size = 3.2, fontface = "bold"
  ) +
  scale_fill_manual(values = fill_colors) +
  scale_x_continuous(
    breaks = tier_totals$xmid, labels = as.character(tier_totals[[TIER]]),
    expand = c(0, 0)
  ) +
  scale_y_continuous(
    labels = percent_format(accuracy = 1),
    expand = expansion(mult = c(0, 0.02))
  ) +
  labs(
    title = plot_title,
    subtitle = plot_subtitle,
    x = paste0(TIER, " (bar width ∝ ", tolower(COUNT), ")"),
    y = paste("Share of", tolower(COUNT)),
    fill = STATUS
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = title_fontsize, face = "bold"),
    plot.subtitle      = element_text(color = INK_SOFT, size = 9, face = "italic", margin = margin(t = 2, b = 6)),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    plot.margin        = margin(t = 5, r = 12, b = 5, l = 5)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
