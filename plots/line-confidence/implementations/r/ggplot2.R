#' anyplot.ai
#' line-confidence: Line Plot with Confidence Interval
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(tibble)
library(scales)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
DATE     <- "Forecast date"                # role: x
FORECAST <- "Daily active users"           # role: y
LOWER    <- "Lower bound (95% interval)"   # role: y_lower
UPPER    <- "Upper bound (95% interval)"   # role: y_upper

# Data: replace this block with your own table, for example df <- read.csv("forecast.csv", check.names = FALSE)
# 90-day daily-active-user forecast: growth trend plus weekly seasonality,
# with a 95% prediction interval that widens with the forecast horizon.
set.seed(42)
horizon <- seq_len(90)
forecast <- 48000 + 180 * horizon + 1400 * sin(2 * pi * horizon / 7) +
  rnorm(length(horizon), mean = 0, sd = 250)
standard_error <- 300 + 55 * sqrt(horizon)
df <- tibble::tibble(
  !!DATE     := as.Date("2026-09-05") + horizon,
  !!FORECAST := forecast,
  !!LOWER    := forecast - 1.96 * standard_error,
  !!UPPER    := forecast + 1.96 * standard_error
)

# Plot: reads only df and the constants above
# Highest day of the first weekly cycle, labelled above its own band.
first_cycle  <- df[seq_len(min(14, nrow(df))), ]
peak_row     <- first_cycle[which.max(first_cycle[[FORECAST]]), ]
y_span       <- diff(range(c(df[[LOWER]], df[[UPPER]]), na.rm = TRUE))
peak_label_y <- max(df[[UPPER]], na.rm = TRUE) + y_span * 0.05
peak_line_y0 <- min(df[[LOWER]], na.rm = TRUE)

# Interval width at the final horizon, drawn as an arrow with its value beside it.
last_row   <- df[nrow(df), ]
half_width <- (last_row[[UPPER]] - last_row[[LOWER]]) / 2

p <-ggplot(df, aes(x = .data[[DATE]])) +
  geom_ribbon(aes(ymin = .data[[LOWER]], ymax = .data[[UPPER]],
                  fill = "95% prediction interval"), alpha = 0.25) +
  geom_line(aes(y = .data[[FORECAST]], color = "Forecast mean"), linewidth = 1.1) +
  annotate("segment", x = peak_row[[DATE]], xend = peak_row[[DATE]],
           y = peak_line_y0, yend = peak_label_y, linetype = "dashed",
           color = INK_SOFT, linewidth = 0.4) +
  annotate("text", x = peak_row[[DATE]], y = peak_label_y, label = "Weekly peak",
           hjust = -0.1, vjust = 0.5, size = 3.2, color = INK_SOFT) +
  geom_segment(data = last_row,
               aes(x = .data[[DATE]], xend = .data[[DATE]],
                   y = .data[[LOWER]], yend = .data[[UPPER]]),
               inherit.aes = FALSE, color = INK, linewidth = 0.5,
               arrow = grid::arrow(ends = "both", length = grid::unit(0.05, "in"))) +
  annotate("text", x = last_row[[DATE]] + 1,
           y = (last_row[[LOWER]] + last_row[[UPPER]]) / 2,
           label = sprintf("95%% prediction interval:\n±%s", comma(round(half_width))),
           hjust = 0, vjust = 0.5, size = 3.2, color = INK, fontface = "italic") +
  scale_fill_manual(name = NULL, values = c("95% prediction interval" = BRAND)) +
  scale_color_manual(name = NULL, values = c("Forecast mean" = BRAND)) +
  scale_x_date(expand = expansion(mult = c(0.01, 0.33))) +
  scale_y_continuous(labels = label_comma(),
                     expand = expansion(mult = c(0.05, 0.1))) +
  coord_cartesian(clip = "off") +
  labs(
    title = "line-confidence · r · ggplot2 · anyplot.ai",
    x = DATE,
    y = FORECAST
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    axis.line          = element_line(color = INK_SOFT),
    plot.title         = element_text(color = INK, size = 12),
    legend.position    = "top",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key         = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8)
  )

# --- Save -----------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
