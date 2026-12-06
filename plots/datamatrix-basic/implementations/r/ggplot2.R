#' anyplot.ai
#' datamatrix-basic: Basic Data Matrix 2D Barcode
#' Library: ggplot2 | R
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Barcode module colors (data colors, constant across themes)
CELL_DARK  <- "#1A1A17"
CELL_LIGHT <- "#FAF8F1"

# Columns: set these to your table's column names
MODULE_X <- "Module column"
MODULE_Y <- "Module row"
MODULE   <- "Module state"   # role: content

# Data: replace this block with your own table of modules, one row per module
set.seed(42)
N  <- 16L  # 16x16 symbol (ECC 200)
QZ <- 2L   # quiet zone width in modules

# Symbol matrix (row 1 = top, col 1 = left)
mat <- matrix(0L, nrow = N, ncol = N)
mat[2:(N - 1), 2:(N - 1)] <- matrix(sample(0:1, (N - 2L)^2, replace = TRUE), nrow = N - 2L)
# Finder pattern (L-shape): left column and bottom row, all dark
mat[, 1L] <- 1L
mat[N, ]  <- 1L
# Clock patterns: top row and right column alternate
mat[1L, ] <- as.integer(seq_len(N) %% 2L == 1L)
mat[, N]  <- as.integer(seq_len(N) %% 2L == N %% 2L)

# Embed the symbol in its quiet zone
N_total    <- N + 2L * QZ
padded_mat <- matrix(0L, nrow = N_total, ncol = N_total)
padded_mat[(QZ + 1L):(QZ + N), (QZ + 1L):(QZ + N)] <- mat

grid <- expand.grid(col = seq_len(N_total), row = seq_len(N_total))
df <- tibble::tibble(
  !!MODULE_X := grid$col,
  !!MODULE_Y := N_total + 1L - grid$row,  # flip so matrix row 1 sits at the top
  !!MODULE   := padded_mat[cbind(grid$row, grid$col)]
)

# Plot: reads only df and the constants above
p <- ggplot(df, aes(x = .data[[MODULE_X]], y = .data[[MODULE_Y]], fill = factor(.data[[MODULE]]))) +
  geom_tile(color = NA) +
  scale_fill_manual(
    values = c("0" = CELL_LIGHT, "1" = CELL_DARK),
    guide  = "none"
  ) +
  coord_fixed(ratio = 1) +
  labs(
    title    = "datamatrix-basic · r · ggplot2 · anyplot.ai",
    subtitle = "Data Matrix ECC 200 layout  |  16x16 modules  |  2-module quiet zone"
  ) +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title      = element_text(
      color  = INK,      size   = 12, face = "bold",
      hjust  = 0.5,      margin = margin(b = 4)
    ),
    plot.subtitle   = element_text(
      color  = INK_SOFT, size   = 9,
      hjust  = 0.5,      margin = margin(b = 16)
    ),
    plot.margin     = margin(24, 24, 24, 24)
  )

# Save (square canvas: 6 in x 6 in x 400 dpi = 2400x2400 px)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
