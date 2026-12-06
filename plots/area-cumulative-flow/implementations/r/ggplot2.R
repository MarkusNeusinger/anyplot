#' anyplot.ai
#' area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-18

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
GRID        <- alpha(INK, 0.15)

# Imprint palette: all eight positions, one per stage in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DATE  <- "Date"              # role: date
STAGE <- "Stage"             # role: stage
COUNT <- "Cumulative items"  # role: count

# Data: replace this block with your own table, for example df <- read.csv("flow.csv", check.names = FALSE)
set.seed(42)
stages   <- c("Backlog", "Analysis", "Development", "Testing", "Done")
n_stages <- length(stages)
n_days   <- 90
dates    <- seq(as.Date("2024-01-01"), by = "day", length.out = n_days)

# Daily items entering the pipeline
arrivals <- pmax(0, round(rnorm(n_days, mean = 9, sd = 3)))

cum_matrix <- matrix(0, nrow = n_days, ncol = n_stages)
cum_matrix[, 1] <- cumsum(arrivals)

# Each downstream stage absorbs a capped number of items per day from the
# stage upstream of it. Capacity tightens down the pipeline (8/7/6/5), so
# every stage's queue grows over the series.
throughput_lambda <- c(8, 7, 6, 5)
for (i in 2:n_stages) {
  capacity <- rpois(n_days, lambda = throughput_lambda[i - 1])
  cur <- 0
  for (t in seq_len(n_days)) {
    cur <- min(cum_matrix[t, i - 1], cur + capacity[t])
    cum_matrix[t, i] <- cur
  }
}

df <- tibble::tibble(
  !!DATE  := rep(dates, times = n_stages),
  !!STAGE := rep(stages, each = n_days),
  !!COUNT := as.vector(cum_matrix)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(!!STAGE := factor(.data[[STAGE]], levels = unique(.data[[STAGE]]))) |>
  arrange(.data[[DATE]], .data[[STAGE]]) |>
  group_by(.data[[DATE]]) |>
  # WIP per stage is the gap between its cumulative curve and the next stage's
  mutate(band_top = .data[[COUNT]], band_bottom = lead(.data[[COUNT]], default = 0)) |>
  ungroup()

anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.line          = element_line(color = INK_SOFT, linewidth = 0.3),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.position    = "right"
  )

p <- ggplot(df, aes(x = .data[[DATE]], ymin = band_bottom, ymax = band_top, fill = .data[[STAGE]])) +
  geom_ribbon(color = PAGE_BG, linewidth = 0.2) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[STAGE]]))) +
  scale_x_date(date_breaks = "2 weeks", date_labels = "%b %d") +
  scale_y_continuous(labels = scales::comma, expand = expansion(mult = c(0, 0.05))) +
  labs(
    title = "area-cumulative-flow · r · ggplot2 · anyplot.ai",
    x     = DATE,
    y     = COUNT,
    fill  = STAGE
  ) +
  anyplot_theme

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
