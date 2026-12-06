#' anyplot.ai
#' histogram-returns-distribution: Returns Distribution Histogram
#' Library: ggplot2 4.0.3 | R 4.4.1
#' Quality: pending | Created: 2026-05-20

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DATE       <- "Date"              # role: date
RETURN_PCT <- "Daily Return (%)"  # role: returns

# Data: replace this block with your own table, for example df <- read.csv("returns.csv", check.names = FALSE)
set.seed(42)
n     <- 504
mu    <- 0.10 / 252        # 10% annual return (daily)
sigma <- 0.18 / sqrt(252)  # 18% annual volatility (daily)
base_returns          <- rnorm(n, mean = mu, sd = sigma)
fat_idx               <- sample(n, 14)
base_returns[fat_idx] <- base_returns[fat_idx] * 2.6
df <- tibble::tibble(
  !!DATE       := seq(as.Date("2023-01-02"), by = "day", length.out = n),
  !!RETURN_PCT := base_returns * 100
)

# Plot: reads only df and the constants above
returns <- df[[RETURN_PCT]]
mean_ret <- mean(returns, na.rm = TRUE)
sd_ret   <- sd(returns, na.rm = TRUE)
skew_ret <- mean((returns - mean_ret)^3, na.rm = TRUE) / sd_ret^3
kurt_ret <- mean((returns - mean_ret)^4, na.rm = TRUE) / sd_ret^4 - 3
h        <- hist(returns, breaks = 40, plot = FALSE)

stats_txt <- sprintf(
  "Mean:      %+.3f%%\nStd Dev:    %.3f%%\nSkewness: %+.2f\nEx. Kurt:  %+.2f",
  mean_ret, sd_ret, skew_ret, kurt_ret
)

p <- ggplot(df, aes(x = .data[[RETURN_PCT]])) +
  geom_histogram(
    aes(y = after_stat(density), fill = after_stat(abs(x - mean_ret) > 2 * sd_ret)),
    breaks = h$breaks, color = NA
  ) +
  scale_fill_manual(
    values = c("FALSE" = IMPRINT_PALETTE[1], "TRUE" = IMPRINT_PALETTE[2]),
    labels = c("FALSE" = "Within ±2σ", "TRUE" = "Beyond ±2σ"),
    name   = NULL
  ) +
  geom_function(
    fun = dnorm, args = list(mean = mean_ret, sd = sd_ret), n = 500,
    color = IMPRINT_PALETTE[3], linewidth = 1.2
  ) +
  geom_vline(
    xintercept = c(mean_ret - 2 * sd_ret, mean_ret + 2 * sd_ret),
    color      = IMPRINT_PALETTE[2], linewidth = 0.7, linetype = "dashed", alpha = 0.7
  ) +
  annotate("label",
    x = max(h$breaks), y = max(h$density) * 0.93,
    label         = stats_txt,
    hjust         = 1, vjust = 1,
    color         = INK,
    fill          = ELEVATED_BG,
    border.colour = INK_SOFT,
    label.padding = unit(0.45, "lines"),
    linewidth     = 0.3,
    size          = 3.9
  ) +
  scale_x_continuous(labels = function(x) paste0(x, "%")) +
  labs(
    title = "histogram-returns-distribution · r · ggplot2 · anyplot.ai",
    x     = RETURN_PCT,
    y     = "Density"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = 12, hjust = 0),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA, linewidth = 0),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.position   = "bottom",
    legend.key.size   = unit(0.5, "cm"),
    plot.margin       = margin(0.5, 0.7, 0.3, 0.5, "cm")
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
