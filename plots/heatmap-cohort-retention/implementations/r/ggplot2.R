#' anyplot.ai
#' heatmap-cohort-retention: Cohort Retention Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME         <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG       <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG   <- if (THEME == "light") "#FFFDF6" else "#242420"
INK           <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT      <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
ANYPLOT_AMBER <- "#DDCC77"

# Imprint sequential ramp for filled cells (style guide, "Continuous Data", fields)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
COHORT      <- "Signup cohort"      # role: cohort
PERIOD      <- "Months since signup" # role: period
PERIOD_UNIT <- "Month"               # tick label word, the step between cohorts
RETENTION   <- "Retention"          # role: retention_rate
COHORT_SIZE <- "Cohort size"        # role: cohort_size

# Data: replace this block with your own table, for example df <- read.csv("retention.csv", check.names = FALSE)
set.seed(42)
cohort_names <- c("Jan '24", "Feb '24", "Mar '24", "Apr '24", "May '24",
                  "Jun '24", "Jul '24", "Aug '24", "Sep '24", "Oct '24")
cohort_sizes <- c(1240L, 980L, 1120L, 1380L, 1050L, 1290L, 1480L, 1340L, 1180L, 1420L)
n_cohorts    <- length(cohort_names)

# Realistic retention decay: steep initial drop then gradual plateau
period_base  <- c(100.0, 61.5, 47.0, 38.5, 33.0, 29.5, 27.0, 25.0, 23.5, 22.0)

# Per-cohort quality offset (product improvements lift retention over time)
cohort_drift <- c(2.0, -1.5, 0.5, 3.0, -2.0, 1.0, 4.0, 2.5, -0.5, 1.5)

rows <- list()
for (i in seq_along(cohort_names)) {
  n_periods <- n_cohorts - i + 1L  # Jan: 10 periods, ..., Oct: 1 period
  prev_rate <- 100.0
  for (p in 0L:(n_periods - 1L)) {
    rate <- if (p == 0L) {
      100.0
    } else {
      raw <- period_base[p + 1L] + cohort_drift[i] + rnorm(1L, 0, 1.5)
      # Retention never rises from one period to the next
      min(prev_rate, max(8.0, min(95.0, raw)))
    }
    prev_rate <- round(rate)
    rows[[length(rows) + 1L]] <- tibble::tibble(
      !!COHORT      := cohort_names[i],
      !!COHORT_SIZE := cohort_sizes[i],
      !!PERIOD      := p,
      !!RETENTION   := round(rate)
    )
  }
}
df <- do.call(rbind, rows)

# Plot: reads only df and the constants above
periods <- sort(unique(df[[PERIOD]]))
cohorts <- unique(df[[COHORT]])

# Cell text turns dark on light cells and light on dark cells, from the ramp's own luminance
limits   <- range(df[[RETENTION]], na.rm = TRUE)
ramp     <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)
cell_rgb <- grDevices::col2rgb(ramp(scales::rescale(df[[RETENTION]], from = limits))) / 255
cell_lum <- colSums(cell_rgb^2.2 * c(0.2126, 0.7152, 0.0722))

df <- df |>
  mutate(
    cohort_label = paste0(.data[[COHORT]], "\n",
                          formatC(.data[[COHORT_SIZE]], format = "d", big.mark = ","), " users"),
    week_label   = paste0(PERIOD_UNIT, "\n", .data[[PERIOD]]),
    text_colour  = ifelse(cell_lum > 0.2, "#1A1A17", "#FAF8F1")
  )
df$cohort_label <- factor(df$cohort_label, levels = rev(unique(df$cohort_label)))  # first cohort on top
df$week_label   <- factor(df$week_label, levels = paste0(PERIOD_UNIT, "\n", periods))

# First-period cliff: the key insight in this chart
cliff_drop <- 100 - round(mean(df[[RETENTION]][df[[PERIOD]] == periods[2]], na.rm = TRUE))
SUBTITLE <- sprintf(
  "%s %d cliff: ~%d pp drop from signup — subsequent %ss show gradual plateau",
  PERIOD_UNIT, periods[2], cliff_drop, tolower(PERIOD_UNIT)
)

p <- ggplot(df, aes(x = week_label, y = cohort_label, fill = .data[[RETENTION]])) +
  geom_tile(color = PAGE_BG, linewidth = 0.6) +
  geom_text(
    aes(label = paste0(.data[[RETENTION]], "%"), colour = text_colour),
    size     = 3.0,
    fontface = "bold",
    na.rm    = TRUE
  ) +
  scale_colour_identity() +
  # Amber dashed separator marks the "cliff" between the signup period and the next
  geom_vline(
    xintercept = 1.5,
    color      = ANYPLOT_AMBER,
    linewidth  = 0.8,
    linetype   = "dashed",
    alpha      = 0.9
  ) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours,
    values  = SEQ_FIELDS$values,
    limits  = limits,
    labels  = function(x) paste0(x, "%")
  ) +
  scale_x_discrete(expand = expansion(add = 0.5)) +
  scale_y_discrete(expand = expansion(add = 0.5)) +
  guides(fill = guide_colorbar(
    barheight    = unit(6, "cm"),
    barwidth     = unit(0.5, "cm"),
    title.hjust  = 0.5,
    ticks.colour = INK_SOFT,
    frame.colour = INK_SOFT
  )) +
  labs(
    title    = "heatmap-cohort-retention · r · ggplot2 · anyplot.ai",
    subtitle = SUBTITLE,
    x        = PERIOD,
    y        = NULL,
    fill     = RETENTION
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid          = element_blank(),
    axis.title.x        = element_text(color = INK, size = 10,
                                       margin = margin(t = 8)),
    axis.text.x         = element_text(color = INK_SOFT, size = if (length(periods) > 10) 7 else 8),
    axis.text.y         = element_text(color = INK_SOFT, size = 8.5,
                                       lineheight = 1.2, hjust = 1),
    plot.title          = element_text(color = INK, size = 12,
                                       hjust = 0.5,
                                       margin = margin(b = 4)),
    plot.subtitle       = element_text(color = INK_SOFT, size = 8.5,
                                       hjust = 0.5,
                                       margin = margin(b = 10)),
    plot.title.position = "plot",
    legend.position     = "right",
    legend.background   = element_rect(fill = ELEVATED_BG, color = INK_SOFT,
                                       linewidth = 0.3),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title        = element_text(color = INK, size = 9),
    legend.key.height   = unit(1.5, "cm"),
    legend.key.width    = unit(0.5, "cm"),
    plot.margin         = margin(t = 20, r = 10, b = 15, l = 10)
  )

# Save (square canvas: 2400x2400 px)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
