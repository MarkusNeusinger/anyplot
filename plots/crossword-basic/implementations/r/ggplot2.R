#' anyplot.ai
#' crossword-basic: Crossword Puzzle Grid
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Columns: set these to your table's column names
# (1 = top row; TRUE in blocked = black cell)
ROW     <- "row"      # role: extra
COLUMN  <- "col"      # role: extra
BLOCKED <- "blocked"  # role: grid

# Data: replace this block with your own table, for example df <- read.csv("grid.csv", check.names = FALSE)
# 13x13 crossword with 180-degree rotational symmetry (1 = black cell, 0 = entry cell)
grid_data <- matrix(c(
  0,0,0,1,1,0,0,0,1,1,0,0,0,
  0,0,0,0,0,0,1,0,0,0,0,0,0,
  1,0,0,0,0,0,0,0,0,0,0,0,1,
  0,0,0,0,1,0,0,0,1,0,0,0,0,
  0,1,0,0,0,0,0,0,0,0,0,1,0,
  0,0,0,1,0,0,0,0,0,1,0,0,0,
  0,0,0,0,1,0,0,0,1,0,0,0,0,
  0,0,0,1,0,0,0,0,0,1,0,0,0,
  0,1,0,0,0,0,0,0,0,0,0,1,0,
  0,0,0,0,1,0,0,0,1,0,0,0,0,
  1,0,0,0,0,0,0,0,0,0,0,0,1,
  0,0,0,0,0,0,1,0,0,0,0,0,0,
  0,0,0,1,1,0,0,0,1,1,0,0,0
), nrow = 13, ncol = 13, byrow = TRUE)
df <- tibble::tibble(
  !!ROW     := rep(seq_len(nrow(grid_data)), times = ncol(grid_data)),
  !!COLUMN  := rep(seq_len(ncol(grid_data)), each = nrow(grid_data)),
  !!BLOCKED := as.vector(grid_data) == 1
)

# Plot: reads only df and the constants above
n_rows <- max(df[[ROW]])
n_cols <- max(df[[COLUMN]])
blocked <- matrix(df[[BLOCKED]], nrow = n_rows, ncol = n_cols)
df$y    <- n_rows + 1 - df[[ROW]]
df$fill <- ifelse(df[[BLOCKED]], "black", "white")

# Clue numbers in reading order: a cell starts an across or down word of 2+ cells
num_list   <- list()
n_entries  <- 0
clue_n     <- 1
for (r in seq_len(n_rows)) {
  for (c in seq_len(n_cols)) {
    is_across <- !blocked[r, c] && (c == 1 || blocked[r, c - 1]) &&
      c < n_cols && !blocked[r, c + 1]
    is_down <- !blocked[r, c] && (r == 1 || blocked[r - 1, c]) &&
      r < n_rows && !blocked[r + 1, c]
    if (is_across || is_down) {
      num_list[[length(num_list) + 1]] <- data.frame(
        label = as.character(clue_n), y = n_rows + 1 - r, x = c
      )
      clue_n    <- clue_n + 1
      n_entries <- n_entries + is_across + is_down
    }
  }
}
num_df <- do.call(rbind, num_list)

p <- ggplot(df, aes(x = .data[[COLUMN]], y = y)) +
  geom_tile(aes(fill = fill), color = "#333333", linewidth = 0.3) +
  scale_fill_identity() +
  geom_text(
    data  = num_df,
    aes(x = x - 0.40, y = y + 0.38, label = label),
    size  = 2.0,
    color = "black",
    hjust = 0,
    vjust = 1
  ) +
  annotate(
    "rect",
    xmin = 0.5, xmax = n_cols + 0.5,
    ymin = 0.5, ymax = n_rows + 0.5,
    fill      = NA,
    color     = INK,
    linewidth = 0.7
  ) +
  coord_fixed(ratio = 1, clip = "off") +
  scale_x_continuous(expand = expansion(add = 0.25)) +
  scale_y_continuous(expand = expansion(add = 0.25)) +
  labs(
    title    = "crossword-basic · r · ggplot2 · anyplot.ai",
    subtitle = sprintf("%d×%d American-style crossword · %d entries", n_rows, n_cols, n_entries)
  ) +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title = element_text(
      color  = INK,
      size   = 12,
      hjust  = 0.5,
      margin = margin(t = 8, b = 4)
    ),
    plot.subtitle = element_text(
      color  = INK_SOFT,
      size   = 8,
      hjust  = 0.5,
      margin = margin(b = 12)
    ),
    plot.margin = margin(12, 15, 12, 15)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
