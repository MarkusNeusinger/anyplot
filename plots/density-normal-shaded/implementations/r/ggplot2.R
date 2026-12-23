#' anyplot.ai
#' density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 89/100 | Created: 2026-12-23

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

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: the distribution the curve is drawn from and the service target
MEAN   <- 9    # mean ambulance response time (min)
SD     <- 2    # standard deviation (min)
TARGET <- 12   # response-time target (min); calls slower than this miss it

# Columns: set these to your table's column names
RESPONSE <- "Response time (min)"   # role: x
DENSITY  <- "Probability density"   # role: density

# Data: replace this block with your own table, for example df <- read.csv("curve.csv", check.names = FALSE)
grid <- sort(unique(c(seq(MEAN - 4 * SD, MEAN + 4 * SD, length.out = 321), TARGET)))
df <- tibble::tibble(
  !!RESPONSE := grid,
  !!DENSITY  := dnorm(grid, mean = MEAN, sd = SD)
)

# Plot: reads only df and the constants above
df <- df |> filter(!is.na(.data[[RESPONSE]]), !is.na(.data[[DENSITY]])) |> arrange(.data[[RESPONSE]])
tail_df  <- df |> filter(.data[[RESPONSE]] >= TARGET)
p_miss   <- pnorm(TARGET, mean = MEAN, sd = SD, lower.tail = FALSE)
peak     <- max(df[[DENSITY]], na.rm = TRUE)
x_range  <- range(df[[RESPONSE]], na.rm = TRUE)
target_y <- if (nrow(tail_df) > 0) tail_df[[DENSITY]][1] else 0

sd_steps  <- -4:4
sd_breaks <- MEAN + sd_steps * SD
keep      <- sd_breaks >= x_range[1] & sd_breaks <= x_range[2]
sd_names  <- ifelse(sd_steps == 0, "μ", sprintf("%+dσ", sd_steps))
sd_labels <- sprintf("%s\n%s", format(sd_breaks), sd_names)

label_text <- sprintf(
  "P(response > %s min) = %.3f\n%.1f%% of calls miss the target",
  format(TARGET), p_miss, 100 * p_miss
)

plot_title <- "Ambulance Response Times · density-normal-shaded · r · ggplot2 · anyplot.ai"
title_size <- round(12 * min(1, 67 / nchar(plot_title)))

p <- ggplot(df, aes(x = .data[[RESPONSE]], y = .data[[DENSITY]])) +
  geom_area(fill = alpha(INK_SOFT, 0.10), color = NA) +
  geom_area(data = tail_df, fill = IMPRINT_PALETTE[1], alpha = 0.65, color = NA) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.1) +
  annotate("segment", x = TARGET, xend = TARGET, y = 0, yend = peak * 0.62,
           color = INK_SOFT, linewidth = 0.5, linetype = "dashed") +
  annotate("text", x = TARGET + 0.1 * SD, y = peak * 0.60, label = sprintf("%s-min target", format(TARGET)),
           color = INK, size = 3.2, hjust = 0, vjust = 0.5) +
  annotate("segment", x = TARGET + 0.9 * SD, xend = TARGET + 0.3 * SD,
           y = peak * 0.37, yend = target_y * 0.4,
           color = INK_SOFT, linewidth = 0.4,
           arrow = arrow(length = unit(0.08, "in"), type = "closed")) +
  annotate("label", x = x_range[2], y = peak * 0.44, label = label_text,
           hjust = 1, vjust = 0.5, size = 3.2, color = INK, fill = ELEVATED_BG,
           linewidth = 0, lineheight = 1.1, label.padding = unit(0.08, "in")) +
  scale_x_continuous(breaks = sd_breaks[keep], labels = sd_labels[keep],
                     expand = expansion(mult = c(0.01, 0.01))) +
  scale_y_continuous(limits = c(0, peak * 1.08), expand = expansion(mult = c(0, 0))) +
  labs(x = RESPONSE, y = DENSITY, title = plot_title,
       subtitle = sprintf("Normal model: mean %s min, standard deviation %s min; shaded area = upper tail beyond the target",
                          format(MEAN), format(SD))) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks.x       = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = title_size),
    plot.subtitle      = element_text(color = INK_SOFT, size = 8.5, margin = margin(b = 8)),
    plot.margin        = margin(14, 20, 12, 14)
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
