#' anyplot.ai
#' chessboard-basic: Chess Board Grid Visualization
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-16

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Classic cream / brown board scheme named by the spec, identical in both themes
SQUARE_FILLS <- c(light = "#E8D5B7", dark = "#8B7355")

# Columns: set these to your table's column names
FILE   <- "File"    # role: columns
RANK   <- "Rank"    # role: rows
SQUARE <- "Square"  # light or dark

# Data
# Replace this block with your own table, for example df <- read.csv("board.csv", check.names = FALSE)
# Standard orientation: h1 (file 8, rank 1) and a8 (file 1, rank 8) are light
grid <- expand.grid(file = 1:8, rank = 1:8)
df <- tibble::tibble(
  !!FILE   := grid$file,
  !!RANK   := grid$rank,
  !!SQUARE := if_else((grid$file + grid$rank) %% 2 == 1, "light", "dark")
)

# Plot
files <- sort(unique(df[[FILE]]))
ranks <- sort(unique(df[[RANK]]))

p <- ggplot(df, aes(x = .data[[FILE]], y = .data[[RANK]], fill = .data[[SQUARE]])) +
  geom_tile(color = NA, width = 1, height = 1) +
  scale_fill_manual(values = SQUARE_FILLS, guide = "none") +
  scale_x_continuous(
    breaks = files,
    labels = letters[files],
    limits = c(min(files) - 0.5, max(files) + 0.5),
    expand = c(0, 0)
  ) +
  scale_y_continuous(
    breaks = ranks,
    labels = as.character(ranks),
    limits = c(min(ranks) - 0.5, max(ranks) + 0.5),
    expand = c(0, 0)
  ) +
  coord_fixed(ratio = 1) +
  labs(
    title = "chessboard-basic · r · ggplot2 · anyplot.ai",
    x = NULL,
    y = NULL
  ) +
  theme_minimal(base_size = 14) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.5),
    axis.title        = element_blank(),
    axis.text.x       = element_text(color = INK, size = 14),
    axis.text.y       = element_text(color = INK, size = 14),
    plot.title        = element_text(color = INK, size = 16, hjust = 0.5),
    plot.margin       = unit(c(14, 14, 14, 14), "pt")
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
