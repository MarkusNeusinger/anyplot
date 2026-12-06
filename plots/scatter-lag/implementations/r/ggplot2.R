#' anyplot.ai
#' scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
#' Library: ggplot2 4.0.3 | R 4.4.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint sequential ramp for marks (points on the page), per theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
VALUE <- "Temperature residual (°C)"  # role: value
LAG   <- "Lag order k"                # role: lag

# Data: replace this block with your own table, for example df <- read.csv("series.csv", check.names = FALSE)
set.seed(42)
n   <- 300
phi <- 0.72  # AR(1) persistence of the hourly residuals
eps <- rnorm(n)
ts_values <- numeric(n)
ts_values[1] <- eps[1]
for (i in 2:n) {
  ts_values[i] <- phi * ts_values[i - 1] + eps[i]
}
df <- tibble::tibble(!!VALUE := ts_values, !!LAG := 1)

# Plot: pairs each observation with the one LAG_K steps later
LAG_K  <- df[[LAG]][1]
values <- df[[VALUE]]
n_obs  <- length(values)
TIME_INDEX <- "Time index"
pairs <- data.frame(
  now   = values[seq_len(n_obs - LAG_K)],
  later = values[(LAG_K + 1):n_obs],
  time  = seq_len(n_obs - LAG_K)
)

r_label <- sprintf("r = %.2f", cor(pairs$now, pairs$later, use = "complete.obs"))
pad     <- diff(range(values, na.rm = TRUE)) * 0.05
lims    <- range(values, na.rm = TRUE) + c(-pad, pad)

p <- ggplot(pairs, aes(x = now, y = later, color = time)) +
  geom_abline(slope = 1, intercept = 0, color = INK_SOFT, linewidth = 0.6, linetype = "dashed") +
  geom_point(size = 2.5, alpha = 0.65) +
  annotate(
    "label",
    x = -Inf, y = Inf,
    label          = r_label,
    hjust          = -0.2, vjust = 1.4,
    size           = 4,
    color          = INK,
    fill           = ELEVATED_BG,
    linewidth      = 0.3,
    border.colour  = INK_SOFT,
    label.padding  = unit(0.35, "lines"),
    label.r        = unit(0.08, "lines")
  ) +
  scale_color_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    guide   = guide_colorbar(barwidth = 0.5, barheight = 7)
  ) +
  scale_x_continuous(limits = lims) +
  scale_y_continuous(limits = lims) +
  coord_fixed(ratio = 1) +
  labs(
    x     = paste0(VALUE, " at t"),
    y     = paste0(VALUE, " at t + ", LAG_K),
    color = TIME_INDEX,
    title = "scatter-lag · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line.x.bottom = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.line.y.left   = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    legend.position   = "right",
    legend.margin     = margin(5, 8, 5, 8)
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
