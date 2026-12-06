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
EMB_DIM       <- 2     # embedding dimension (Takens' theorem)
DELAY         <- 5     # embedding delay in time steps
TICK_STEP     <- 50    # axis tick spacing in time indices

# Columns: set these to your table's column names
TIME  <- "Time Index"  # role: time
VALUE <- "Logistic map state x"  # role: value
THRESHOLD <- "Distance quantile"  # role: threshold

# Data: replace this block with your own table, for example df <- read.csv("series.csv", check.names = FALSE)
set.seed(42)
x_series <- numeric(300)
x_series[1] <- 0.4
for (i in 2:300) {
  x_series[i] <- 3.9 * x_series[i - 1] * (1 - x_series[i - 1])
}
df <- tibble::tibble(
  !!TIME  := seq_along(x_series),
  !!VALUE := x_series,
  !!THRESHOLD := 0.05  # share of nonzero pairwise distances counted as recurrent
)

# Plot: time-delay embedding, Euclidean distances, binary threshold
n_emb  <- nrow(df) - (EMB_DIM - 1) * DELAY
states <- sapply(seq_len(EMB_DIM), function(d) {
  df[[VALUE]][((d - 1) * DELAY + 1):((d - 1) * DELAY + n_emb)]
})
dist_mat      <- as.matrix(dist(states))
nonzero_dists <- dist_mat[!is.na(dist_mat) & dist_mat > 0]
epsilon       <- quantile(nonzero_dists, min(max(df[[THRESHOLD]], na.rm = TRUE), 1))

rec_df <- tibble::tibble(
  !!TIME := rep(seq_len(n_emb), times = n_emb),
  j       = rep(seq_len(n_emb), each  = n_emb),
  recurrent = factor(as.integer(!is.na(dist_mat) & dist_mat <= epsilon))
)

p <- ggplot(rec_df, aes(x = .data[[TIME]], y = j, fill = recurrent)) +
  geom_raster(interpolate = FALSE) +
  scale_fill_manual(
    values = c("0" = PAGE_BG, "1" = IMPRINT_PALETTE[1]),
    guide  = "none"
  ) +
  scale_x_continuous(expand = c(0, 0), breaks = scales::breaks_width(TICK_STEP)) +
  scale_y_continuous(expand = c(0, 0), breaks = scales::breaks_width(TICK_STEP)) +
  coord_fixed(ratio = 1) +
  labs(
    title = "Logistic Map · recurrence-basic · r · ggplot2 · anyplot.ai",
    x     = TIME,
    y     = TIME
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
