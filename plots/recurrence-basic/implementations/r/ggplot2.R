#' anyplot.ai
#' recurrence-basic: Recurrence Plot for Nonlinear Time Series
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-10

library(ggplot2)
library(ragg)

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first categorical series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Constants
EMB_DIM         <- 2     # embedding dimension of the time-delay embedding
DELAY           <- 5     # embedding delay in time steps
RECURRENT_SHARE <- 0.05  # share of the closest state pairs that count as recurrent

# Columns: set these to your table's column names
TIME      <- "Time index"  # role: time
VALUE     <- "State x"     # role: value
THRESHOLD <- "Threshold"   # role: threshold

# Data: replace this block with your own table, for example df <- read.csv("series.csv", check.names = FALSE)
set.seed(42)
x_series <- numeric(300)
x_series[1] <- 0.4
for (i in 2:300) {
  x_series[i] <- 3.9 * x_series[i - 1] * (1 - x_series[i - 1])
}
df <- tibble::tibble(
  !!TIME  := seq_along(x_series),
  !!VALUE := x_series
)

# Plot: reads only df and the constants above
# Time-delay embedding (Takens' theorem), then pairwise Euclidean distances
n_emb  <- nrow(df) - (EMB_DIM - 1) * DELAY
states <- sapply(seq_len(EMB_DIM), function(d) {
  df[[VALUE]][((d - 1) * DELAY + 1):((d - 1) * DELAY + n_emb)]
})
dist_mat <- as.matrix(dist(states))

# Binary threshold: the closest 5 % of distinct state pairs
epsilon    <- quantile(dist_mat[dist_mat > 0], RECURRENT_SHARE, na.rm = TRUE)
rec_df <- data.frame(
  i         = rep(seq_len(n_emb), times = n_emb),
  j         = rep(seq_len(n_emb), each  = n_emb),
  recurrent = factor(as.integer(dist_mat <= epsilon))
)

p <- ggplot(rec_df, aes(x = i, y = j, fill = recurrent)) +
  geom_raster(interpolate = FALSE) +
  scale_fill_manual(
    values = c("0" = PAGE_BG, "1" = IMPRINT_PALETTE[1]),
    guide  = "none"
  ) +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) +
  coord_fixed(ratio = 1) +
  labs(
    title    = "Logistic Map · recurrence-basic · r · ggplot2 · anyplot.ai",
    subtitle = "r = 3.9 (chaotic regime)",
    x        = TIME,
    y        = TIME
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major    = element_blank(),
    panel.grid.minor    = element_blank(),
    panel.border        = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.5),
    axis.title          = element_text(color = INK,      size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 9),
    plot.title          = element_text(color = INK,      size = 12, hjust = 0.5),
    plot.subtitle       = element_text(color = INK_SOFT, size = 9,  hjust = 0.5),
    plot.title.position = "plot",
    plot.margin         = margin(16, 16, 12, 12, unit = "pt")
  )

# Save — square canvas: 2400 × 2400 px (width=6, height=6, dpi=400)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
