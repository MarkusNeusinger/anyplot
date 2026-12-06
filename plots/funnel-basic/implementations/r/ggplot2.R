#' anyplot.ai
#' funnel-basic: Basic Funnel Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)

# Columns: set these to your table's column names
STAGE <- "Stage"   # role: stage
VALUE <- "Applicants"  # role: value

# Data: HR recruitment funnel. Replace this block with your own table, for example df <- read.csv("funnel.csv", check.names = FALSE)
df <- tibble::tibble(
  !!STAGE := c("Applications", "Screened", "Interviewed", "Offer Extended", "Hired"),
  !!VALUE := c(4200, 2600, 1450, 680, 340)
)

# Plot: reads only df and the constants above
n <- nrow(df)
stage_names <- as.character(df[[STAGE]])
value <- df[[VALUE]]
stage <- factor(stage_names, levels = stage_names)

# Each trapezoid narrows from its own value at the top to the next stage's
# value at the bottom; the final stage is a flat-bottomed rectangle.
half_width <- (value / value[1]) * 0.95

funnel_df <- bind_rows(lapply(seq_len(n), function(i) {
  top <- half_width[i]
  bottom <- if (i < n) half_width[i + 1] else half_width[i]
  y_top <- n - i + 1
  y_bot <- n - i
  tibble(
    stage = stage[i],
    x = c(-top, top, bottom, -bottom),
    y = c(y_top, y_top, y_bot, y_bot)
  )
}))

label_x <- max(half_width) + 0.35

# Thin leader line from each trapezoid's right edge to its label block, so
# the gap between funnel and text reads as an intentional connector.
leaders_df <- tibble(
  stage = stage,
  x_start = (half_width + c(half_width[-1], half_width[n])) / 2,
  x_end = label_x - 0.06,
  y = n - seq_len(n) + 0.5
)

labels_df <- tibble(
  stage = stage,
  x = label_x,
  y_name = n - seq_len(n) + 0.62,
  y_value = n - seq_len(n) + 0.38,
  name_text = stage_names,
  value_text = sprintf("%s (%.0f%%)", format(value, big.mark = ",", trim = TRUE), value / value[1] * 100)
)

title_text <- "funnel-basic · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  geom_polygon(
    data = funnel_df,
    aes(x = x, y = y, group = stage, fill = stage),
    color = PAGE_BG, linewidth = 0.6
  ) +
  geom_segment(
    data = leaders_df,
    aes(x = x_start, xend = x_end, y = y, yend = y),
    color = INK_SOFT, linewidth = 0.35, alpha = 0.6
  ) +
  geom_text(
    data = labels_df,
    aes(x = x, y = y_name, label = name_text),
    hjust = 0, size = 3.6, fontface = "bold", color = INK
  ) +
  geom_text(
    data = labels_df,
    aes(x = x, y = y_value, label = value_text),
    hjust = 0, size = 3.2, color = INK_SOFT
  ) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, n)) +
  coord_cartesian(xlim = c(-1.0, label_x + 0.75), ylim = c(0, n), expand = FALSE) +
  labs(title = title_text) +
  theme_void(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title = element_text(color = INK, size = 12, hjust = 0.5, margin = margin(b = 14)),
    legend.position = "none",
    plot.margin = margin(t = 18, r = 24, b = 18, l = 24)
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot = p,
  device = ragg::agg_png,
  width = 8,
  height = 4.5,
  units = "in",
  dpi = 400
)
