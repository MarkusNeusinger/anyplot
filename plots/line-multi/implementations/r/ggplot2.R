#' anyplot.ai
#' line-multi: Multi-Line Comparison Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-05

library(ggplot2)
library(dplyr)
library(ragg)
library(scales)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
LINETYPES <- c("solid", "dashed", "dotted", "dotdash", "longdash", "twodash", "12345678", "F1")

# Seasonal temperature with daily noise
seasonal <- function(day, peak_day, amplitude, mean_temp, noise_sd) {
  mean_temp + amplitude * sin(2 * pi * (day - peak_day) / 365) +
    rnorm(length(day), 0, noise_sd)
}

# Centered rolling mean, window shrinks at the edges
roll_mean <- function(x, k = 7) {
  n <- length(x)
  sapply(seq_len(n), function(i) mean(x[max(1, i - k):min(n, i + k)]))
}

# Columns: set these to your table's column names
DAY  <- "Day of Year"      # role: x
TEMP <- c("Temperature (°C)") # role: y
CITY <- "City"             # role: series

# Data: replace this block with your own table, for example df <- read.csv("temps.csv", check.names = FALSE)
set.seed(42)
day_of_year <- 1:365
df <- tibble::tibble(
  !!DAY  := rep(day_of_year, times = 4),
  !!CITY := rep(c("Reykjavik", "Berlin", "Marrakech", "Nairobi"), each = length(day_of_year)),
  !!TEMP := c(
    roll_mean(seasonal(day_of_year, 200, 6.5, 5, 1.4)),
    roll_mean(seasonal(day_of_year, 200, 10.5, 10, 1.6)),
    roll_mean(seasonal(day_of_year, 200, 9.5, 20, 1.5)),
    roll_mean(seasonal(day_of_year, 60, 2.0, 20, 1.0))
  )
)

# Plot: reads only df and the constants above
title_text <- "Average City Temperatures · line-multi · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * min(1, 67 / nchar(title_text)))
df[[CITY]] <- factor(df[[CITY]], levels = unique(df[[CITY]]))
n_series <- n_distinct(df[[CITY]])
month_breaks <- c(1, 91, 182, 274, 365)

p <- ggplot(df, aes(x = .data[[DAY]], y = .data[[TEMP]], color = .data[[CITY]], linetype = .data[[CITY]])) +
  geom_line(linewidth = 1.3) +
  scale_color_manual(values = IMPRINT_PALETTE[seq_len(n_series)]) +
  scale_linetype_manual(values = LINETYPES[seq_len(n_series)]) +
  scale_x_continuous(
    breaks = month_breaks,
    labels = c("Jan", "Apr", "Jul", "Oct", "Dec")[seq_along(month_breaks)]
  ) +
  labs(title = title_text, x = DAY, y = TEMP, color = CITY, linetype = CITY) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.25),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = title_fontsize),
    legend.background  = element_blank(),
    legend.key         = element_blank(),
    legend.key.width   = unit(2.2, "lines"),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.position    = "right"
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
