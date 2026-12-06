#' anyplot.ai
#' point-and-figure-basic: Point and Figure Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# --- Theme tokens ---
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)  # INK at 15 %, the style guide's grid tone

# Imprint palette: position 1 for rising X, matte red for falling O
BULL_COLOR  <- "#009E73"
BEAR_COLOR  <- "#AE3030"

# Constants: P&F construction parameters
BOX_SIZE <- 2.0  # price per box
REVERSAL <- 3    # boxes of counter-move that start a new column

# Columns: set these to your table's column names
DATE  <- "Date"         # role: date
HIGH  <- "High (USD)"    # role: high
LOW   <- "Low (USD)"     # role: low
CLOSE <- "Close (USD)"   # role: close

# Axis titles of the P&F chart: the x axis counts columns, not time
X_TITLE <- "Column (Reversal #)"
Y_TITLE <- "Price (USD)"

# Data: replace this block with your own daily table, for example df <- read.csv("prices.csv", check.names = FALSE)
set.seed(42)
n_days <- 300
close  <- numeric(n_days)
close[1] <- 52.0
for (i in 2:n_days) {
  drift <- if (i <= 80) 0.18 else if (i <= 160) -0.15 else if (i <= 240) 0.10 else -0.06
  close[i] <- close[i - 1] + rnorm(1, mean = drift, sd = 1.2)
}
close <- pmax(close, 20)
df <- tibble::tibble(
  !!DATE  := seq(as.Date("2025-01-02"), by = "day", length.out = n_days),
  !!HIGH  := close + abs(rnorm(n_days, sd = 0.5)),
  !!LOW   := close - abs(rnorm(n_days, sd = 0.5)),
  !!CLOSE := close
)

# Plot: reads only df and the constants above
# P&F construction from the closes: one symbol per box, a new column after a REVERSAL-box counter-move
closes  <- df[[CLOSE]][!is.na(df[[CLOSE]])]
out_col <- integer(0)
out_lvl <- numeric(0)
out_dir <- numeric(0)  # +1 rising (X), -1 falling (O)
dir     <- 0
col_num <- 1L
current <- floor(closes[1] / BOX_SIZE) * BOX_SIZE
for (p in closes[-1]) {
  lvl  <- floor(p / BOX_SIZE) * BOX_SIZE
  move <- (lvl - current) / BOX_SIZE
  if (dir == 0 && abs(move) >= 1) {
    dir <- sign(move)
  } else if (dir != 0 && dir * move > -REVERSAL && dir * move < 1) {
    next
  } else if (dir != 0 && dir * move <= -REVERSAL) {
    col_num <- col_num + 1L
    dir     <- -dir
  } else if (dir == 0) {
    next
  }
  levels_new <- seq(current + dir * BOX_SIZE, lvl, by = dir * BOX_SIZE)
  out_col <- c(out_col, rep(col_num, length(levels_new)))
  out_lvl <- c(out_lvl, levels_new)
  out_dir <- c(out_dir, rep(dir, length(levels_new)))
  current <- lvl
}
pf <- data.frame(col = out_col, price = out_lvl, symbol = ifelse(out_dir > 0, "X", "O"))

n_cols  <- max(pf$col)
y_lo    <- min(pf$price) - BOX_SIZE
y_hi    <- max(pf$price) + BOX_SIZE
col_ids <- factor(pf$col, levels = seq_len(n_cols))
col_lo  <- as.numeric(tapply(pf$price, col_ids, min))
col_hi  <- as.numeric(tapply(pf$price, col_ids, max))
col_dir <- as.numeric(tapply(out_dir, col_ids, function(v) v[1]))

# 45-degree trend lines (one box per column), drawn on the cell edges between symbol rows:
# support under each higher falling-column low, resistance over each lower rising-column high,
# both ending in the column where price breaks through them
support <- data.frame(x = numeric(0), y = numeric(0), xend = numeric(0), yend = numeric(0))
resist  <- support
for (c in seq_len(n_cols)) {
  prev_same <- which(col_dir[seq_len(c - 1)] == col_dir[c])
  if (length(prev_same) == 0) next
  last_same <- max(prev_same)
  if (col_dir[c] < 0 && col_lo[c] > col_lo[last_same]) {
    y0    <- col_lo[c] - BOX_SIZE
    end_c <- n_cols
    for (k in seq_len(n_cols - c) + c) {
      if (col_dir[k] < 0 && col_lo[k] <= y0 + (k - c) * BOX_SIZE) { end_c <- k - 1; break }
    }
    if (end_c > c) support <- rbind(support, data.frame(x = c, y = y0, xend = end_c, yend = y0 + (end_c - c) * BOX_SIZE))
  }
  if (col_dir[c] > 0 && col_hi[c] < col_hi[last_same]) {
    y0    <- col_hi[c] + BOX_SIZE
    end_c <- n_cols
    for (k in seq_len(n_cols - c) + c) {
      if (col_dir[k] > 0 && col_hi[k] >= y0 - (k - c) * BOX_SIZE) { end_c <- k - 1; break }
    }
    if (end_c > c) resist <- rbind(resist, data.frame(x = c, y = y0, xend = end_c, yend = y0 - (end_c - c) * BOX_SIZE))
  }
}

p <- ggplot(pf, aes(x = col, y = price, label = symbol, color = symbol)) +
  geom_segment(
    data = support, aes(x = x, y = y, xend = xend, yend = yend),
    color = BULL_COLOR, linewidth = 0.6, linetype = "dashed", inherit.aes = FALSE
  ) +
  geom_segment(
    data = resist, aes(x = x, y = y, xend = xend, yend = yend),
    color = BEAR_COLOR, linewidth = 0.6, linetype = "dashed", inherit.aes = FALSE
  ) +
  geom_text(size = 3.5, fontface = "bold", family = "mono") +
  scale_color_manual(
    values = c("X" = BULL_COLOR, "O" = BEAR_COLOR),
    labels = c("X" = "X  Bullish", "O" = "O  Bearish"),
    name   = NULL
  ) +
  guides(color = guide_legend(
    override.aes = list(label = c("O", "X"), size = 4.5, fontface = "bold", family = "mono")
  )) +
  scale_x_continuous(
    breaks       = \(lim) { b <- pretty(lim); b[b == round(b) & b >= 1] },
    minor_breaks = seq(0.5, n_cols + 0.5, by = 1),
    limits       = c(0.5, n_cols + 0.5),
    expand       = expansion(0)
  ) +
  scale_y_continuous(
    breaks       = seq(y_lo, y_hi, by = BOX_SIZE * 2),
    minor_breaks = seq(y_lo - BOX_SIZE / 2, y_hi + BOX_SIZE / 2, by = BOX_SIZE),
    limits       = c(y_lo, y_hi),
    expand       = expansion(0)
  ) +
  labs(x = X_TITLE, y = Y_TITLE, title = "point-and-figure-basic · r · ggplot2 · anyplot.ai") +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major   = element_blank(),
    panel.grid.minor   = element_line(color = GRID, linewidth = 0.25),
    panel.border       = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line.x.bottom = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y.left   = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, face = "bold"),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 9),
    legend.margin      = margin(4, 6, 4, 6),
    legend.key.size    = unit(0.8, "lines"),
    legend.position    = "right",
    plot.margin        = margin(12, 12, 8, 10)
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
