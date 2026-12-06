#' anyplot.ai
#' sudoku-basic: Basic Sudoku Grid
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-25

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Columns: set these to your table's column names
ROW   <- "Row"
COL   <- "Column"
VALUE <- "Digit"  # role: grid

# Data: replace this block with your own table, for example df <- read.csv("sudoku.csv", check.names = FALSE)
# Classic starter puzzle, one row per cell
puzzle <- matrix(c(
  5, 3, 0, 0, 7, 0, 0, 0, 0,
  6, 0, 0, 1, 9, 5, 0, 0, 0,
  0, 9, 8, 0, 0, 0, 0, 6, 0,
  8, 0, 0, 0, 6, 0, 0, 0, 3,
  4, 0, 0, 8, 0, 3, 0, 0, 1,
  7, 0, 0, 0, 2, 0, 0, 0, 6,
  0, 6, 0, 0, 0, 0, 2, 8, 0,
  0, 0, 0, 4, 1, 9, 0, 0, 5,
  0, 0, 0, 0, 8, 0, 0, 7, 9
), nrow = 9, ncol = 9, byrow = TRUE)
grid <- expand.grid(col = seq_len(ncol(puzzle)), row = seq_len(nrow(puzzle)))
df <- tibble::tibble(
  !!ROW   := grid$row,
  !!COL   := grid$col,
  !!VALUE := as.vector(t(puzzle))
)

# Plot: reads only df and the constants above
n_cols <- max(df[[COL]], na.rm = TRUE)
n_rows <- max(df[[ROW]], na.rm = TRUE)
box    <- round(sqrt(n_cols))               # box edge length in cells
filled <- df[!is.na(df[[VALUE]]) & df[[VALUE]] != 0, ]

x_all <- seq(0.5, n_cols + 0.5, by = 1)     # thin lines between all cells
y_all <- seq(0.5, n_rows + 0.5, by = 1)
x_box <- seq(0.5, n_cols + 0.5, by = box)   # thick lines on the box boundaries
y_box <- seq(0.5, n_rows + 0.5, by = box)

thin_v  <- data.frame(x = x_all, xend = x_all, y = 0.5, yend = n_rows + 0.5)
thin_h  <- data.frame(x = 0.5, xend = n_cols + 0.5, y = y_all, yend = y_all)
thick_v <- data.frame(x = x_box, xend = x_box, y = 0.5, yend = n_rows + 0.5)
thick_h <- data.frame(x = 0.5, xend = n_cols + 0.5, y = y_box, yend = y_box)

p <- ggplot() +
  # Thin individual cell lines
  geom_segment(data = thin_v,
               aes(x = x, xend = xend, y = y, yend = yend),
               color = INK_SOFT, linewidth = 0.25) +
  geom_segment(data = thin_h,
               aes(x = x, xend = xend, y = y, yend = yend),
               color = INK_SOFT, linewidth = 0.25) +
  # Thick 3x3 box boundary lines drawn on top
  geom_segment(data = thick_v,
               aes(x = x, xend = xend, y = y, yend = yend),
               color = INK, linewidth = 1.5) +
  geom_segment(data = thick_h,
               aes(x = x, xend = xend, y = y, yend = yend),
               color = INK, linewidth = 1.5) +
  # Puzzle numbers centered in each cell, row 1 at the top
  geom_text(data = filled,
            aes(x = .data[[COL]], y = n_rows + 1 - .data[[ROW]],
                label = .data[[VALUE]]),
            color = INK, size = 8, fontface = "bold") +
  # 1:1 aspect ratio, exact bounds, no expansion padding
  coord_fixed(ratio = 1, xlim = c(0.5, n_cols + 0.5),
              ylim = c(0.5, n_rows + 0.5), expand = FALSE) +
  labs(title = "sudoku-basic · r · ggplot2 · anyplot.ai") +
  theme_void() +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    plot.title = element_text(
      color = INK, size = 12, hjust = 0.5, face = "bold",
      margin = margin(t = 15, b = 15)
    ),
    plot.margin = margin(20, 40, 20, 40)
  )

# Save — square canvas: 6x6 in at 400 dpi = 2400x2400 px
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
