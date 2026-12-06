#' anyplot.ai
#' line-stepwise: Step Line Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID <- alpha(INK, 0.15)
# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73", "#C475FD", "#4467A3", "#BD8233",
  "#AE3030", "#2ABCCD", "#954477", "#99B314"
)
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
ELAPSED <- "Elapsed Time (minutes)"  # role: x
FLOOR <- "Floor"                     # role: y

# Data: replace this block with your own table, for example df <- read.csv("elevator.csv", check.names = FALSE)
# An elevator's floor position over a service period: it holds a floor while
# passengers board or alight, then jumps instantly to the next requested floor.
set.seed(42)
n_stops <- 36
floor_num <- integer(n_stops)
floor_num[1] <- sample(1:12, 1)
for (i in 2:n_stops) {
  repeat {
    candidate <- sample(1:12, 1)
    if (candidate != floor_num[i - 1]) break
  }
  floor_num[i] <- candidate
}
wait_min <- round(runif(n_stops, 4, 14), 1)
df <- tibble::tibble(
  !!ELAPSED := cumsum(c(0, wait_min[-n_stops])),
  !!FLOOR := floor_num
)

# Plot: reads only df and the constants above
elapsed <- df[[ELAPSED]]
floors <- df[[FLOOR]]
floor_diff <- diff(floors)
jump_idx <- which.max(abs(floor_diff))
jump_size <- floor_diff[jump_idx]
jump_x <- elapsed[jump_idx + 1]
jump_y <- floors[jump_idx + 1]

title_text <- "Elevator Floor Position · line-stepwise · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[ELAPSED]], y = .data[[FLOOR]])) +
  geom_step(color = BRAND, linewidth = 1.1, direction = "hv") +
  geom_point(color = BRAND, size = 1.8) +
  geom_vline(xintercept = jump_x, color = INK_SOFT, linetype = "dashed", linewidth = 0.4) +
  geom_point(
    data = data.frame(x = jump_x, y = jump_y),
    mapping = aes(x = x, y = y),
    shape = 21, size = 4.5, fill = BRAND, color = PAGE_BG, stroke = 1.2,
    inherit.aes = FALSE
  ) +
  scale_y_continuous(breaks = breaks_width(2)) +
  labs(
    title = title_text,
    x = ELAPSED,
    y = FLOOR,
    caption = sprintf(
      "Largest single change: %+d floors at %.0f min elapsed",
      jump_size, jump_x
    )
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor = element_blank(),
    axis.title = element_text(color = INK, size = 10),
    axis.text = element_text(color = INK_SOFT, size = 8),
    axis.line = element_line(color = INK_SOFT),
    axis.ticks = element_blank(),
    plot.title = element_text(color = INK, size = 12),
    plot.caption = element_text(color = INK_SOFT, size = 7, hjust = 0),
    panel.border = element_blank()
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot = p,
  device = ragg::agg_png,
  width = 8,
  height = 4.5,
  units = "in",
  dpi = 400
)
