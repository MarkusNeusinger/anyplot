#' anyplot.ai
#' renko-basic: Basic Renko Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette: position 1 for bullish, position 5 (semantic red) for bearish
BULL <- "#009E73"
BEAR <- "#AE3030"

# --- Columns ----------------------------------------------------------------
DATE  <- "Date"          # role: date
CLOSE <- "Close ($)"     # role: close
BRICK <- "Brick index"
LOW   <- "Brick low ($)"
HIGH  <- "Brick high ($)"
MOVE  <- "Direction"

BRICK_SIZE <- 1.0

# Data
set.seed(42)
n <- 250
prices <- tibble::tibble(
  !!DATE  := seq.Date(as.Date("2024-01-01"), length.out = n, by = "day"),
  !!CLOSE := 100 + cumsum(rnorm(n, 0, 0.8))
)

# Renko construction: a brick is added only when the close moves one full brick
# beyond the top (up) or bottom (down) of the last brick.
top <- bottom <- floor(prices[[CLOSE]][1] / BRICK_SIZE) * BRICK_SIZE
lows <- highs <- numeric(0)
dirs <- character(0)
for (p in prices[[CLOSE]]) {
  while (p >= top + BRICK_SIZE) {
    lows <- c(lows, top)
    highs <- c(highs, top + BRICK_SIZE)
    dirs <- c(dirs, "Bullish")
    top <- top + BRICK_SIZE
    bottom <- top - BRICK_SIZE
  }
  while (p <= bottom - BRICK_SIZE) {
    lows <- c(lows, bottom - BRICK_SIZE)
    highs <- c(highs, bottom)
    dirs <- c(dirs, "Bearish")
    bottom <- bottom - BRICK_SIZE
    top <- bottom + BRICK_SIZE
  }
}

df <- tibble::tibble(
  !!BRICK := seq_along(lows),
  !!LOW   := lows,
  !!HIGH  := highs,
  !!MOVE  := dirs
)

# Plot
p <- ggplot(df) +
  geom_rect(
    aes(
      xmin = .data[[BRICK]] - 0.42, xmax = .data[[BRICK]] + 0.42,
      ymin = .data[[LOW]] + 0.03, ymax = .data[[HIGH]] - 0.03,
      fill = .data[[MOVE]]
    )
  ) +
  scale_fill_manual(values = c("Bullish" = BULL, "Bearish" = BEAR), guide = "none") +
  scale_x_continuous(breaks = scales::breaks_pretty(n = 8)) +
  labs(
    title = "renko-basic · r · ggplot2 · anyplot.ai",
    x = BRICK,
    y = "Price ($)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    axis.line        = element_line(color = INK_SOFT),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = 12),
    legend.position  = "none"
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
