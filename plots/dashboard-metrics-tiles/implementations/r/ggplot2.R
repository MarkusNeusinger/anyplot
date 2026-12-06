#' anyplot.ai
#' dashboard-metrics-tiles: Real-Time Dashboard Tiles
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-21

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Casing under status-colored marks: keeps the amber warning readable on the light card
CASING      <- if (THEME == "light") INK_SOFT else ELEVATED_BG

# Imprint palette: position 1 is "good"; the amber and red anchors carry status and change
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
STATUS_COLORS   <- c(good = IMPRINT_PALETTE[1], warning = "#DDCC77", critical = IMPRINT_PALETTE[5])
GOOD_COLOR      <- IMPRINT_PALETTE[1]
BAD_COLOR       <- IMPRINT_PALETTE[5]

# Constants
SPARK_BAND  <- c(0.15, 0.65)   # vertical band of a tile that holds its sparkline
Y_RANGE     <- c(-0.18, 1.55)  # vertical extent of a tile
Y_VALUE     <- 1.35            # tile height of the KPI value
Y_CHANGE    <- 1.08            # tile height of the change indicator
Y_NAME      <- -0.06           # tile height of the metric label
NOISE_SHARE <- 0.02            # sample history noise, as a share of the current value

# Columns: set these to your table's column names
METRIC  <- "Metric"           # role: metric_name
VALUE   <- "Current value"    # role: current_value
HISTORY <- "History"          # role: history
CHANGE  <- "Change (%)"       # role: change_percent
STATUS  <- "Status"           # role: status
TIME    <- "Period"           # role: extra
UNIT    <- "Unit"             # role: extra
HIGHER_IS_BETTER <- "Higher is better"  # role: extra

# Data: replace this block with your own table, for example df <- read.csv("metrics.csv", check.names = FALSE)
set.seed(42)
metric_names <- c("CPU Usage", "Memory", "Response Time", "Disk I/O", "Throughput", "Error Rate")
current      <- c(45.2, 72.1, 118, 38.6, 1247, 0.82)
units        <- c("%", "%", " ms", "%", " req/s", "%")
changes      <- c(-5.2, 8.1, -14.7, 3.4, 12.3, -22.5)
statuses     <- c("good", "warning", "good", "good", "good", "good")
higher_good  <- c(FALSE, FALSE, FALSE, FALSE, TRUE, FALSE)
n_pts        <- 24

# Each history runs from the previous period's value to the current one along the stated
# change, with a bridge of noise that is zero at both ends
histories <- vector("list", length(metric_names))
for (i in seq_along(metric_names)) {
  now   <- current[i]
  prior <- now / (1 + changes[i] / 100)
  walk  <- cumsum(rnorm(n_pts, sd = now * NOISE_SHARE))
  frac  <- seq(0, 1, length.out = n_pts)
  histories[[i]] <- tibble::tibble(
    !!METRIC           := metric_names[i],
    !!VALUE            := now,
    !!TIME             := seq_len(n_pts),
    !!HISTORY          := prior + (now - prior) * frac + (walk - frac * walk[n_pts]),
    !!CHANGE           := changes[i],
    !!STATUS           := statuses[i],
    !!UNIT             := units[i],
    !!HIGHER_IS_BETTER := higher_good[i]
  )
}
df <- dplyr::bind_rows(histories)

# Plot: reads only df and the constants above
df[[METRIC]] <- factor(df[[METRIC]], levels = unique(df[[METRIC]]))

# One row per tile: value, change indicator and the colors that follow from them
tiles <- df |>
  group_by(.data[[METRIC]]) |>
  slice_tail(n = 1) |>
  ungroup() |>
  mutate(
    value_label  = paste0(prettyNum(.data[[VALUE]], big.mark = ","), .data[[UNIT]]),
    change_label = paste0(ifelse(.data[[CHANGE]] > 0, "▲", "▼"), " ",
                          sprintf("%.1f", abs(.data[[CHANGE]])), "%"),
    favorable    = (.data[[CHANGE]] > 0) == .data[[HIGHER_IS_BETTER]],
    change_color = ifelse(favorable, GOOD_COLOR, BAD_COLOR),
    status_color = unname(STATUS_COLORS[.data[[STATUS]]]),
    x_mid        = (.data[[TIME]] + 1) / 2
  )

# Each sparkline is scaled to its own range inside the band
spark <- df |>
  mutate(status_color = unname(STATUS_COLORS[.data[[STATUS]]])) |>
  group_by(.data[[METRIC]]) |>
  mutate(spark_y = rescale(.data[[HISTORY]], to = SPARK_BAND)) |>
  ungroup()
spark_end <- spark |>
  group_by(.data[[METRIC]]) |>
  slice_tail(n = 1) |>
  ungroup()

n_tiles <- nlevels(df[[METRIC]])

p <- ggplot() +
  geom_area(
    data = spark,
    aes(x = .data[[TIME]], y = spark_y, fill = status_color, group = .data[[METRIC]]),
    alpha = 0.15
  ) +
  geom_line(
    data = spark,
    aes(x = .data[[TIME]], y = spark_y, group = .data[[METRIC]]),
    color = CASING, linewidth = 1.6
  ) +
  geom_line(
    data = spark,
    aes(x = .data[[TIME]], y = spark_y, color = status_color, group = .data[[METRIC]]),
    linewidth = 0.9
  ) +
  geom_point(
    data = spark_end,
    aes(x = .data[[TIME]], y = spark_y, fill = status_color),
    shape = 21, color = INK, stroke = 0.5, size = 2.4
  ) +
  geom_text(
    data = tiles,
    aes(x = x_mid, y = Y_VALUE, label = value_label),
    color = INK, size = 7, fontface = "bold"
  ) +
  geom_text(
    data = tiles,
    aes(x = x_mid, y = Y_CHANGE, label = change_label, color = change_color),
    size = 3.2
  ) +
  geom_text(
    data = tiles,
    aes(x = x_mid, y = Y_NAME, label = .data[[METRIC]]),
    color = INK_SOFT, size = 3.5, fontface = "bold"
  ) +
  scale_color_identity() +
  scale_fill_identity() +
  facet_wrap(vars(.data[[METRIC]]), ncol = ceiling(sqrt(n_tiles))) +
  scale_y_continuous(limits = Y_RANGE, expand = c(0, 0)) +
  scale_x_continuous(expand = expansion(mult = 0.05)) +
  labs(title = "Server Health · dashboard-metrics-tiles · r · ggplot2 · anyplot.ai") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.4),
    panel.grid       = element_blank(),
    axis.text        = element_blank(),
    axis.title       = element_blank(),
    axis.ticks       = element_blank(),
    strip.text       = element_blank(),
    plot.title       = element_text(color = INK, size = 11, hjust = 0.5),
    plot.margin      = margin(t = 20, r = 20, b = 20, l = 20),
    panel.spacing.x  = unit(1.5, "lines"),
    panel.spacing.y  = unit(1.5, "lines")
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
