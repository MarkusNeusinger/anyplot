#' anyplot.ai
#' ridgeline-basic: Basic Ridgeline Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-07-25

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp for marks (stops per theme): ridges run in month order
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
MONTH       <- "Month"             # role: group
TEMPERATURE <- "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("temperatures.csv", check.names = FALSE)
set.seed(42)
seasonal_mean <- c(2, 4, 8, 13, 18, 23, 26, 25, 20, 14, 8, 3)
seasonal_sd   <- c(3.2, 3.0, 3.4, 3.6, 3.2, 2.8, 2.6, 2.6, 3.0, 3.2, 3.4, 3.2)
df <- tibble::tibble(
  !!MONTH       := factor(rep(month.abb, each = 180), levels = month.abb),
  !!TEMPERATURE := rnorm(12 * 180, mean = rep(seasonal_mean, each = 180), sd = rep(seasonal_sd, each = 180))
)

# Plot: reads only df and the constants above
# Per-group density curves, computed natively (ggridges is unavailable)
groups <- levels(df[[MONTH]])
ridge_curves <- df %>%
  group_by(.data[[MONTH]]) %>%
  reframe(
    x = density(.data[[TEMPERATURE]], n = 256, adjust = 1.2, na.rm = TRUE)$x,
    y = density(.data[[TEMPERATURE]], n = 256, adjust = 1.2, na.rm = TRUE)$y
  ) %>%
  mutate(idx = as.integer(.data[[MONTH]]))

spacing <- 1
scale_h <- spacing / max(ridge_curves$y) * 1.65

ridge_curves <- ridge_curves %>%
  mutate(
    baseline = idx * spacing,
    ymax     = baseline + y * scale_h,
    # Earlier months draw last so they sit in front of the ridges behind them.
    z        = factor(.data[[MONTH]], levels = rev(groups))
  )

plot_title     <- "Monthly Temperatures · ridgeline-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * min(1, 67 / nchar(plot_title)))

p <- ggplot(ridge_curves) +
  geom_ribbon(
    aes(x = x, ymin = baseline, ymax = ymax, group = z, fill = idx),
    colour = PAGE_BG, linewidth = 0.6
  ) +
  scale_fill_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values, guide = "none") +
  scale_y_continuous(breaks = spacing * seq_along(groups), labels = groups) +
  labs(title = plot_title, x = TEMPERATURE, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid         = element_blank(),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title.x       = element_text(color = INK, size = 10),
    axis.title.y       = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = title_fontsize),
    plot.margin        = margin(12, 20, 10, 10)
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
